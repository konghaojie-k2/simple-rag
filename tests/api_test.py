#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG知识管理系统 API测试套件

测试范围：
- 健康检查
- 知识库管理
- 文件上传与处理
- 文件列表与查询
- RAG查询
- 任务管理
- 配置管理
"""

import os
import sys
import io
import time
import tempfile
from pathlib import Path
from typing import Generator
from datetime import datetime

import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 导入API服务器
from api_server.main import app, get_rag_config, get_sqlite_config, rag_instances_cache


# ==================== 测试配置 ====================

class TestConfig:
    """测试配置常量"""
    API_HOST = "127.0.0.1"
    API_PORT = 8002
    TEST_KNOWLEDGE_BASE = "test_kb"
    TEST_FILE_CONTENT = "This is a test document for RAG system testing.\n\n" \
                        "It contains multiple paragraphs.\n\n" \
                        "Each paragraph will be split into chunks for vector storage."
    TEST_FILE_NAME = "test_document.txt"
    TEST_PDF_NAME = "test.pdf"
    UNSUPPORTED_FILE = "test.exe"
    INVALID_FILE_ID = "nonexistent-file-id"
    INVALID_TASK_ID = "nonexistent-task-id"


# ==================== Fixture定义 ====================

@pytest.fixture(scope="session")
def test_db_path(tmp_path_factory) -> str:
    """创建测试数据库路径"""
    db_dir = tmp_path_factory.mktemp("test_db")
    return str(db_dir / "test_vector_store.db")


@pytest.fixture(scope="session")
def test_storage_path(tmp_path_factory) -> str:
    """创建测试文件存储路径"""
    return str(tmp_path_factory.mktemp("test_files"))


@pytest.fixture(scope="function", autouse=True)
def setup_test_env(test_db_path: str, test_storage_path: str, monkeypatch):
    """设置测试环境变量"""
    # 设置测试环境变量
    monkeypatch.setenv("SQLITE_DB_PATH", test_db_path)
    monkeypatch.setenv("FILE_STORAGE_PATH", test_storage_path)
    monkeypatch.setenv("SQLITE_COLLECTION_NAME", "test_default")
    monkeypatch.setenv("LOG_LEVEL", "WARNING")  # 减少测试日志输出

    # 清理RAG实例缓存
    rag_instances_cache.clear()

    yield

    # 测试后清理
    rag_instances_cache.clear()


@pytest.fixture(scope="function")
async def async_client() -> AsyncClient:
    """创建异步HTTP客户端"""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture(scope="function")
def test_text_file() -> Generator[bytes, None, None]:
    """创建测试文本文件"""
    yield TestConfig.TEST_FILE_CONTENT.encode('utf-8')


@pytest.fixture(scope="function")
def test_pdf_file() -> Generator[bytes, None, None]:
    """创建测试PDF文件（简化版，实际应为有效PDF）"""
    # 简单的PDF文件头（用于测试文件类型检查）
    pdf_header = b"%PDF-1.4\n"
    yield pdf_header + b"Test PDF content"


@pytest.fixture(scope="function")
def empty_file() -> Generator[bytes, None, None]:
    """创建空文件"""
    yield b""


@pytest.fixture(scope="function")
def unsupported_file() -> Generator[bytes, None, None]:
    """创建不支持的文件类型"""
    yield b"MZ\x90\x00"  # PE文件头


# ==================== 健康检查测试 ====================

class TestHealthCheck:
    """健康检查API测试"""

    @pytest.mark.asyncio
    async def test_health_check_success(self, async_client: AsyncClient):
        """测试健康检查成功"""
        response = await async_client.get("/health")

        assert response.status_code == 200
        data = response.json()

        assert "status" in data
        assert data["status"] == "healthy"
        assert "mode" in data
        assert data["mode"] == "SQLite"
        assert "timestamp" in data
        assert "system_stats" in data
        assert "summary" in data

    @pytest.mark.asyncio
    async def test_root_endpoint(self, async_client: AsyncClient):
        """测试根路径"""
        response = await async_client.get("/")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "version" in data
        assert "description" in data


# ==================== 知识库管理测试 ====================

class TestKnowledgeBases:
    """知识库管理API测试"""

    @pytest.mark.asyncio
    async def test_list_knowledge_bases(self, async_client: AsyncClient):
        """测试获取知识库列表"""
        response = await async_client.get("/api/v1/knowledge-bases")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)
        # 默认应该至少有一个知识库
        if len(data) > 0:
            kb = data[0]
            assert "name" in kb
            assert "file_count" in kb
            assert "chunk_count" in kb

    @pytest.mark.asyncio
    async def test_get_knowledge_base_info(self, async_client: AsyncClient):
        """测试获取单个知识库信息"""
        response = await async_client.get("/api/v1/knowledge-bases/default")

        # 可能返回404或200，取决于知识库是否存在
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "name" in data
            assert data["name"] == "default"
            assert "file_count" in data
            assert "chunk_count" in data

    @pytest.mark.asyncio
    async def test_create_knowledge_base(self, async_client: AsyncClient):
        """测试创建新知识库"""
        new_kb_name = "test_new_kb"
        payload = {
            "name": new_kb_name,
            "description": "Test knowledge base"
        }

        response = await async_client.post("/api/v1/knowledge-bases", json=payload)

        assert response.status_code == 201
        data = response.json()
        assert "message" in data
        assert "data" in data
        assert data["data"]["name"] == new_kb_name

    @pytest.mark.asyncio
    async def test_create_duplicate_knowledge_base(self, async_client: AsyncClient):
        """测试创建重复知识库（应该失败）"""
        kb_name = "test_duplicate_kb"
        payload = {"name": kb_name, "description": "Test"}

        # 第一次创建应该成功
        response1 = await async_client.post("/api/v1/knowledge-bases", json=payload)
        assert response1.status_code == 201

        # 第二次创建应该失败
        response2 = await async_client.post("/api/v1/knowledge-bases", json=payload)
        assert response2.status_code in [400, 500]

    @pytest.mark.asyncio
    async def test_delete_knowledge_base(self, async_client: AsyncClient):
        """测试删除知识库"""
        kb_name = "test_delete_kb"

        # 先创建知识库
        payload = {"name": kb_name, "description": "Test"}
        await async_client.post("/api/v1/knowledge-bases", json=payload)

        # 删除知识库
        response = await async_client.delete(f"/api/v1/knowledge-bases/{kb_name}")

        assert response.status_code == 200
        data = response.json()
        assert "message" in data


# ==================== 文件上传测试 ====================

class TestFileUpload:
    """文件上传API测试"""

    @pytest.mark.asyncio
    async def test_upload_text_file(self, async_client: AsyncClient, test_text_file: bytes):
        """测试上传文本文件"""
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }

        response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert response.status_code == 200
        data = response.json()

        assert "file_id" in data
        assert data["file_id"] is not None
        assert "message" in data
        assert data["message"] == "文件上传成功"
        assert "filename" in data

    @pytest.mark.asyncio
    async def test_upload_pdf_file(self, async_client: AsyncClient, test_pdf_file: bytes):
        """测试上传PDF文件"""
        files = {
            "file": (TestConfig.TEST_PDF_NAME, test_pdf_file, "application/pdf")
        }

        response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert response.status_code == 200
        data = response.json()

        assert "file_id" in data
        assert data["file_id"] is not None

    @pytest.mark.asyncio
    async def test_upload_empty_file(self, async_client: AsyncClient, empty_file: bytes):
        """测试上传空文件（应该失败）"""
        files = {
            "file": ("empty.txt", empty_file, "text/plain")
        }

        response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_unsupported_file(self, async_client: AsyncClient, unsupported_file: bytes):
        """测试上传不支持的文件类型（应该失败）"""
        files = {
            "file": (TestConfig.UNSUPPORTED_FILE, unsupported_file, "application/x-msdownload")
        }

        response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert response.status_code == 400

    @pytest.mark.asyncio
    async def test_upload_to_nonexistent_kb(self, async_client: AsyncClient, test_text_file: bytes):
        """测试上传到不存在的知识库"""
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }

        response = await async_client.post(
            f"/api/v1/knowledge-bases/nonexistent_kb/files/upload",
            files=files
        )

        # 可能返回200（自动创建知识库）或404
        assert response.status_code in [200, 404, 500]


# ==================== 文件处理测试 ====================

class TestFileProcessing:
    """文件处理API测试"""

    @pytest.mark.asyncio
    async def test_process_uploaded_file(
        self,
        async_client: AsyncClient,
        test_text_file: bytes
    ):
        """测试处理已上传的文件"""
        # 先上传文件
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }
        upload_response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert upload_response.status_code == 200
        file_id = upload_response.json()["file_id"]

        # 处理文件
        process_response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/{file_id}/process"
        )

        assert process_response.status_code == 200
        data = process_response.json()

        assert "message" in data
        assert "file_id" in data
        assert data["file_id"] == file_id
        assert "chunk_count" in data

    @pytest.mark.asyncio
    async def test_process_nonexistent_file(self, async_client: AsyncClient):
        """测试处理不存在的文件"""
        response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/{TestConfig.INVALID_FILE_ID}/process"
        )

        # 可能返回200（处理失败但没有异常）或500
        assert response.status_code in [200, 500]


# ==================== 文件列表与查询测试 ====================

class TestFileListAndQuery:
    """文件列表与查询API测试"""

    @pytest.mark.asyncio
    async def test_list_files(self, async_client: AsyncClient):
        """测试获取文件列表"""
        response = await async_client.get("/api/v1/files")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_list_files_in_knowledge_base(self, async_client: AsyncClient):
        """测试获取指定知识库的文件列表"""
        response = await async_client.get("/api/v1/knowledge-bases/default/files")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_get_file_info(self, async_client: AsyncClient, test_text_file: bytes):
        """测试获取单个文件信息"""
        # 先上传文件
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }
        upload_response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert upload_response.status_code == 200
        file_id = upload_response.json()["file_id"]

        # 获取文件信息
        response = await async_client.get(
            f"/api/v1/knowledge-bases/default/files/{file_id}"
        )

        # 可能返回200或404
        assert response.status_code in [200, 404]

        if response.status_code == 200:
            data = response.json()
            assert "id" in data
            assert "filename" in data
            assert "file_size" in data

    @pytest.mark.asyncio
    async def test_list_chunks(self, async_client: AsyncClient):
        """测试获取分块列表"""
        response = await async_client.get("/api/v1/chunks")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)


# ==================== 文件删除测试 ====================

class TestFileDeletion:
    """文件删除API测试"""

    @pytest.mark.asyncio
    async def test_delete_file(self, async_client: AsyncClient, test_text_file: bytes):
        """测试删除文件"""
        # 先上传文件
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }
        upload_response = await async_client.post(
            f"/api/v1/knowledge-bases/default/files/upload",
            files=files
        )

        assert upload_response.status_code == 200
        file_id = upload_response.json()["file_id"]

        # 删除文件
        delete_response = await async_client.delete(
            f"/api/v1/knowledge-bases/default/files/{file_id}"
        )

        assert delete_response.status_code == 200
        data = delete_response.json()
        assert "message" in data

    @pytest.mark.asyncio
    async def test_delete_nonexistent_file(self, async_client: AsyncClient):
        """测试删除不存在的文件"""
        response = await async_client.delete(
            f"/api/v1/knowledge-bases/default/files/{TestConfig.INVALID_FILE_ID}"
        )

        # 可能返回200（删除操作幂等）或500
        assert response.status_code in [200, 500]


# ==================== RAG查询测试 ====================

class TestRAGQuery:
    """RAG查询API测试"""

    @pytest.mark.asyncio
    async def test_query_empty_knowledge_base(self, async_client: AsyncClient):
        """测试查询空知识库"""
        payload = {
            "question": "What is this test about?",
            "knowledge_base": "empty_test_kb"
        }

        response = await async_client.post("/api/v1/query", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data
        assert "query" in data
        assert "knowledge_base" in data
        assert data["query"] == "What is this test about?"

    @pytest.mark.asyncio
    async def test_query_default_kb(self, async_client: AsyncClient):
        """测试查询默认知识库"""
        payload = {
            "question": "Test question",
            "knowledge_base": "default"
        }

        response = await async_client.post("/api/v1/query", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data
        assert "sources" in data
        assert "query" in data
        assert "processing_time" in data
        assert "knowledge_base" in data

    @pytest.mark.asyncio
    async def test_query_all_knowledge_bases(self, async_client: AsyncClient):
        """测试跨所有知识库查询"""
        payload = {
            "question": "Test question across all KBs",
            "knowledge_base": "all"
        }

        response = await async_client.post("/api/v1/query", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data
        assert "knowledge_base" in data
        assert data["knowledge_base"] == "all"

    @pytest.mark.asyncio
    async def test_query_with_top_k(self, async_client: AsyncClient):
        """测试使用top_k参数查询"""
        payload = {
            "question": "Test question with custom top_k",
            "knowledge_base": "default",
            "top_k": 3
        }

        response = await async_client.post("/api/v1/query", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data

    @pytest.mark.asyncio
    async def test_query_with_threshold(self, async_client: AsyncClient):
        """测试使用threshold参数查询"""
        payload = {
            "question": "Test question with threshold",
            "knowledge_base": "default",
            "threshold": 0.8
        }

        response = await async_client.post("/api/v1/query", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "answer" in data


# ==================== 分块搜索测试 ====================

class TestChunkSearch:
    """分块搜索API测试"""

    @pytest.mark.asyncio
    async def test_search_chunks(self, async_client: AsyncClient):
        """测试搜索文档分块"""
        payload = {
            "query": "test search",
            "knowledge_base": "default",
            "limit": 5
        }

        response = await async_client.post("/api/v1/chunks/search", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "chunks" in data
        assert "total" in data
        assert "query" in data
        assert "processing_time" in data

    @pytest.mark.asyncio
    async def test_get_chunk_details(self, async_client: AsyncClient):
        """测试获取分块详情"""
        # 注意：这需要一个有效的chunk_metadata_id
        response = await async_client.get(
            f"/api/v1/chunks/{TestConfig.INVALID_FILE_ID}/details"
        )

        # 可能返回200（空列表）或500
        assert response.status_code in [200, 500]

    @pytest.mark.asyncio
    async def test_get_file_chunks(self, async_client: AsyncClient):
        """测试获取文件的所有分块"""
        response = await async_client.get(
            f"/api/v1/files/{TestConfig.INVALID_FILE_ID}/chunks"
        )

        # 可能返回200（空列表）或500
        assert response.status_code in [200, 500]


# ==================== 任务管理测试 ====================

class TestTaskManagement:
    """任务管理API测试"""

    @pytest.mark.asyncio
    async def test_get_task_status_nonexistent(self, async_client: AsyncClient):
        """测试获取不存在的任务状态"""
        response = await async_client.get(f"/api/v1/tasks/{TestConfig.INVALID_TASK_ID}")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_get_task_progress_nonexistent(self, async_client: AsyncClient):
        """测试获取不存在的任务进度"""
        response = await async_client.get(
            f"/api/v1/progress/{TestConfig.INVALID_TASK_ID}"
        )

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_tasks(self, async_client: AsyncClient):
        """测试获取任务列表"""
        response = await async_client.get("/api/v1/tasks")

        assert response.status_code == 200
        data = response.json()

        assert isinstance(data, list)

    @pytest.mark.asyncio
    async def test_cleanup_old_tasks(self, async_client: AsyncClient):
        """测试清理旧任务"""
        response = await async_client.delete("/api/v1/tasks/cleanup?days_old=7")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "deleted_count" in data


# ==================== 配置管理测试 ====================

class TestConfigManagement:
    """配置管理API测试"""

    @pytest.mark.asyncio
    async def test_get_config(self, async_client: AsyncClient):
        """测试获取当前配置"""
        response = await async_client.get("/api/v1/config")

        assert response.status_code == 200
        data = response.json()

        assert "chat_model" in data
        assert "embedding_model" in data
        assert "base_url" in data
        assert "chunk_size" in data
        assert "chunk_overlap" in data
        assert "top_k" in data

    @pytest.mark.asyncio
    async def test_update_config(self, async_client: AsyncClient):
        """测试更新配置"""
        payload = {
            "chunk_size": 1500,
            "chunk_overlap": 300
        }

        response = await async_client.post("/api/v1/config", json=payload)

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "config" in data


# ==================== 统计信息测试 ====================

class TestSystemStats:
    """系统统计信息API测试"""

    @pytest.mark.asyncio
    async def test_get_system_stats(self, async_client: AsyncClient):
        """测试获取系统统计信息"""
        response = await async_client.get("/api/v1/stats")

        assert response.status_code == 200
        data = response.json()

        assert "knowledge_bases" in data
        assert "files" in data
        assert "chunks" in data
        assert "tasks" in data
        assert "timestamp" in data

    @pytest.mark.asyncio
    async def test_refresh_stats(self, async_client: AsyncClient):
        """测试刷新统计数据"""
        response = await async_client.post("/api/v1/admin/refresh-stats")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "updated_knowledge_bases" in data

    @pytest.mark.asyncio
    async def test_clear_cache(self, async_client: AsyncClient):
        """测试清理RAG实例缓存"""
        response = await async_client.post("/api/v1/admin/clear-cache")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data
        assert "cleared_instances" in data


# ==================== 清空知识库测试 ====================

class TestClearKnowledgeBase:
    """清空知识库API测试"""

    @pytest.mark.asyncio
    async def test_clear_knowledge_base(self, async_client: AsyncClient):
        """测试清空知识库内容"""
        response = await async_client.post("/api/v1/knowledge-bases/test_clear_kb/clear")

        assert response.status_code == 200
        data = response.json()

        assert "message" in data


# ==================== 综合工作流测试 ====================

class TestIntegrationWorkflow:
    """综合工作流测试"""

    @pytest.mark.asyncio
    async def test_complete_workflow(
        self,
        async_client: AsyncClient,
        test_text_file: bytes
    ):
        """测试完整的上传-处理-查询工作流"""

        # 1. 创建知识库
        kb_name = "test_workflow_kb"
        kb_payload = {"name": kb_name, "description": "Workflow test"}
        kb_response = await async_client.post("/api/v1/knowledge-bases", json=kb_payload)
        assert kb_response.status_code == 201

        # 2. 上传文件
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }
        upload_response = await async_client.post(
            f"/api/v1/knowledge-bases/{kb_name}/files/upload",
            files=files
        )
        assert upload_response.status_code == 200
        file_id = upload_response.json()["file_id"]

        # 3. 处理文件
        process_response = await async_client.post(
            f"/api/v1/knowledge-bases/{kb_name}/files/{file_id}/process"
        )
        assert process_response.status_code == 200

        # 4. 列出文件
        list_response = await async_client.get(
            f"/api/v1/knowledge-bases/{kb_name}/files"
        )
        assert list_response.status_code == 200
        files_list = list_response.json()
        assert len(files_list) >= 1

        # 5. 查询知识库
        query_payload = {
            "question": "What is the content about?",
            "knowledge_base": kb_name
        }
        query_response = await async_client.post("/api/v1/query", json=query_payload)
        assert query_response.status_code == 200
        query_data = query_response.json()
        assert "answer" in query_data

        # 6. 清理
        delete_response = await async_client.delete(
            f"/api/v1/knowledge-bases/{kb_name}/files/{file_id}"
        )
        assert delete_response.status_code == 200

    @pytest.mark.asyncio
    async def test_chunk_upload_workflow(
        self,
        async_client: AsyncClient,
        test_text_file: bytes
    ):
        """测试分块上传工作流（直接上传为分块）"""

        # 上传文件进行分块处理
        files = {
            "file": (TestConfig.TEST_FILE_NAME, test_text_file, "text/plain")
        }
        response = await async_client.post(
            "/api/v1/knowledge-bases/default/chunks/upload",
            files=files
        )

        assert response.status_code == 200
        data = response.json()

        assert "task_id" in data
        assert data["task_id"] is not None

        # 注意：这是后台任务，需要等待才能完成
        # 在实际测试中，可能需要轮询任务状态


# ==================== 测试运行器 ====================

if __name__ == "__main__":
    """直接运行测试"""
    pytest.main([
        __file__,
        "-v",
        "--tb=short",
        "--asyncio-mode=auto"
    ])
