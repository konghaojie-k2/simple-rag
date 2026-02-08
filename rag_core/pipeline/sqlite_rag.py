#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基于SQLite + SQLiteVec的RAG流水线实现（使用LangChain官方集成）"""

import os
import time
import uuid
import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple, Union
from contextlib import contextmanager

from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from langchain_ollama import OllamaEmbeddings
from langchain_community.vectorstores import SQLiteVec
from langchain.schema import Document as LangchainDocument
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
from langchain_core.runnables.configurable import ConfigurableField

from ..config.models import RAGConfig, RAGResponse
from ..config.sqlite_config import SQLiteConfig
from ..utils.file_processor import FileProcessor
from ..utils.text_splitter import SmartTextSplitter
from ..utils.local_file_storage import LocalFileStorage
from ..utils.logger import rag_logger


class SQLiteVecRAG:
    """基于SQLite + SQLiteVec的RAG实现类（使用LangChain官方集成）"""

    def __init__(self, config: RAGConfig, sqlite_config: SQLiteConfig):
        """
        初始化RAG系统

        Args:
            config: RAG配置
            sqlite_config: SQLite配置
        """
        self.config = config
        self.sqlite_config = sqlite_config
        self.logger = rag_logger

        # 确保目录存在
        self.sqlite_config.ensure_directories()

        # 初始化组件
        self.file_processor = FileProcessor()
        self.text_splitter = SmartTextSplitter(
            chunk_size=config.chunk_size,
            chunk_overlap=config.chunk_overlap
        )
        self.file_storage = LocalFileStorage(sqlite_config.file_storage_path)

        # 设置代理
        self._setup_proxy()

        # 初始化模型
        self.chat_model = self._init_chat_model()
        self.embedding_model = self._init_embedding_model()

        # 初始化SQLiteVec向量存储（LangChain官方集成）
        self._init_vector_store()

        # 初始化检索链
        self._init_retrieval_chain()

        # 确保默认知识库存在
        self._ensure_knowledge_base()

        # 创建元数据表
        self._create_metadata_tables()

        self.logger.info(f"SQLiteVec RAG系统初始化完成 - 知识库: {sqlite_config.collection_name}")

    def _setup_proxy(self):
        """设置代理配置"""
        if self.config.http_proxy:
            os.environ['HTTP_PROXY'] = self.config.http_proxy
        if self.config.https_proxy:
            os.environ['HTTPS_PROXY'] = self.config.https_proxy
        if self.config.no_proxy:
            os.environ['NO_PROXY'] = self.config.no_proxy

    def _init_chat_model(self) -> ChatOpenAI:
        """初始化聊天模型"""
        try:
            return ChatOpenAI(
                model=self.config.chat_model,
                openai_api_key=self.config.api_key,
                openai_api_base=self.config.base_url,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                timeout=self.config.timeout
            )
        except Exception as e:
            self.logger.error(f"聊天模型初始化失败: {str(e)}")
            raise

    def _init_embedding_model(self):
        """初始化嵌入模型"""
        try:
            # 使用独立的Embedding配置（如果设置）
            embedding_base_url = self.config.embedding_base_url or self.config.base_url
            embedding_api_key = self.config.embedding_api_key or self.config.api_key

            # 检测是否使用 Ollama
            is_ollama = (
                "11434" in embedding_base_url or
                "localhost:11434" in embedding_base_url.lower() or
                "127.0.0.1:11434" in embedding_base_url.lower()
            )

            if is_ollama:
                # 使用 Ollama 原生 Embeddings
                self.logger.info(f"使用 Ollama Embeddings: {self.config.embedding_model}")
                return OllamaEmbeddings(
                    model=self.config.embedding_model,
                    base_url=embedding_base_url,
                )
            else:
                # 使用 OpenAI 兼容的 Embeddings
                check_embedding_ctx_length = True
                if "dashscope" in embedding_base_url.lower():
                    check_embedding_ctx_length = False

                self.logger.info(f"使用 OpenAI Embeddings: {self.config.embedding_model} @ {embedding_base_url}")
                return OpenAIEmbeddings(
                    model=self.config.embedding_model,
                    openai_api_key=embedding_api_key,
                    openai_api_base=embedding_base_url,
                    timeout=self.config.timeout,
                    check_embedding_ctx_length=check_embedding_ctx_length
                )
        except Exception as e:
            self.logger.error(f"嵌入模型初始化失败: {str(e)}")
            raise

    def _init_vector_store(self):
        """初始化SQLiteVec向量存储（LangChain官方集成）"""
        try:
            db_path = self.sqlite_config.db_path

            # 使用LangChain官方的SQLiteVec
            # collection_name 用于区分不同知识库的数据
            collection_name = self.sqlite_config.collection_name
            table_name = f"vec_{collection_name}"

            self.vector_store = SQLiteVec(
                table=table_name,
                connection=None,
                embedding=self.embedding_model,
                db_file=db_path
            )

            self.logger.info(f"SQLiteVec向量存储初始化完成 - DB: {db_path}, Table: {table_name}")

        except Exception as e:
            self.logger.error(f"向量存储初始化失败: {str(e)}")
            raise

    def _init_retrieval_chain(self):
        """初始化检索链"""
        try:
            prompt_template = """
使用以下上下文信息回答用户的问题。如果上下文中没有相关信息，请直接说明无法找到相关信息。

上下文信息:
{context}

问题: {question}

回答:"""

            prompt = PromptTemplate(
                template=prompt_template,
                input_variables=["context", "question"]
            )

            # 创建检索器
            retriever = self.vector_store.as_retriever(
                search_kwargs={"k": self.config.top_k}
            )

            # 创建检索问答链
            self.retrieval_chain = RetrievalQA.from_chain_type(
                llm=self.chat_model,
                chain_type="stuff",
                retriever=retriever,
                chain_type_kwargs={"prompt": prompt},
                return_source_documents=True
            )

            self.logger.info("检索链初始化完成")

        except Exception as e:
            self.logger.error(f"检索链初始化失败: {str(e)}")
            raise

    def _ensure_knowledge_base(self):
        """确保知识库记录存在"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            table_name = f"kb_{self.sqlite_config.collection_name}"

            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {table_name} (
                    id TEXT PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    description TEXT,
                    document_count INTEGER DEFAULT 0,
                    chunk_count INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)

            cursor.execute(f"""
                INSERT OR IGNORE INTO {table_name} (id, name, description, document_count, chunk_count, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                self.sqlite_config.collection_name,
                f"知识库 {self.sqlite_config.collection_name}",
                0, 0,
                datetime.now().isoformat(),
                datetime.now().isoformat()
            ))
            conn.commit()

    def _get_collection_table_name(self, collection_name: str = None) -> str:
        """获取指定知识库的元数据表名"""
        kb_name = collection_name or self.sqlite_config.collection_name
        return f"kb_{kb_name}"

    def _get_files_table_name(self, collection_name: str = None) -> str:
        """获取指定知识库的文件表名"""
        kb_name = collection_name or self.sqlite_config.collection_name
        return f"files_{kb_name}"

    def _get_metadata_table_name(self, collection_name: str = None) -> str:
        """获取指定知识库的元数据表名"""
        kb_name = collection_name or self.sqlite_config.collection_name
        return f"metadata_{kb_name}"

    @contextmanager
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.sqlite_config.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _create_metadata_tables(self, collection_name: str = None):
        """创建元数据表"""
        kb_name = collection_name or self.sqlite_config.collection_name
        files_table = self._get_files_table_name(kb_name)
        metadata_table = self._get_metadata_table_name(kb_name)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 文件表
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {files_table} (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    original_filename TEXT,
                    content_type TEXT,
                    file_size INTEGER,
                    file_hash TEXT,
                    storage_path TEXT,
                    collection_name TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)

            # 元数据表
            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {metadata_table} (
                    id TEXT PRIMARY KEY,
                    file_id TEXT,
                    filename TEXT NOT NULL,
                    content_type TEXT,
                    size INTEGER,
                    chunk_count INTEGER DEFAULT 0,
                    processed_content TEXT,
                    collection_name TEXT,
                    metadata TEXT,
                    created_at TEXT,
                    FOREIGN KEY (file_id) REFERENCES {files_table}(id)
                )
            """)

            conn.commit()

    def _store_file_metadata(self, original_docs: List[Document], split_docs: List[Document],
                              file_content: bytes = None, filename: str = None):
        """存储文件元数据"""
        import hashlib

        collection_name = self.sqlite_config.collection_name
        files_table = self._get_files_table_name(collection_name)
        metadata_table = self._get_metadata_table_name(collection_name)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            file_id = None

            # 如果有原始文件内容，先存储到文件表
            if file_content and filename:
                file_hash = hashlib.sha256(file_content).hexdigest()

                cursor.execute(f"SELECT id FROM {files_table} WHERE file_hash = ?", (file_hash,))
                existing = cursor.fetchone()

                if existing:
                    file_id = existing["id"]
                    self.logger.info(f"文件已存在，使用现有文件: {file_id}")
                else:
                    file_id = str(uuid.uuid4())
                    cursor.execute(f"""
                        INSERT INTO {files_table} (id, filename, original_filename, content_type, file_size, file_hash, storage_path, collection_name, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        file_id,
                        filename,
                        filename,
                        original_docs[0].metadata.get("content_type", "application/octet-stream") if original_docs else "application/octet-stream",
                        len(file_content),
                        file_hash,
                        "",
                        collection_name,
                        datetime.now().isoformat(),
                        datetime.now().isoformat()
                    ))
                    self.logger.info(f"新文件已存储: {file_id}")

            # 创建文档元数据记录
            for orig_doc in original_docs:
                chunk_count = sum(1 for split_doc in split_docs
                                if split_doc.metadata.get("source") == orig_doc.metadata.get("source"))

                doc_id = str(uuid.uuid4())
                cursor.execute(f"""
                    INSERT INTO {metadata_table} (id, file_id, filename, content_type, size, chunk_count, processed_content, collection_name, metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    doc_id,
                    file_id,
                    orig_doc.metadata.get("source", filename or "unknown"),
                    orig_doc.metadata.get("content_type", "text"),
                    len(orig_doc.content),
                    chunk_count,
                    orig_doc.content,
                    collection_name,
                    json.dumps(orig_doc.metadata, ensure_ascii=False),
                    datetime.now().isoformat()
                ))

            conn.commit()
            self._update_knowledge_base_stats()

    def add_file_chunks(self, file_documents: List[Document]) -> bool:
        """添加文件分块到知识库"""
        try:
            if not file_documents:
                return False

            self.logger.info(f"开始处理 {len(file_documents)} 个文档")

            # 先转换为 langchain Document 格式，因为 text_splitter 期望我们的自定义 Document 格式
            # 我们的 Document 使用 'content' 属性，langchain 使用 'page_content'
            our_format_docs = []
            for doc in file_documents:
                # 检测是 langchain Document 还是我们的自定义 Document
                if hasattr(doc, 'page_content'):
                    # langchain Document
                    our_doc = Document(content=doc.page_content, metadata=doc.metadata.copy())
                else:
                    # 已经是我们的 Document
                    our_doc = doc
                our_format_docs.append(our_doc)

            # 使用 text_splitter 处理（它期望我们的 Document 格式）
            split_documents = self.text_splitter.split_documents(our_format_docs)

            # 转换为 langchain 格式用于向量存储
            langchain_docs = []
            for doc in split_documents:
                doc_id = str(uuid.uuid4())
                metadata = doc.metadata.copy()
                metadata["doc_id"] = doc_id
                metadata["chunk_id"] = doc_id
                metadata["collection_name"] = self.sqlite_config.collection_name

                langchain_doc = LangchainDocument(
                    page_content=doc.content,
                    metadata=metadata
                )
                langchain_docs.append(langchain_doc)

            # 添加到向量存储
            if langchain_docs:
                ids = self.vector_store.add_documents(langchain_docs)
                self.logger.info(f"文档已添加到向量存储: {len(ids)} 个")

            # 存储元数据
            self._store_file_metadata(our_format_docs, split_documents)

            self.logger.info(f"文档添加完成，总计 {len(langchain_docs)} 个文档块")
            return True

        except Exception as e:
            self.logger.error(f"添加文档失败: {str(e)}")
            return False

    def add_file_chunks_from_file(self, file_path: str) -> bool:
        """从文件路径添加文件分块"""
        try:
            documents = self.file_processor.process_file(file_path)
            return self.add_file_chunks(documents)
        except Exception as e:
            self.logger.error(f"从文件添加文档失败: {str(e)}")
            return False

    def add_file_and_chunks(self, file_content: bytes, filename: str) -> bool:
        """从上传的文件添加原始文件和分块"""
        try:
            documents = self.file_processor.process_uploaded_file(file_content, filename)

            if not documents:
                return False

            self.logger.info(f"开始处理上传文件: {filename}")
            split_documents = self.text_splitter.split_documents(documents)

            langchain_docs = []
            for doc in split_documents:
                doc_id = str(uuid.uuid4())
                metadata = doc.metadata.copy()
                metadata["doc_id"] = doc_id
                metadata["chunk_id"] = doc_id
                metadata["collection_name"] = self.sqlite_config.collection_name

                langchain_doc = LangchainDocument(
                    page_content=doc.content,
                    metadata=metadata
                )
                langchain_docs.append(langchain_doc)

            # 添加到向量存储
            if langchain_docs:
                ids = self.vector_store.add_documents(langchain_docs)
                self.logger.info(f"文档已添加到向量存储: {len(ids)} 个")

            # 存储文件元数据和原始文件
            self._store_file_metadata(documents, split_documents, file_content, filename)

            self.logger.info(f"上传文件处理完成: {filename}，总计 {len(langchain_docs)} 个文档块")
            return True

        except Exception as e:
            self.logger.error(f"从上传文件添加文档失败: {str(e)}")
            return False

    def add_chunks_only(self, file_content: bytes, filename: str, file_id: str = None) -> bool:
        """从上传的文件只添加分块（不保存原始文件）"""
        try:
            documents = self.file_processor.process_uploaded_file(file_content, filename)

            if not documents:
                return False

            self.logger.info(f"开始处理上传文件: {filename}")
            split_documents = self.text_splitter.split_documents(documents)

            langchain_docs = []
            for doc in split_documents:
                doc_id = str(uuid.uuid4())
                metadata = doc.metadata.copy()
                metadata["doc_id"] = doc_id
                metadata["chunk_id"] = doc_id
                metadata["collection_name"] = self.sqlite_config.collection_name
                if file_id:
                    metadata["file_id"] = file_id

                langchain_doc = LangchainDocument(
                    page_content=doc.content,
                    metadata=metadata
                )
                langchain_docs.append(langchain_doc)

            # 添加到向量存储
            if langchain_docs:
                ids = self.vector_store.add_documents(langchain_docs)
                self.logger.info(f"文档已添加到向量存储: {len(ids)} 个")

            # 只存储分块元数据
            self._store_chunk_metadata_only(documents, split_documents, filename, file_id)

            self.logger.info(f"上传文件处理完成: {filename}，总计 {len(langchain_docs)} 个文档块（仅分块）")
            return True

        except Exception as e:
            self.logger.error(f"从上传文件添加文档失败: {str(e)}")
            return False

    def _store_chunk_metadata_only(self, original_docs: List[Document], split_docs: List[Document], filename: str, file_id: str = None):
        """存储分块元数据（不包含原始文件）"""
        collection_name = self.sqlite_config.collection_name
        files_table = self._get_files_table_name(collection_name)
        metadata_table = self._get_metadata_table_name(collection_name)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 如果没有提供file_id，检查是否已存在对应的原始文件
            linked_file_id = file_id
            if not linked_file_id:
                cursor.execute(f"""
                    SELECT id FROM {files_table}
                    WHERE original_filename = ?
                """, (filename,))

                existing = cursor.fetchone()
                if existing:
                    linked_file_id = existing["id"]

            for orig_doc in original_docs:
                chunk_count = sum(1 for doc in split_docs
                                if doc.metadata.get("source") == orig_doc.metadata.get("source", filename))

                doc_id = str(uuid.uuid4())
                cursor.execute(f"""
                    INSERT INTO {metadata_table} (id, file_id, filename, content_type, size, chunk_count, processed_content, collection_name, metadata, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    doc_id,
                    linked_file_id,
                    orig_doc.metadata.get("source", filename or "unknown"),
                    orig_doc.metadata.get("content_type", "text"),
                    len(orig_doc.content),
                    chunk_count,
                    orig_doc.content,
                    collection_name,
                    json.dumps(orig_doc.metadata, ensure_ascii=False),
                    datetime.now().isoformat()
                ))

            conn.commit()
            self._update_knowledge_base_stats()

    def store_raw_file_only(self, file_content: bytes, filename: str) -> str:
        """只保存原始文件（不分块处理），返回file_id"""
        try:
            import hashlib

            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)

            # 确保元数据表已创建
            self._create_metadata_tables()

            # 存储到本地文件系统
            file_info = self.file_storage.store_file(
                file_content=file_content,
                filename=filename,
                collection_name=collection_name
            )

            # 存储到数据库
            with self._get_connection() as conn:
                cursor = conn.cursor()
                file_hash = hashlib.sha256(file_content).hexdigest()

                cursor.execute(f"""
                    INSERT INTO {files_table} (id, filename, original_filename, content_type, file_size, file_hash, storage_path, collection_name, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    file_info["id"],
                    file_info["filename"],
                    file_info["original_filename"],
                    "application/octet-stream",
                    file_info["file_size"],
                    file_info["file_hash"],
                    file_info["storage_path"],
                    collection_name,
                    file_info["created_at"],
                    datetime.now().isoformat()
                ))
                conn.commit()

            self.logger.info(f"原始文件已保存: {filename}, ID: {file_info['id']}")
            return file_info["id"]

        except Exception as e:
            self.logger.error(f"保存原始文件失败: {str(e)}")
            return None

    def process_file_to_chunks(self, file_id: str) -> bool:
        """处理已上传的文件为分块"""
        try:
            # 获取文件信息
            file_info = self.get_single_file_info(file_id)
            if not file_info:
                self.logger.error(f"文件不存在: {file_id}")
                return False

            # 读取文件内容
            from pathlib import Path
            storage_path = Path(file_info["storage_path"])
            if not storage_path.exists():
                self.logger.error(f"文件不存在于存储路径: {storage_path}")
                return False

            file_content = storage_path.read_bytes()
            filename = file_info["original_filename"] or file_info["filename"]

            # 处理为分块
            success = self.add_chunks_only(file_content, filename, file_id)

            if success:
                self.logger.info(f"文件处理完成: {filename}, file_id: {file_id}")
            return success

        except Exception as e:
            self.logger.error(f"处理文件为分块失败: {str(e)}")
            return False

    def get_file_chunk_count(self, file_id: str) -> int:
        """获取文件的分块数量"""
        try:
            collection_name = self.sqlite_config.collection_name
            metadata_table = self._get_metadata_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT chunk_count FROM {metadata_table} WHERE file_id = ?", (file_id,))
                row = cursor.fetchone()
                return row[0] if row and row[0] else 0

        except Exception as e:
            self.logger.error(f"获取文件分块数量失败: {str(e)}")
            return 0

    def _update_knowledge_base_stats(self, kb_name: str = None):
        """更新知识库统计信息"""
        if kb_name is None:
            kb_name = self.sqlite_config.collection_name

        table_name = self._get_collection_table_name(kb_name)
        files_table = self._get_files_table_name(kb_name)
        metadata_table = self._get_metadata_table_name(kb_name)

        with self._get_connection() as conn:
            cursor = conn.cursor()

            # 统计文档数量
            cursor.execute(f"SELECT COUNT(*) FROM {metadata_table}")
            document_count = cursor.fetchone()[0] or 0

            # 统计分块数量
            cursor.execute(f"SELECT COALESCE(SUM(chunk_count), 0) FROM {metadata_table}")
            chunk_count = cursor.fetchone()[0] or 0

            # 更新知识库记录
            cursor.execute(f"""
                UPDATE {table_name}
                SET document_count = ?, chunk_count = ?, updated_at = ?
                WHERE name = ?
            """, (document_count, chunk_count, datetime.now().isoformat(), kb_name))

            conn.commit()

        self.logger.info(f"知识库 '{kb_name}' 统计已更新: 文件数={document_count}, 分块数={chunk_count}")

    def query(self, question: str, **kwargs) -> RAGResponse:
        """查询知识库"""
        start_time = time.time()

        try:
            doc_count = self.get_chunk_count()
            self.logger.info(f"当前文档数量: {doc_count}")

            if doc_count == 0 or not self.retrieval_chain:
                return RAGResponse(
                    answer="知识库为空，请先上传文档。",
                    query=question,
                    processing_time=time.time() - start_time
                )

            # 执行检索问答
            result = self.retrieval_chain.invoke({"query": question})

            # 处理源文档
            sources = []
            if "source_documents" in result:
                for doc in result["source_documents"]:
                    source_info = {
                        "content": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                        "metadata": doc.metadata
                    }
                    sources.append(source_info)

            processing_time = time.time() - start_time

            response = RAGResponse(
                answer=result["result"],
                sources=sources,
                query=question,
                processing_time=processing_time
            )

            self.logger.info(f"查询完成，耗时: {processing_time:.2f}秒")
            return response

        except Exception as e:
            self.logger.error(f"查询失败: {str(e)}")
            return RAGResponse(
                answer=f"查询过程中发生错误: {str(e)}",
                query=question,
                processing_time=time.time() - start_time
            )

    def get_chunk_count(self) -> int:
        """获取分块数量"""
        collection_name = self.sqlite_config.collection_name
        metadata_table = self._get_metadata_table_name(collection_name)

        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(f"SELECT COALESCE(SUM(chunk_count), 0) FROM {metadata_table}")
            result = cursor.fetchone()[0]
            return result or 0

    def get_chunks_info(self) -> List[Dict[str, Any]]:
        """获取分块信息列表"""
        try:
            collection_name = self.sqlite_config.collection_name
            metadata_table = self._get_metadata_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"""
                    SELECT id, filename, content_type, size, chunk_count, collection_name, created_at, metadata
                    FROM {metadata_table}
                    WHERE collection_name = ? AND chunk_count > 0
                    ORDER BY created_at DESC
                """, (collection_name,))

                results = []
                for row in cursor.fetchall():
                    metadata = json.loads(row["metadata"]) if row["metadata"] else {}

                    results.append({
                        "id": row["id"],
                        "filename": row["filename"],
                        "content_type": row["content_type"],
                        "size": row["size"],
                        "chunk_count": row["chunk_count"],
                        "collection_name": row["collection_name"],
                        "created_at": row["created_at"],
                        "metadata": metadata
                    })

                return results

        except Exception as e:
            self.logger.error(f"获取文档信息失败: {str(e)}")
            return []

    def get_files_info(self) -> List[Dict[str, Any]]:
        """获取原始文件信息列表"""
        try:
            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"""
                    SELECT * FROM {files_table}
                    WHERE collection_name = ?
                    ORDER BY created_at DESC
                """, (collection_name,))

                results = []
                for row in cursor.fetchall():
                    results.append({
                        "id": row["id"],
                        "filename": row["filename"],
                        "original_filename": row["original_filename"],
                        "content_type": row["content_type"],
                        "file_size": row["file_size"],
                        "file_hash": row["file_hash"],
                        "collection_name": row["collection_name"],
                        "created_at": row["created_at"]
                    })

                return results

        except Exception as e:
            self.logger.error(f"获取文件信息失败: {str(e)}")
            return []

    def get_single_file_info(self, file_id: str) -> Optional[Dict[str, Any]]:
        """获取单个文件信息"""
        try:
            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"SELECT * FROM {files_table} WHERE id = ?", (file_id,))
                row = cursor.fetchone()

                if row:
                    return {
                        "id": row["id"],
                        "filename": row["filename"],
                        "original_filename": row["original_filename"],
                        "content_type": row["content_type"],
                        "file_size": row["file_size"],
                        "file_hash": row["file_hash"],
                        "storage_path": row["storage_path"],
                        "collection_name": row["collection_name"],
                        "created_at": row["created_at"]
                    }
                return None

        except Exception as e:
            self.logger.error(f"获取文件信息失败: {str(e)}")
            return None

    def get_file_content(self, file_id: str) -> Optional[Tuple[str, str, bytes]]:
        """获取原始文件内容"""
        try:
            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"SELECT * FROM {files_table} WHERE id = ?", (file_id,))
                row = cursor.fetchone()

                if row and row["storage_path"]:
                    file_path = Path(row["storage_path"])
                    if file_path.exists():
                        content = file_path.read_bytes()
                        return (row["original_filename"], row["content_type"], content)

            return None

        except Exception as e:
            self.logger.error(f"获取文件内容失败: {str(e)}")
            return None

    def delete_chunks_only(self, metadata_id: str) -> bool:
        """只删除分块数据"""
        try:
            collection_name = self.sqlite_config.collection_name
            metadata_table = self._get_metadata_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 获取文件名
                cursor.execute(f"SELECT filename FROM {metadata_table} WHERE id = ?", (metadata_id,))
                row = cursor.fetchone()

                if not row:
                    self.logger.warning(f"分块元数据不存在: {metadata_id}")
                    return False

                filename = row["filename"]

                # 更新分块元数据
                cursor.execute(f"UPDATE {metadata_table} SET chunk_count = 0 WHERE id = ?", (metadata_id,))

                conn.commit()
                self._update_knowledge_base_stats()

                self.logger.info(f"分块已删除（保留原始文件）: {metadata_id}")
                return True

        except Exception as e:
            self.logger.error(f"删除分块失败: {str(e)}")
            return False

    def delete_file_and_chunks(self, file_id: str) -> bool:
        """删除原始文件及其关联的所有分块"""
        try:
            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)
            metadata_table = self._get_metadata_table_name(collection_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 获取文件信息
                cursor.execute(f"SELECT filename, storage_path FROM {files_table} WHERE id = ?", (file_id,))
                row = cursor.fetchone()

                if not row:
                    self.logger.warning(f"文件不存在: {file_id}")
                    return False

                filename = row["filename"]
                storage_path = row["storage_path"]

                # 删除关联的文档元数据
                cursor.execute(f"DELETE FROM {metadata_table} WHERE file_id = ?", (file_id,))

                # 删除原始文件记录
                cursor.execute(f"DELETE FROM {files_table} WHERE id = ?", (file_id,))

                # 删除物理文件
                if storage_path:
                    try:
                        Path(storage_path).unlink()
                    except Exception:
                        pass

                conn.commit()
                self._update_knowledge_base_stats()

                self.logger.info(f"文件及其关联分块删除完成: {file_id}")
                return True

        except Exception as e:
            self.logger.error(f"删除文件失败: {str(e)}")
            return False

    def clear_chunks(self) -> bool:
        """清空当前知识库的所有内容（包括数据库记录和物理文件）"""
        try:
            collection_name = self.sqlite_config.collection_name
            table_name = self._get_collection_table_name(collection_name)
            files_table = self._get_files_table_name(collection_name)
            metadata_table = self._get_metadata_table_name(collection_name)
            vec_table = f"vec_{collection_name}"

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 1. 获取所有文件的存储路径（用于删除物理文件）
                cursor.execute(f"SELECT storage_path FROM {files_table}")
                file_paths = [row[0] for row in cursor.fetchall() if row[0]]

                # 2. 清空向量表（包括SQLite-vec创建的子表）
                try:
                    cursor.execute(f"DELETE FROM {vec_table}")
                except Exception as e:
                    self.logger.warning(f"清空向量表失败: {str(e)}")

                # 尝试删除向量子表（如果存在）
                vec_subtables = [
                    f"{vec_table}_vec",
                    f"{vec_table}_vec_chunks",
                    f"{vec_table}_vec_rowids",
                    f"{vec_table}_vec_info",
                    f"{vec_table}_vec_vector_chunks00"
                ]
                for subtable in vec_subtables:
                    try:
                        cursor.execute(f"DELETE FROM {subtable}")
                    except Exception:
                        pass

                # 3. 清空元数据表
                cursor.execute(f"DELETE FROM {metadata_table}")

                # 4. 清空文件表
                cursor.execute(f"DELETE FROM {files_table}")

                # 5. 重置知识库记录
                cursor.execute(f"UPDATE {table_name} SET document_count = 0, chunk_count = 0 WHERE name = ?", (collection_name,))

                # 重置自增序列
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name IN (?, ?, ?)",
                             (vec_table, metadata_table, files_table))

                conn.commit()
                self._update_knowledge_base_stats()

            # 6. 删除物理文件
            deleted_files = 0
            for file_path in file_paths:
                try:
                    Path(file_path).unlink()
                    deleted_files += 1
                except Exception as e:
                    self.logger.warning(f"删除物理文件失败: {file_path}, 错误: {e}")

            self.logger.info(f"知识库 '{collection_name}' 清空完成 (删除了 {deleted_files} 个物理文件)")
            return True

        except Exception as e:
            self.logger.error(f"清空知识库失败: {str(e)}")
            return False

    def clear_knowledge_base(self, kb_name: str) -> bool:
        """清空指定知识库的所有内容（包括数据库记录和物理文件）"""
        try:
            table_name = self._get_collection_table_name(kb_name)
            files_table = self._get_files_table_name(kb_name)
            metadata_table = self._get_metadata_table_name(kb_name)
            vec_table = f"vec_{kb_name}"

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 1. 获取所有文件的存储路径（用于删除物理文件）
                cursor.execute(f"SELECT storage_path FROM {files_table}")
                file_paths = [row[0] for row in cursor.fetchall() if row[0]]

                # 2. 清空向量表（包括SQLite-vec创建的子表）
                # SQLite-vec会创建以下子表：vec_{kb_name}_vec, vec_{kb_name}_vec_chunks等
                try:
                    cursor.execute(f"DELETE FROM {vec_table}")
                except Exception:
                    pass

                # 尝试删除向量子表（如果存在）
                vec_subtables = [
                    f"{vec_table}_vec",
                    f"{vec_table}_vec_chunks",
                    f"{vec_table}_vec_rowids",
                    f"{vec_table}_vec_info",
                    f"{vec_table}_vec_vector_chunks00"
                ]
                for subtable in vec_subtables:
                    try:
                        cursor.execute(f"DELETE FROM {subtable}")
                    except Exception:
                        pass

                # 3. 清空元数据表
                cursor.execute(f"DELETE FROM {metadata_table}")

                # 4. 清空文件表
                cursor.execute(f"DELETE FROM {files_table}")

                # 5. 删除知识库记录
                cursor.execute(f"DELETE FROM {table_name} WHERE name = ?", (kb_name,))

                # 重置自增序列
                cursor.execute(f"DELETE FROM sqlite_sequence WHERE name IN (?, ?, ?, ?)",
                             (vec_table, metadata_table, files_table, table_name))

                conn.commit()

            # 6. 删除物理文件
            deleted_files = 0
            for file_path in file_paths:
                try:
                    Path(file_path).unlink()
                    deleted_files += 1
                except Exception as e:
                    self.logger.warning(f"删除物理文件失败: {file_path}, 错误: {e}")

            self.logger.info(f"知识库 {kb_name} 清空完成 (删除了 {deleted_files} 个物理文件)")
            return True

        except Exception as e:
            self.logger.error(f"清空知识库失败: {str(e)}")
            return False

    def get_files_by_knowledge_base(self, kb_name: str) -> List[Dict[str, Any]]:
        """获取指定知识库的文件列表"""
        try:
            files_table = self._get_files_table_name(kb_name)
            metadata_table = self._get_metadata_table_name(kb_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"SELECT * FROM {files_table} ORDER BY created_at DESC")

                results = []
                for row in cursor.fetchall():
                    # 计算分块数量
                    cursor.execute(f"SELECT COALESCE(SUM(chunk_count), 0) FROM {metadata_table} WHERE file_id = ?", (row["id"],))
                    chunk_count = cursor.fetchone()[0] or 0

                    results.append({
                        "id": row["id"],
                        "filename": row["filename"],
                        "original_filename": row["original_filename"],
                        "content_type": row["content_type"],
                        "file_size": row["file_size"],
                        "file_hash": row["file_hash"],
                        "collection_name": row["collection_name"],
                        "chunk_count": chunk_count,
                        "created_at": row["created_at"]
                    })

                return results

        except Exception as e:
            self.logger.error(f"获取知识库文件列表失败: {str(e)}")
            return []

    def get_single_file_info_by_kb(self, file_id: str, kb_name: str) -> Optional[Dict[str, Any]]:
        """获取指定知识库中的单个文件信息"""
        try:
            files_table = self._get_files_table_name(kb_name)
            metadata_table = self._get_metadata_table_name(kb_name)

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"SELECT * FROM {files_table} WHERE id = ? AND collection_name = ?", (file_id, kb_name))
                row = cursor.fetchone()

                if not row:
                    return None

                # 计算分块数量
                cursor.execute(f"SELECT COALESCE(SUM(chunk_count), 0) FROM {metadata_table} WHERE file_id = ?", (row["id"],))
                chunk_count = cursor.fetchone()[0] or 0

                return {
                    "id": row["id"],
                    "filename": row["filename"],
                    "original_filename": row["original_filename"],
                    "content_type": row["content_type"],
                    "file_size": row["file_size"],
                    "file_hash": row["file_hash"],
                    "collection_name": row["collection_name"],
                    "chunk_count": chunk_count,
                    "created_at": row["created_at"]
                }

        except Exception as e:
            self.logger.error(f"获取文件信息失败: {str(e)}")
            return None

    def get_chunks_by_metadata_id(self, metadata_id: str) -> List[Dict[str, Any]]:
        """根据document_metadata.id获取分块"""
        try:
            collection_name = self.sqlite_config.collection_name
            metadata_table = self._get_metadata_table_name(collection_name)
            vec_table = f"vec_{collection_name}"

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 获取文档信息
                cursor.execute(f"SELECT filename FROM {metadata_table} WHERE id = ?", (metadata_id,))
                row = cursor.fetchone()

                if not row:
                    return []

                filename = row["filename"]

                # 从向量存储中查询相关分块
                # SQLiteVec 存储的 metadata 中包含 source 信息
                chunks = []
                try:
                    # 直接查询 SQLite 数据库中的向量表
                    # SQLiteVec 使用 JSON 存储 metadata
                    cursor.execute(f"""
                        SELECT rowid, text, metadata 
                        FROM {vec_table}
                        WHERE metadata LIKE ?
                    """, (f'%"source"%{filename}%',))

                    for row in cursor.fetchall():
                        try:
                            meta = json.loads(row["metadata"]) if row["metadata"] else {}
                            chunk = {
                                "id": meta.get("chunk_id", str(uuid.uuid4())),
                                "content": row["text"],
                                "metadata": meta,
                                "created_at": datetime.now()
                            }
                            chunks.append(chunk)
                        except json.JSONDecodeError:
                            continue

                except Exception as e:
                    self.logger.warning(f"向量表查询失败，尝试降级方案: {str(e)}")
                    # 降级方案：直接查询元数据表
                    cursor.execute(f"""
                        SELECT processed_content FROM {metadata_table}
                        WHERE id = ?
                    """, (metadata_id,))
                    meta_row = cursor.fetchone()
                    if meta_row:
                        # 返回处理后的内容作为单个分块
                        chunk = {
                            "id": metadata_id,
                            "content": meta_row["processed_content"] or "",
                            "metadata": {"source": filename},
                            "created_at": datetime.now()
                        }
                        chunks.append(chunk)

                return chunks

        except Exception as e:
            self.logger.error(f"根据元数据ID获取分块失败: {str(e)}")
            return []

    def get_file_chunks(self, file_id: str) -> List[Dict[str, Any]]:
        """获取指定文件的所有分块"""
        try:
            collection_name = self.sqlite_config.collection_name
            files_table = self._get_files_table_name(collection_name)
            vec_table = f"vec_{collection_name}"

            with self._get_connection() as conn:
                cursor = conn.cursor()

                # 获取文件信息
                cursor.execute(f"SELECT filename FROM {files_table} WHERE id = ?", (file_id,))
                row = cursor.fetchone()

                if not row:
                    return []

                filename = row["filename"]

                # 从向量存储中查询相关分块
                chunks = []
                try:
                    # 直接查询 SQLite 数据库中的向量表
                    cursor.execute(f"""
                        SELECT rowid, text, metadata 
                        FROM {vec_table}
                        WHERE metadata LIKE ?
                    """, (f'%"source"%{filename}%',))

                    for row in cursor.fetchall():
                        try:
                            meta = json.loads(row["metadata"]) if row["metadata"] else {}
                            chunk = {
                                "id": meta.get("chunk_id", str(uuid.uuid4())),
                                "content": row["text"],
                                "metadata": meta,
                                "created_at": datetime.now()
                            }
                            chunks.append(chunk)
                        except json.JSONDecodeError:
                            continue

                except Exception as e:
                    self.logger.warning(f"向量表查询失败，尝试降级方案: {str(e)}")
                    # 降级方案：从元数据表获取
                    metadata_table = self._get_metadata_table_name(collection_name)
                    cursor.execute(f"""
                        SELECT processed_content FROM {metadata_table}
                        WHERE file_id = ?
                    """, (file_id,))
                    meta_rows = cursor.fetchall()
                    for meta_row in meta_rows:
                        chunk = {
                            "id": str(uuid.uuid4()),
                            "content": meta_row["processed_content"] or "",
                            "metadata": {"source": filename},
                            "created_at": datetime.now()
                        }
                        chunks.append(chunk)

                return chunks

        except Exception as e:
            self.logger.error(f"获取文件分块失败: {str(e)}")
            return []

    def get_config(self) -> RAGConfig:
        """获取当前配置"""
        return self.config

    def update_config(self, new_config: RAGConfig) -> bool:
        """更新配置"""
        try:
            self.config = new_config

            # 重新初始化模型
            self.chat_model = self._init_chat_model()
            self.embedding_model = self._init_embedding_model()

            # 更新文本分割器
            self.text_splitter = SmartTextSplitter(
                chunk_size=new_config.chunk_size,
                chunk_overlap=new_config.chunk_overlap
            )

            # 重新初始化向量存储和检索链
            self._init_vector_store()
            self._init_retrieval_chain()

            self.logger.info("配置更新完成")
            return True

        except Exception as e:
            self.logger.error(f"配置更新失败: {str(e)}")
            return False
