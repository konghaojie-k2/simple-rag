"""
知识管理API服务器 - 基于SQLite的RAG系统
支持向量检索和 PageIndex 推理检索双引擎
"""

import os
import re
import asyncio
import uuid
import time
from pathlib import Path
from typing import Dict, Any, Optional, List, Tuple
from datetime import datetime

from fastapi import FastAPI, UploadFile, File, HTTPException, BackgroundTasks, Query, Depends, Form, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
import io
import uvicorn
from dotenv import load_dotenv
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rag_core import RAGConfig, Document, PageIndexConfig, IndexType
from rag_core.config.sqlite_config import SQLiteConfig
from rag_core.pipeline.sqlite_rag import SQLiteVecRAG
from rag_core.pipeline.pageindex_rag import PageIndexRAG
from rag_core.router import UploadRouter, QueryRouter
from rag_core.utils.logger import setup_logger

load_dotenv()

logger = setup_logger(
    log_level=os.getenv("LOG_LEVEL", "INFO"),
    log_file="logs/api_server.log"
)

app = FastAPI(
    title="知识管理API",
    description="基于SQLite的知识管理和RAG系统API，支持向量检索和 PageIndex 推理检索",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

rag_instance = None
progress_storage: Dict[str, Dict[str, Any]] = {}
rag_instances_cache: Dict[str, SQLiteVecRAG] = {}
pageindex_instances_cache: Dict[str, PageIndexRAG] = {}
query_router_cache: Dict[str, QueryRouter] = {}

PAGEINDEX_ENABLED = os.getenv("PAGEINDEX_ENABLED", "true").lower() == "true"


# Pydantic模型定义

class DocumentChunk(BaseModel):
    """文档块模型"""
    id: str
    content: str
    metadata: Dict[str, Any] = Field(default_factory=dict)
    embedding: Optional[List[float]] = None
    created_at: Optional[datetime] = None


class ChunkInfo(BaseModel):
    """分块信息模型"""
    id: str
    filename: str
    content_type: str
    file_size: int
    chunk_count: int
    collection_name: str
    created_at: datetime
    metadata: Dict[str, Any] = Field(default_factory=dict)


class FileInfo(BaseModel):
    """文件信息模型"""
    id: str
    filename: str
    original_filename: str
    content_type: str
    file_size: int
    file_hash: Optional[str] = None
    collection_name: str = "default"
    chunk_count: int = 0
    created_at: datetime
    updated_at: Optional[datetime] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)


class KnowledgeBase(BaseModel):
    """知识库模型"""
    name: str
    description: Optional[str] = None
    file_count: int = 0
    chunk_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class CreateKnowledgeBaseRequest(BaseModel):
    """创建知识库请求模型"""
    name: str
    description: Optional[str] = None


class QueryRequest(BaseModel):
    """查询请求模型"""
    question: str = Field(..., description="用户问题")
    knowledge_base: Optional[str] = Field(
        default="default",
        description="知识库名称。指定具体名称查询单个知识库，使用'all'查询所有知识库"
    )
    top_k: Optional[int] = Field(default=5, description="返回结果数量")
    threshold: Optional[float] = Field(default=0.7, description="相似度阈值")


class QueryResponse(BaseModel):
    """查询响应模型"""
    answer: str
    sources: List[Dict[str, Any]]
    query: str
    processing_time: float
    knowledge_base: str


class ChunkSearchRequest(BaseModel):
    """分块搜索请求"""
    query: str
    knowledge_base: Optional[str] = "default"
    limit: Optional[int] = 10
    threshold: Optional[float] = 0.7


class ChunkSearchResponse(BaseModel):
    """分块搜索响应"""
    chunks: List[DocumentChunk]
    total: int
    query: str
    processing_time: float


class DocumentUploadResponse(BaseModel):
    """文档上传响应"""
    task_id: str
    file_id: Optional[str] = None
    message: str
    filename: str


class TaskStatus(BaseModel):
    """任务状态"""
    task_id: str
    status: str  # pending, processing, completed, failed
    progress: float
    message: str
    result: Optional[Any] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ConfigRequest(BaseModel):
    """配置更新请求"""
    chat_model: Optional[str] = None
    embedding_model: Optional[str] = None
    base_url: Optional[str] = None
    api_key: Optional[str] = None
    embedding_base_url: Optional[str] = None
    embedding_api_key: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None
    top_k: Optional[int] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None


# 依赖函数

def get_rag_config() -> RAGConfig:
    """从环境变量创建RAG配置"""
    # 聊天模型配置（使用 Moonshot AI 或其他 API）
    chat_base_url = os.getenv("OPENAI_API_BASE", os.getenv("MOONSHOT_BASE_URL", "https://api.moonshot.cn/v1"))
    chat_api_key = os.getenv("OPENAI_API_KEY", os.getenv("MOONSHOT_API_KEY", "your-api-key"))

    # Embedding 模型配置（使用 Ollama 本地服务）
    ollama_base = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    embedding_base_url = os.getenv("EMBEDDING_BASE_URL", ollama_base)
    embedding_api_key = os.getenv("EMBEDDING_API_KEY", "ollama")

    return RAGConfig(
        chat_model=os.getenv("DEFAULT_CHAT_MODEL", "kimi-k2.5"),
        embedding_model=os.getenv("DEFAULT_EMBEDDING_MODEL", "qwen3-embedding:4b"),
        base_url=chat_base_url,
        api_key=chat_api_key,
        embedding_base_url=embedding_base_url,
        embedding_api_key=embedding_api_key,
        vector_store_path=os.getenv("VECTOR_STORE_PATH", "./vector_store"),
        chunk_size=int(os.getenv("CHUNK_SIZE", "1000")),
        chunk_overlap=int(os.getenv("CHUNK_OVERLAP", "200")),
        top_k=int(os.getenv("TOP_K", "5")),
        temperature=float(os.getenv("TEMPERATURE", "0.7")),
        max_tokens=int(os.getenv("MAX_TOKENS", "2048")),
        http_proxy=os.getenv("HTTP_PROXY"),
        https_proxy=os.getenv("HTTPS_PROXY"),
        no_proxy=os.getenv("NO_PROXY")
    )


def get_sqlite_config() -> SQLiteConfig:
    """从环境变量创建SQLite配置"""
    return SQLiteConfig.from_env(os.environ)


def get_pageindex_config() -> PageIndexConfig:
    """从环境变量创建 PageIndex 配置"""
    return PageIndexConfig(
        enabled=PAGEINDEX_ENABLED,
        openai_api_key=os.getenv("PAGEINDEX_OPENAI_API_KEY", os.getenv("OPENAI_API_KEY", "")),
        openai_base_url=os.getenv("PAGEINDEX_OPENAI_BASE_URL", os.getenv("OPENAI_API_BASE", "https://api.openai.com/v1")),
        model=os.getenv("PAGEINDEX_MODEL", "gpt-4o"),
        max_pages_per_node=int(os.getenv("PAGEINDEX_MAX_PAGES_PER_NODE", "10")),
        max_tokens_per_node=int(os.getenv("PAGEINDEX_MAX_TOKENS_PER_NODE", "20000")),
    )


def get_rag_instance(knowledge_base: str = "default") -> SQLiteVecRAG:
    """获取向量检索 RAG 实例（支持多知识库，带缓存）"""
    global rag_instances_cache

    if knowledge_base in rag_instances_cache:
        logger.info(f"使用缓存的向量 RAG 实例 - 知识库: {knowledge_base}")
        return rag_instances_cache[knowledge_base]

    config = get_rag_config()

    try:
        sqlite_config = get_sqlite_config()
        sqlite_config.collection_name = knowledge_base
        sqlite_config.knowledge_base_name = knowledge_base

        instance = SQLiteVecRAG(config, sqlite_config)
        logger.info(f"创建并缓存新的向量 RAG 实例 - 知识库: {knowledge_base}")

        rag_instances_cache[knowledge_base] = instance
        return instance

    except Exception as e:
        logger.error(f"创建向量 RAG 实例失败 - 知识库: {knowledge_base}, 错误: {str(e)}")
        raise


def get_pageindex_instance(knowledge_base: str = "default") -> Optional[PageIndexRAG]:
    """获取 PageIndex RAG 实例（支持多知识库，带缓存）"""
    global pageindex_instances_cache

    if not PAGEINDEX_ENABLED:
        return None

    if knowledge_base in pageindex_instances_cache:
        logger.info(f"使用缓存的 PageIndex 实例 - 知识库: {knowledge_base}")
        return pageindex_instances_cache[knowledge_base]

    try:
        pageindex_config = get_pageindex_config()
        sqlite_config = get_sqlite_config()
        sqlite_config.collection_name = knowledge_base
        sqlite_config.knowledge_base_name = knowledge_base

        instance = PageIndexRAG(pageindex_config, sqlite_config)
        logger.info(f"创建并缓存新的 PageIndex 实例 - 知识库: {knowledge_base}")

        pageindex_instances_cache[knowledge_base] = instance
        return instance

    except Exception as e:
        logger.error(f"创建 PageIndex 实例失败 - 知识库: {knowledge_base}, 错误: {str(e)}")
        return None


def get_query_router(knowledge_base: str = "default") -> QueryRouter:
    """获取查询路由器实例（带缓存）"""
    global query_router_cache

    if knowledge_base in query_router_cache:
        vector_rag = get_rag_instance(knowledge_base)
        pageindex_rag = get_pageindex_instance(knowledge_base)
        query_router_cache[knowledge_base].update_rag_instances(vector_rag, pageindex_rag)
        return query_router_cache[knowledge_base]

    vector_rag = get_rag_instance(knowledge_base)
    pageindex_rag = get_pageindex_instance(knowledge_base)

    router = QueryRouter(
        vector_rag=vector_rag,
        pageindex_rag=pageindex_rag,
        pageindex_enabled=PAGEINDEX_ENABLED
    )

    query_router_cache[knowledge_base] = router
    logger.info(f"创建查询路由器 - 知识库: {knowledge_base}")
    return router


def get_upload_router() -> UploadRouter:
    """获取上传路由器实例"""
    return UploadRouter(pageindex_enabled=PAGEINDEX_ENABLED)


def update_task_progress(task_id: str, status: str, progress: float, message: str,
                        result: Any = None, error: str = None):
    """更新任务进度（存储到内存）"""
    now = datetime.now()

    # 构建任务数据
    task_data = {
        "task_id": task_id,
        "status": status,
        "progress": progress,
        "message": message,
        "result": result,
        "error": error,
        "created_at": progress_storage.get(task_id, {}).get("created_at", now.isoformat()),
        "updated_at": now.isoformat()
    }

    # 更新内存存储
    progress_storage[task_id] = task_data


# 异步任务处理函数

async def process_file_for_chunks(task_id: str, file_content: bytes, filename: str, knowledge_base: str):
    """异步处理文件分块（智能路由选择索引方式）"""
    try:
        logger.info(f"[TASK:{task_id}] Starting file processing | KB: {knowledge_base} | File: {filename} | Size: {len(file_content)} bytes")
        update_task_progress(task_id, "processing", 0.1, "开始分析文档...")

        upload_router = get_upload_router()
        index_type, analysis = upload_router.analyze_and_route(file_content, filename)

        logger.info(
            f"[TASK:{task_id}] Analysis complete | File: {filename} | "
            f"Pages: {analysis.page_count} | TOC: {analysis.has_toc} | "
            f"Chapters: {analysis.has_chapters} | Score: {analysis.pageindex_score:.2f} | "
            f"Selected: {index_type.upper()}"
        )

        if index_type == IndexType.PAGEINDEX:
            logger.info(f"[TASK:{task_id}] Using PageIndex for: {filename}")
            update_task_progress(task_id, "processing", 0.3, "使用 PageIndex 推理索引处理...")

            pageindex_rag = get_pageindex_instance(knowledge_base)
            if pageindex_rag:
                logger.info(f"[TASK:{task_id}] PageIndex instance ready, processing document...")
                doc_id = pageindex_rag.process_document(file_content, filename)

                if doc_id:
                    doc_count = pageindex_rag.get_document_count()
                    logger.info(f"[TASK:{task_id}] PageIndex processing complete | DocID: {doc_id} | Total docs: {doc_count}")
                    update_task_progress(
                        task_id, "completed", 1.0, "PageIndex 处理完成",
                        result={
                            "filename": filename,
                            "knowledge_base": knowledge_base,
                            "doc_id": doc_id,
                            "doc_count": doc_count,
                            "index_type": "pageindex",
                            "analysis": {
                                "page_count": analysis.page_count,
                                "has_toc": analysis.has_toc,
                                "pageindex_score": analysis.pageindex_score
                            }
                        }
                    )
                    return
                else:
                    logger.warning(f"[TASK:{task_id}] PageIndex processing failed, falling back to Vector")
                    update_task_progress(task_id, "processing", 0.5, "PageIndex 失败，切换到向量检索...")

        logger.info(f"[TASK:{task_id}] Using Vector indexing for: {filename}")
        update_task_progress(task_id, "processing", 0.5, "使用向量索引处理...")

        rag = get_rag_instance(knowledge_base)
        success = rag.add_chunks_only(file_content, filename)

        if success:
            chunk_count = rag.get_chunk_count()
            logger.info(f"[TASK:{task_id}] Vector indexing complete | Chunks: {chunk_count}")
            update_task_progress(
                task_id, "completed", 1.0, "向量索引处理完成",
                result={
                    "filename": filename,
                    "knowledge_base": knowledge_base,
                    "chunk_count": chunk_count,
                    "index_type": "vector",
                    "analysis": {
                        "page_count": analysis.page_count,
                        "has_toc": analysis.has_toc,
                        "pageindex_score": analysis.pageindex_score
                    }
                }
            )
        else:
            logger.error(f"[TASK:{task_id}] Vector indexing failed")
            update_task_progress(task_id, "failed", 1.0, "文件处理失败", error="处理过程中发生错误")

    except Exception as e:
        logger.error(f"[TASK:{task_id}] File processing failed: {str(e)}")
        update_task_progress(task_id, "failed", 1.0, "文件处理失败", error=str(e))


async def process_file_upload(task_id: str, file_content: bytes, filename: str, knowledge_base: str):
    """异步处理文件上传（只保存原始文件）"""
    try:
        update_task_progress(task_id, "processing", 0.1, "开始上传文件...")

        rag = get_rag_instance(knowledge_base)

        update_task_progress(task_id, "processing", 0.5, "保存原始文件...")

        # 只保存原始文件，不分块，获取file_id
        file_id = rag.store_raw_file_only(file_content, filename)

        if file_id:
            update_task_progress(
                task_id, "completed", 1.0, "文件上传完成",
                result={
                    "file_id": file_id,
                    "filename": filename,
                    "knowledge_base": knowledge_base,
                    "file_size": len(file_content)
                }
            )
        else:
            update_task_progress(task_id, "failed", 1.0, "文件上传失败", error="处理过程中发生错误")
    
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        update_task_progress(task_id, "failed", 1.0, "文件上传失败", error=str(e))


# API路由定义

@app.on_event("startup")
async def startup_event():
    """应用启动事件"""
    logger.info("启动知识管理API服务器")
    
    # 创建必要的目录
    Path("logs").mkdir(exist_ok=True)
    
    # 初始化RAG实例
    try:
        get_rag_instance()
        logger.info("RAG实例初始化成功")
    except Exception as e:
        logger.error(f"RAG实例初始化失败: {str(e)}")


@app.on_event("shutdown")
async def shutdown_event():
    """应用关闭事件"""
    logger.info("关闭知识管理API服务器")


@app.get("/")
async def root():
    """根路径"""
    return {
        "message": "知识管理API",
        "version": "1.0.0",
        "description": "基于SQLite的知识管理和RAG系统API"
    }


@app.get("/health")
async def health_check():
    """系统健康检查（包含双引擎状态）"""
    try:
        rag = get_rag_instance()
        chunk_count = rag.get_chunk_count()
        files_info = rag.get_files_info()
        total_files = len(files_info)
        total_tasks = len(progress_storage)

        pageindex_doc_count = 0
        pageindex_status = "disabled"
        
        if PAGEINDEX_ENABLED:
            try:
                pageindex_rag = get_pageindex_instance()
                if pageindex_rag:
                    pageindex_doc_count = pageindex_rag.get_document_count()
                    pageindex_status = "enabled"
            except Exception as e:
                pageindex_status = f"error: {str(e)}"

        kb_stats = [{
            "name": rag.sqlite_config.collection_name,
            "description": f"知识库 {rag.sqlite_config.collection_name}",
            "file_count": total_files,
            "chunk_count": chunk_count,
            "pageindex_docs": pageindex_doc_count,
            "created_at": datetime.now().isoformat()
        }]

        return {
            "status": "healthy",
            "mode": "SQLite + PageIndex",
            "version": "2.0.0",
            "timestamp": datetime.now().isoformat(),
            "engines": {
                "vector": {
                    "status": "enabled",
                    "chunk_count": chunk_count
                },
                "pageindex": {
                    "status": pageindex_status,
                    "doc_count": pageindex_doc_count
                }
            },
            "system_stats": {
                "knowledge_bases": {
                    "total": 1,
                    "details": kb_stats
                },
                "files": {
                    "total": total_files
                },
                "chunks": {
                    "total": chunk_count
                },
                "pageindex_documents": {
                    "total": pageindex_doc_count
                },
                "tasks": {
                    "total": total_tasks
                }
            },
            "summary": {
                "knowledge_bases_count": 1,
                "files_count": total_files,
                "chunks_count": chunk_count,
                "pageindex_docs_count": pageindex_doc_count,
                "tasks_count": total_tasks
            }
        }
    except Exception as e:
        logger.error(f"健康检查失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"健康检查失败: {str(e)}")


# 知识库管理API（三层架构：知识库 -> 文件 -> 分块）

@app.get("/api/v1/knowledge-bases", response_model=List[KnowledgeBase])
async def list_knowledge_bases():
    """获取所有知识库列表"""
    try:
        sqlite_config = get_sqlite_config()
        
        import sqlite3
        conn = sqlite3.connect(sqlite_config.db_path)
        cursor = conn.cursor()
        
        # 获取所有表名
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name LIKE 'kb_%'")
        tables = cursor.fetchall()
        conn.close()
        
        # 解析知识库名称
        knowledge_bases = []
        for (table_name,) in tables:
            kb_name = table_name.replace('kb_', '')
            
            # 获取该知识库的统计信息
            try:
                rag = get_rag_instance(kb_name)
                files_info = rag.get_files_info()
                chunk_count = rag.get_chunk_count()
                
                kb = KnowledgeBase(
                    name=kb_name,
                    description=f"知识库 {kb_name}",
                    file_count=len(files_info),
                    chunk_count=chunk_count,
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                )
                knowledge_bases.append(kb)
            except Exception as e:
                logger.warning(f"获取知识库 '{kb_name}' 信息失败: {str(e)}")
        
        return knowledge_bases
    except Exception as e:
        logger.error(f"获取知识库列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/knowledge-bases/{kb_name}", response_model=KnowledgeBase)
async def get_knowledge_base_info(kb_name: str):
    """获取单个知识库详细信息"""
    try:
        rag = get_rag_instance(kb_name)

        # 检查知识库名称是否匹配
        if rag.sqlite_config.collection_name != kb_name:
            raise HTTPException(status_code=404, detail="知识库不存在")

        files_info = rag.get_files_info()
        chunk_count = rag.get_chunk_count()

        return KnowledgeBase(
            name=kb_name,
            description=f"知识库 {kb_name}",
            file_count=len(files_info),
            chunk_count=chunk_count,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取知识库信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/knowledge-bases", status_code=201)
async def create_knowledge_base(
    request: CreateKnowledgeBaseRequest
):
    """Create a new knowledge base"""
    try:
        name = request.name

        if not re.match(r'^[a-zA-Z0-9_]+$', name):
            raise HTTPException(
                status_code=400, 
                detail="Knowledge base name can only contain letters, numbers, and underscores"
            )

        description = request.description or ""

        sqlite_config = get_sqlite_config()
        sqlite_config.collection_name = name
        sqlite_config.knowledge_base_name = name

        config = get_rag_config()
        rag = SQLiteVecRAG(config, sqlite_config)
        rag_instances_cache[name] = rag

        pageindex_rag = get_pageindex_instance(name)
        if pageindex_rag:
            logger.info(f"PageIndex instance created for knowledge base: {name}")

        logger.info(f"Knowledge base '{name}' created successfully")
        return {"message": f"Knowledge base '{name}' created", "data": {"name": name, "description": description}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to create knowledge base: {str(e)}")
        if "duplicate key value" in str(e) or "UNIQUE constraint" in str(e):
            raise HTTPException(status_code=400, detail="Knowledge base name already exists")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/knowledge-bases/{kb_name}")
async def delete_knowledge_base(kb_name: str):
    """删除整个知识库（包括所有文件、分块和 PageIndex 数据）"""
    try:
        rag = get_rag_instance(kb_name)

        # 检查知识库名称是否匹配
        if rag.sqlite_config.collection_name != kb_name:
            raise HTTPException(status_code=404, detail="知识库不存在")

        # 1. 删除向量检索相关内容
        result = rag.clear_knowledge_base(kb_name)

        # 2. 删除 PageIndex 相关内容
        pageindex_rag = get_pageindex_instance(kb_name)
        if pageindex_rag:
            pageindex_rag.clear_all()
            logger.info(f"PageIndex data cleared for knowledge base: {kb_name}")

        if result:
            # 从缓存中移除
            if kb_name in rag_instances_cache:
                del rag_instances_cache[kb_name]
            if kb_name in pageindex_instances_cache:
                del pageindex_instances_cache[kb_name]
            if kb_name in query_router_cache:
                del query_router_cache[kb_name]
            
            logger.info(f"Knowledge base '{kb_name}' deleted successfully")
            return {"message": f"知识库 '{kb_name}' 及其所有内容已删除"}
        else:
            raise HTTPException(status_code=500, detail="删除知识库失败")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"删除知识库失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 文件管理API（按知识库层级）

@app.get("/api/v1/knowledge-bases/{kb_name}/files", response_model=List[FileInfo])
async def list_files_in_knowledge_base(kb_name: str):
    """获取指定知识库的文件列表"""
    try:
        rag = get_rag_instance(kb_name)  # 使用指定的知识库
        files = rag.get_files_by_knowledge_base(kb_name)
        return files
    except Exception as e:
        logger.error(f"获取知识库文件列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/knowledge-bases/{kb_name}/files/{file_id}", response_model=FileInfo)
async def get_file_info_in_knowledge_base(kb_name: str, file_id: str):
    """获取指定知识库中的单个文件信息"""
    try:
        rag = get_rag_instance()
        file_info = rag.get_single_file_info_by_kb(file_id, kb_name)
        if not file_info:
            raise HTTPException(status_code=404, detail="文件不存在")
        return FileInfo(**file_info)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"获取文件信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 兼容原有API（默认知识库）
@app.get("/api/v1/chunks", response_model=List[ChunkInfo])
async def list_chunks(knowledge_base: str = Query("default", description="知识库名称")):
    """获取分块列表（有向量分块的文件列表）"""
    try:
        rag = get_rag_instance(knowledge_base)
        chunks_info = rag.get_chunks_info()
        
        return [
            ChunkInfo(
                id=chunk["id"],
                filename=chunk["filename"],
                content_type=chunk.get("content_type", "text"),
                file_size=chunk.get("size", 0),  # 数据库字段映射
                chunk_count=chunk.get("chunk_count", 0),
                collection_name=chunk.get("collection_name", "default"),
                created_at=datetime.fromisoformat(chunk["created_at"].replace("Z", "+00:00")),
                metadata=chunk.get("metadata", {})
            )
            for chunk in chunks_info
        ]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# 分块管理API

@app.post("/api/v1/knowledge-bases/{kb_name}/chunks/upload", response_model=DocumentUploadResponse)
async def upload_file_for_chunks(
    kb_name: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """上传文件进行分块处理（用于RAG查询，不保存原始文件）"""
    try:
        # 检查文件类型
        allowed_extensions = {'.txt', '.pdf', '.docx', '.doc', '.md'}
        file_extension = Path(file.filename).suffix.lower()
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {file_extension}。支持的格式: {', '.join(allowed_extensions)}"
            )
        
        # 读取文件内容
        file_content = await file.read()
        
        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 生成任务ID
        task_id = str(uuid.uuid4())
        
        # 初始化进度
        update_task_progress(task_id, "pending", 0.0, "任务已创建")
        
        # 添加后台任务
        background_tasks.add_task(
            process_file_for_chunks, 
            task_id, 
            file_content, 
            file.filename, 
            kb_name
        )
        
        logger.info(f"文档上传任务已创建: {file.filename}, task_id: {task_id}")
        
        return DocumentUploadResponse(
            task_id=task_id,
            message="文档上传任务已创建",
            filename=file.filename
        )
    
    except Exception as e:
        logger.error(f"文档上传失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/files", response_model=List[FileInfo])
async def list_files(knowledge_base: str = Query("default", description="知识库名称")):
    """获取原始文件列表"""
    try:
        rag = get_rag_instance(knowledge_base)
        files_info = rag.get_files_info()
        
        return [
            FileInfo(
                id=file["id"],
                filename=file["filename"],
                original_filename=file.get("original_filename", file["filename"]),
                content_type=file.get("content_type", "application/octet-stream"),
                file_size=file.get("file_size", 0),
                file_hash=file.get("file_hash", ""),
                collection_name=file.get("collection_name", "default"),
                created_at=datetime.fromisoformat(file["created_at"].replace("Z", "+00:00")),
                metadata=file.get("metadata", {})
            )
            for file in files_info
        ]
    except Exception as e:
        logger.error(f"获取文件列表失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 已删除不带知识库参数的文件信息获取API，统一使用 /api/v1/knowledge-bases/{kb_name}/files/{file_id}


@app.post("/api/v1/knowledge-bases/{kb_name}/files/upload", response_model=DocumentUploadResponse)
async def upload_file(
    kb_name: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """上传原始文件（只保存，不分块处理）"""
    try:
        # 检查文件类型
        allowed_extensions = {'.txt', '.pdf', '.docx', '.doc', '.md', '.xlsx', '.pptx', '.png', '.jpg', '.jpeg'}
        file_extension = Path(file.filename).suffix.lower()
        
        if file_extension not in allowed_extensions:
            raise HTTPException(
                status_code=400,
                detail=f"不支持的文件格式: {file_extension}。支持的格式: {', '.join(allowed_extensions)}"
            )
        
        # 读取文件内容
        file_content = await file.read()
        
        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="文件内容为空")
        
        # 同步保存文件，立即获取file_id
        rag = get_rag_instance(kb_name)
        file_id = rag.store_raw_file_only(file_content, file.filename)

        if not file_id:
            raise HTTPException(status_code=500, detail="文件保存失败")

        logger.info(f"文件上传成功: {file.filename}, file_id: {file_id}")

        return DocumentUploadResponse(
            task_id="",  # 不需要task_id，因为是同步处理
            file_id=file_id,
            message="文件上传成功",
            filename=file.filename
        )
    
    except Exception as e:
        logger.error(f"文件上传失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/files/{file_id}/download")
async def download_file(file_id: str, knowledge_base: str = Query("default", description="知识库名称")):
    """直接下载指定文件"""
    try:
        from urllib.parse import quote

        rag = get_rag_instance(knowledge_base)

        # 直接获取文件内容
        file_result = rag.get_file_content(file_id)

        if not file_result:
            raise HTTPException(status_code=404, detail="文件不存在")

        filename, content_type, file_content = file_result

        # URL编码文件名以支持中文
        encoded_filename = quote(filename, safe='')

        # 返回文件下载响应
        # 使用RFC 2231标准格式支持中文文件名
        return StreamingResponse(
            io.BytesIO(file_content),
            media_type=content_type,
            headers={
                "Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}",
                "Content-Length": str(len(file_content))
            }
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"下载文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/chunks/{chunk_metadata_id}")
async def delete_chunks(chunk_metadata_id: str, knowledge_base: str = Query("default", description="知识库名称")):
    """删除指定分块元数据的所有分块（保留原始文件）"""
    try:
        rag = get_rag_instance(knowledge_base)
        success = rag.delete_chunks_only(chunk_metadata_id)

        if success:
            logger.info(f"分块已删除: {chunk_metadata_id}")
            return {"message": f"分块 {chunk_metadata_id} 已删除，原始文件保留"}
        else:
            raise HTTPException(status_code=500, detail="删除失败")

    except Exception as e:
        logger.error(f"删除分块失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/files/{file_id}")
async def delete_file(file_id: str, knowledge_base: str = Query("default", description="知识库名称")):
    """删除原始文件及其关联的所有分块（推荐用于前端）"""
    try:
        rag = get_rag_instance(knowledge_base)
        success = rag.delete_file_and_chunks(file_id)

        if success:
            logger.info(f"文件及其关联分块已删除: {file_id}")
            return {"message": f"文件 {file_id} 及其所有关联分块已删除"}
        else:
            raise HTTPException(status_code=500, detail="删除失败")

    except Exception as e:
        logger.error(f"删除文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/knowledge-bases/{kb_name}/files/{file_id}")
async def delete_file_in_knowledge_base(kb_name: str, file_id: str):
    """
    删除指定知识库中的文件（前端兼容接口）

    与 `/api/v1/files/{file_id}` 功能相同，但通过URL路径指定知识库名称
    前端可以直接使用 DELETE /api/v1/knowledge-bases/{kbName}/files/{fileId}
    """
    try:
        rag = get_rag_instance(kb_name)
        success = rag.delete_file_and_chunks(file_id)

        if success:
            logger.info(f"文件及其关联分块已删除: {file_id} (知识库: {kb_name})")
            return {"message": f"文件 {file_id} 及其所有关联分块已删除"}
        else:
            raise HTTPException(status_code=500, detail="删除失败")

    except Exception as e:
        logger.error(f"删除文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/api/v1/knowledge-bases/{kb_name}/clear")
async def clear_knowledge_base_content(kb_name: str):
    """清空指定知识库的所有内容（文件和分块）"""
    try:
        rag = get_rag_instance(kb_name)
        success = rag.clear_knowledge_base(kb_name)
        
        if success:
            logger.info(f"知识库 {kb_name} 已清空")
            return {"message": f"知识库 '{kb_name}' 的所有内容已清空"}
        else:
            raise HTTPException(status_code=500, detail="清空知识库失败")
    
    except Exception as e:
        logger.error(f"清空文档失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/knowledge-bases/{kb_name}/files/{file_id}/process")
async def process_uploaded_file(kb_name: str, file_id: str):
    """处理已上传的文件为分块"""
    try:
        rag = get_rag_instance(kb_name)

        # 获取文件信息并处理为分块
        success = rag.process_file_to_chunks(file_id)

        if success:
            logger.info(f"文件处理完成: {file_id}")
            return {
                "message": "文件处理完成",
                "file_id": file_id,
                "chunk_count": rag.get_file_chunk_count(file_id)
            }
        else:
            raise HTTPException(status_code=500, detail="文件处理失败")

    except Exception as e:
        logger.error(f"处理文件失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 分块管理API

@app.post("/api/v1/chunks/search", response_model=ChunkSearchResponse)
async def search_chunks(request: ChunkSearchRequest):
    """搜索文档分块"""
    start_time = time.time()

    try:
        rag = get_rag_instance(request.knowledge_base)
        
        # 使用向量搜索找到相似的分块
        if not rag.vector_store:
            return ChunkSearchResponse(
                chunks=[],
                total=0,
                query=request.query,
                processing_time=time.time() - start_time
            )
        
        # 执行相似性搜索
        docs = rag.vector_store.similarity_search(
            request.query,
            k=request.limit
        )
        
        chunks = []
        for doc in docs:
            chunk = DocumentChunk(
                id=doc.metadata.get("chunk_id", str(uuid.uuid4())),
                content=doc.page_content,
                metadata=doc.metadata,
                created_at=datetime.now()
            )
            chunks.append(chunk)
        
        processing_time = time.time() - start_time
        
        return ChunkSearchResponse(
            chunks=chunks,
            total=len(chunks),
            query=request.query,
            processing_time=processing_time
        )
    
    except Exception as e:
        logger.error(f"分块搜索失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/chunks/{chunk_metadata_id}/details", response_model=ChunkSearchResponse)
async def get_chunk_details(chunk_metadata_id: str, knowledge_base: str = Query("default", description="知识库名称")):
    """获取指定分块元数据的所有分块详情"""
    start_time = time.time()

    try:
        rag = get_rag_instance(knowledge_base)
        chunks = rag.get_chunks_by_metadata_id(chunk_metadata_id)
        
        processing_time = time.time() - start_time
        
        return ChunkSearchResponse(
            chunks=chunks,
            total=len(chunks),
            query=f"chunk_metadata_id:{chunk_metadata_id}",
            processing_time=processing_time
        )
    
    except Exception as e:
        logger.error(f"获取分块详情失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/files/{file_id}/chunks", response_model=ChunkSearchResponse)
async def get_file_chunks(file_id: str, knowledge_base: str = Query("default", description="知识库名称")):
    """获取指定文件的所有分块"""
    start_time = time.time()

    try:
        rag = get_rag_instance(knowledge_base)
        chunks = rag.get_file_chunks(file_id)
        
        processing_time = time.time() - start_time
        
        return ChunkSearchResponse(
            chunks=chunks,
            total=len(chunks),
            query=f"file_id:{file_id}",
            processing_time=processing_time
        )
    
    except Exception as e:
        logger.error(f"获取文件分块失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


# 问答API

@app.post("/api/v1/query", response_model=QueryResponse)
async def query_knowledge_base(request: QueryRequest):
    """
    查询知识库（智能路由选择检索引擎）

    系统会自动分析查询特征，选择最佳检索引擎：
    - 向量检索：适合简单查询、快速匹配
    - PageIndex：适合复杂推理、结构化文档

    **使用方式：**

    1. **单知识库查询**（默认）：
       ```json
       {
         "question": "什么是机器学习？",
         "knowledge_base": "default"
       }
       ```

    2. **跨所有知识库查询**：
       ```json
       {
         "question": "什么是机器学习？",
         "knowledge_base": "all"
       }
       ```
    """
    try:
        start_time = time.time()

        if request.knowledge_base and request.knowledge_base != "all":
            query_router = get_query_router(request.knowledge_base)
            available_engines = query_router.get_available_engines()

            if not available_engines:
                return QueryResponse(
                    answer=f"知识库 '{request.knowledge_base}' 为空，请先上传文档。",
                    sources=[],
                    query=request.question,
                    processing_time=time.time() - start_time,
                    knowledge_base=request.knowledge_base
                )

            response, engine_used, routing_info = query_router.route_and_query(
                request.question, 
                request.top_k or 5
            )

            logger.info(
                f"[QUERY] Complete | KB: {request.knowledge_base} | "
                f"Engine: {engine_used.upper()} | "
                f"Type: {routing_info.get('query_type', 'unknown')} | "
                f"Score: {routing_info.get('complexity_score', 0)} | "
                f"Patterns: {routing_info.get('patterns_matched', [])} | "
                f"Q: {request.question[:50]}..."
            )

            return QueryResponse(
                answer=response.answer,
                sources=response.sources,
                query=request.question,
                processing_time=response.processing_time,
                knowledge_base=request.knowledge_base
            )

        else:
            rag_default = get_rag_instance()
            knowledge_bases = [rag_default.sqlite_config.collection_name]

            if not knowledge_bases:
                return QueryResponse(
                    answer="系统中没有任何知识库，请先创建知识库并上传文档。",
                    sources=[],
                    query=request.question,
                    processing_time=time.time() - start_time,
                    knowledge_base="all"
                )

            all_sources = []
            for kb_name in knowledge_bases:
                try:
                    query_router = get_query_router(kb_name)
                    response, engine = query_router.route_and_query(request.question, request.top_k or 3)
                    
                    for source in response.sources:
                        source["knowledge_base"] = kb_name
                        source["engine"] = engine
                        all_sources.append(source)
                        
                except Exception as e:
                    logger.warning(f"从知识库 '{kb_name}' 检索失败: {str(e)}")

            if not all_sources:
                return QueryResponse(
                    answer="所有知识库都为空，请先上传文档。",
                    sources=[],
                    query=request.question,
                    processing_time=time.time() - start_time,
                    knowledge_base="all"
                )

            rag = get_rag_instance(knowledge_bases[0])

            context = "\n\n".join([
                f"[来自: {s.get('knowledge_base', 'unknown')}]\n{s.get('content', '')}"
                for s in all_sources[:10]
            ])

            prompt = f"""基于以下来自不同知识库的信息，回答用户的问题。

上下文信息：
{context}

用户问题：{request.question}

请提供详细的答案："""

            answer = rag.chat_model.invoke(prompt).content

            processing_time = time.time() - start_time
            logger.info(f"跨知识库查询完成，搜索了 {len(knowledge_bases)} 个知识库")

            return QueryResponse(
                answer=answer,
                sources=all_sources[:5],
                query=request.question,
                processing_time=processing_time,
                knowledge_base="all"
            )

    except Exception as e:
        logger.error(f"问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/knowledge-bases/{kb_name}/query", response_model=QueryResponse)
async def query_knowledge_base_by_path(kb_name: str, request: QueryRequest):
    """
    通过路径查询指定知识库（前端兼容接口）

    与 `/api/v1/query` 功能相同，但通过URL路径指定知识库名称
    前端可以直接使用 POST /api/v1/knowledge-bases/{kbName}/query
    """
    # 将路径中的知识库名称设置到请求中
    request.knowledge_base = kb_name
    # 调用原有的查询函数
    return await query_knowledge_base(request)


@app.get("/api/v1/knowledge-bases/{kb_name}/query/stream")
async def query_knowledge_base_stream(
    kb_name: str,
    question: str = Query(..., description="用户问题"),
    top_k: int = Query(5, description="返回结果数量"),
    threshold: float = Query(0.7, description="相似度阈值")
):
    """
    流式查询知识库（使用SSE）

    通过Server-Sent Events (SSE)实现流式响应
    前端可以使用 EventSource 接收流式数据

    **使用方式：**
    GET /api/v1/knowledge-bases/{kbName}/query/stream?question=xxx&top_k=5

    **响应格式（SSE事件）：**
    - data: {"type": "thinking", "content": "正在搜索..."}
    - data: {"type": "chunk", "content": "部分答案"}
    - data: {"type": "sources", "sources": [...]}
    - data: {"type": "done", "done": true}
    """
    async def generate_stream():
        try:
            import json

            # 发送开始事件
            yield f"data: {json.dumps({'type': 'start', 'message': '开始查询'}, ensure_ascii=False)}\n\n"

            # 获取RAG实例
            rag = get_rag_instance(kb_name)

            if rag.get_chunk_count() == 0:
                yield f"data: {json.dumps({'type': 'error', 'message': f'知识库 {kb_name} 为空'}, ensure_ascii=False)}\n\n"
                yield f"data: {json.dumps({'type': 'done', 'done': True}, ensure_ascii=False)}\n\n"
                return

            # 发送搜索事件
            yield f"data: {json.dumps({'type': 'searching', 'message': '正在搜索相关文档...'}, ensure_ascii=False)}\n\n"

            # 执行查询
            start_time = time.time()
            response = rag.query(question)
            processing_time = time.time() - start_time

            # 模拟流式输出：将答案分段发送
            answer = response.answer
            chunk_size = 50  # 每次发送50个字符

            for i in range(0, len(answer), chunk_size):
                chunk = answer[i:i + chunk_size]
                yield f"data: {json.dumps({'type': 'chunk', 'content': chunk}, ensure_ascii=False)}\n\n"
                # 添加小延迟模拟流式效果
                await asyncio.sleep(0.05)

            # 发送源文档信息
            yield f"data: {json.dumps({'type': 'sources', 'sources': response.sources}, ensure_ascii=False)}\n\n"

            # 发送完成事件
            yield f"data: {json.dumps({'type': 'done', 'done': True, 'processing_time': processing_time, 'knowledge_base': kb_name}, ensure_ascii=False)}\n\n"

        except Exception as e:
            logger.error(f"流式查询失败: {str(e)}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)}, ensure_ascii=False)}\n\n"
            yield f"data: {json.dumps({'type': 'done', 'done': True}, ensure_ascii=False)}\n\n"

    return StreamingResponse(
        generate_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no"
        }
    )


# 任务管理API

@app.get("/api/v1/tasks/{task_id}", response_model=TaskStatus)
async def get_task_status(task_id: str):
    """获取任务状态"""
    try:
        # 从内存查询
        if task_id in progress_storage:
            task_data = progress_storage[task_id].copy()
            # 转换时间格式
            if isinstance(task_data.get("created_at"), str):
                task_data["created_at"] = datetime.fromisoformat(task_data["created_at"].replace("Z", "+00:00"))
            if isinstance(task_data.get("updated_at"), str):
                task_data["updated_at"] = datetime.fromisoformat(task_data["updated_at"].replace("Z", "+00:00"))
            return TaskStatus(**task_data)

        raise HTTPException(status_code=404, detail="任务不存在")

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"查询任务状态失败: {str(e)}")
        # 降级到内存查询
        if task_id in progress_storage:
            return TaskStatus(**progress_storage[task_id])
        raise HTTPException(status_code=500, detail="查询任务状态失败")


@app.get("/api/v1/progress/{task_id}", response_model=TaskStatus)
async def get_task_progress(task_id: str):
    """
    获取任务进度（前端兼容接口）

    与 `/api/v1/tasks/{task_id}` 功能相同，提供别名以兼容前端调用
    前端可以直接使用 GET /api/v1/progress/{taskId}
    """
    return await get_task_status(task_id)


@app.get("/api/v1/tasks", response_model=List[TaskStatus])
async def list_tasks(limit: int = Query(10, description="返回数量限制")):
    """获取任务列表"""
    try:
        # 从内存查询
        tasks = list(progress_storage.values())
        tasks.sort(key=lambda x: x.get("updated_at", datetime.now()), reverse=True)
        result = []
        for task in tasks[:limit]:
            task_data = task.copy()
            # 转换时间格式
            if isinstance(task_data.get("created_at"), str):
                task_data["created_at"] = datetime.fromisoformat(task_data["created_at"].replace("Z", "+00:00"))
            if isinstance(task_data.get("updated_at"), str):
                task_data["updated_at"] = datetime.fromisoformat(task_data["updated_at"].replace("Z", "+00:00"))
            result.append(TaskStatus(**task_data))
        return result

    except Exception as e:
        logger.error(f"查询任务列表失败: {str(e)}")
        # 降级到内存查询
        tasks = list(progress_storage.values())
        tasks.sort(key=lambda x: x.get("updated_at", datetime.now()), reverse=True)
        return [TaskStatus(**task) for task in tasks[:limit]]


@app.delete("/api/v1/tasks/cleanup")
async def cleanup_old_tasks(days_old: int = Query(7, description="删除多少天前的任务")):
    """清理旧任务"""
    try:
        # 清理内存中的旧任务
        current_time = datetime.now()
        old_task_ids = []
        for task_id, task_data in progress_storage.items():
            updated_at = task_data.get("updated_at")
            if isinstance(updated_at, str):
                updated_at = datetime.fromisoformat(updated_at.replace("Z", "+00:00"))
            elif not isinstance(updated_at, datetime):
                continue

            if (current_time - updated_at).days >= days_old:
                old_task_ids.append(task_id)

        for task_id in old_task_ids:
            del progress_storage[task_id]

        return {
            "message": f"已清理 {len(old_task_ids)} 个旧任务",
            "deleted_count": len(old_task_ids),
            "memory_cleaned": len(old_task_ids)
        }

    except Exception as e:
        logger.error(f"清理旧任务失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"清理旧任务失败: {str(e)}")


# 配置管理API

@app.get("/api/v1/config")
async def get_config():
    """获取当前配置"""
    try:
        rag = get_rag_instance()
        config = rag.get_config()
        
        return {
            "chat_model": config.chat_model,
            "embedding_model": config.embedding_model,
            "base_url": config.base_url,
            "chunk_size": config.chunk_size,
            "chunk_overlap": config.chunk_overlap,
            "top_k": config.top_k,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens
        }
    
    except Exception as e:
        logger.error(f"获取配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/config")
async def update_config(request: ConfigRequest):
    """更新配置"""
    try:
        global rag_instance

        # 获取当前配置
        current_config = get_rag_config()

        # 更新配置
        config_dict = current_config.__dict__.copy()

        for field, value in request.dict(exclude_unset=True).items():
            if value is not None:
                config_dict[field] = value

        new_config = RAGConfig(**config_dict)

        # 创建新的RAG实例
        sqlite_config = get_sqlite_config()
        rag_instance = SQLiteVecRAG(new_config, sqlite_config)

        logger.info("配置已更新")

        return {"message": "配置已更新", "config": config_dict}

    except Exception as e:
        logger.error(f"更新配置失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/admin/refresh-stats")
async def refresh_knowledge_base_stats():
    """手动刷新所有知识库统计数据"""
    try:
        # 刷新当前知识库
        rag = get_rag_instance()
        rag._update_knowledge_base_stats()
        return {
            "message": f"已刷新知识库 '{rag.sqlite_config.collection_name}' 的统计数据",
            "updated_knowledge_bases": 1
        }

    except Exception as e:
        logger.error(f"刷新统计数据失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stats")
async def get_system_stats():
    """
    获取系统统计信息（前端兼容接口）

    返回系统的整体统计数据，包括知识库、文件、分块等信息
    """
    try:
        rag = get_rag_instance()

        # 获取当前知识库的分块统计
        chunk_count = rag.get_chunk_count()

        # 获取文件列表
        files_info = rag.get_files_info()
        total_files = len(files_info)

        # 计算总文件大小
        total_file_size = sum(f.get("file_size", 0) for f in files_info)

        # 获取任务统计（从内存）
        total_tasks = len(progress_storage)
        completed_tasks = sum(1 for t in progress_storage.values() if t.get("status") == "completed")
        pending_tasks = sum(1 for t in progress_storage.values() if t.get("status") == "pending")
        processing_tasks = sum(1 for t in progress_storage.values() if t.get("status") == "processing")

        # 知识库信息
        kb_stats = [{
            "name": rag.sqlite_config.collection_name,
            "description": f"知识库 {rag.sqlite_config.collection_name}",
            "file_count": total_files,
            "chunk_count": chunk_count,
            "created_at": datetime.now().isoformat()
        }]

        return {
            "knowledge_bases": {
                "total": 1,
                "details": kb_stats
            },
            "files": {
                "total": total_files,
                "total_size": total_file_size
            },
            "chunks": {
                "total": chunk_count
            },
            "tasks": {
                "total": total_tasks,
                "completed": completed_tasks,
                "pending": pending_tasks,
                "processing": processing_tasks
            },
            "timestamp": datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"获取统计信息失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))




@app.post("/api/v1/admin/clear-cache")
async def clear_rag_cache():
    """清理RAG实例缓存（用于解决连接问题）"""
    global rag_instances_cache
    
    try:
        # 清理所有缓存的实例
        cleared_count = len(rag_instances_cache)
        
        # 尝试正确关闭所有实例的连接
        for kb_name, instance in rag_instances_cache.items():
            try:
                if hasattr(instance, '_db_engine') and instance._db_engine is not None:
                    instance._db_engine.dispose()
                    logger.info(f"已清理知识库 {kb_name} 的数据库连接")
            except Exception as e:
                logger.warning(f"清理知识库 {kb_name} 连接时出错: {str(e)}")
        
        # 清空缓存
        rag_instances_cache.clear()
        
        return {
            "message": f"已清理 {cleared_count} 个RAG实例缓存",
            "cleared_instances": cleared_count
        }
        
    except Exception as e:
        logger.error(f"清理RAG缓存失败: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))




if __name__ == "__main__":
    # 配置服务器参数
    host = os.getenv("API_HOST", "127.0.0.1")
    port = int(os.getenv("API_PORT", "8002"))
    
    logger.info(f"启动知识管理API服务器: http://{host}:{port}")
    
    uvicorn.run(
        "main:app",
        host=host,
        port=port,
        reload=True,
        log_level="info"
    )
