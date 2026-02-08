# RAG API 测试套件

## 概述

这是 RAG 知识管理系统的综合 API 测试套件，覆盖所有主要 API 端点。

## 测试覆盖范围

### 1. 健康检查测试 (`TestHealthCheck`)
- ✓ 健康检查端点 (`GET /health`)
- ✓ 根路径 (`GET /`)

### 2. 知识库管理测试 (`TestKnowledgeBases`)
- ✓ 获取知识库列表 (`GET /api/v1/knowledge-bases`)
- ✓ 获取单个知识库信息 (`GET /api/v1/knowledge-bases/{kb_name}`)
- ✓ 创建新知识库 (`POST /api/v1/knowledge-bases`)
- ✓ 创建重复知识库（错误处理）
- ✓ 删除知识库 (`DELETE /api/v1/knowledge-bases/{kb_name}`)

### 3. 文件上传测试 (`TestFileUpload`)
- ✓ 上传文本文件 (`POST /api/v1/knowledge-bases/{kb}/files/upload`)
- ✓ 上传 PDF 文件
- ✓ 上传空文件（错误处理）
- ✓ 上传不支持的文件类型（错误处理）
- ✓ 上传到不存在的知识库

### 4. 文件处理测试 (`TestFileProcessing`)
- ✓ 处理已上传的文件 (`POST /api/v1/knowledge-bases/{kb}/files/{id}/process`)
- ✓ 处理不存在的文件（错误处理）

### 5. 文件列表与查询测试 (`TestFileListAndQuery`)
- ✓ 获取文件列表 (`GET /api/v1/files`)
- ✓ 获取指定知识库的文件列表 (`GET /api/v1/knowledge-bases/{kb}/files`)
- ✓ 获取单个文件信息 (`GET /api/v1/knowledge-bases/{kb}/files/{file_id}`)
- ✓ 获取分块列表 (`GET /api/v1/chunks`)

### 6. 文件删除测试 (`TestFileDeletion`)
- ✓ 删除文件 (`DELETE /api/v1/knowledge-bases/{kb}/files/{file_id}`)
- ✓ 删除不存在的文件（错误处理）

### 7. RAG 查询测试 (`TestRAGQuery`)
- ✓ 查询空知识库
- ✓ 查询默认知识库 (`POST /api/v1/query`)
- ✓ 跨所有知识库查询
- ✓ 使用 top_k 参数查询
- ✓ 使用 threshold 参数查询

### 8. 分块搜索测试 (`TestChunkSearch`)
- ✓ 搜索文档分块 (`POST /api/v1/chunks/search`)
- ✓ 获取分块详情
- ✓ 获取文件的所有分块

### 9. 任务管理测试 (`TestTaskManagement`)
- ✓ 获取任务状态 (`GET /api/v1/tasks/{task_id}`)
- ✓ 获取任务进度 (`GET /api/v1/progress/{task_id}`)
- ✓ 获取任务列表 (`GET /api/v1/tasks`)
- ✓ 清理旧任务 (`DELETE /api/v1/tasks/cleanup`)

### 10. 配置管理测试 (`TestConfigManagement`)
- ✓ 获取当前配置 (`GET /api/v1/config`)
- ✓ 更新配置 (`POST /api/v1/config`)

### 11. 系统统计测试 (`TestSystemStats`)
- ✓ 获取系统统计信息 (`GET /api/v1/stats`)
- ✓ 刷新统计数据 (`POST /api/v1/admin/refresh-stats`)
- ✓ 清理 RAG 实例缓存 (`POST /api/v1/admin/clear-cache`)

### 12. 综合工作流测试 (`TestIntegrationWorkflow`)
- ✓ 完整的上传-处理-查询工作流
- ✓ 分块上传工作流

## 环境要求

- Python >= 3.12
- pytest >= 7.4.0
- pytest-asyncio >= 0.21.0
- httpx >= 0.24.0

## 安装测试依赖

```bash
cd "C:\CODE\simple rag"
uv sync --extra test
```

或者使用 pip:

```bash
pip install pytest pytest-asyncio httpx
```

## 运行测试

### 运行所有测试

```bash
cd "C:\CODE\simple rag"
uv run pytest tests/api_test.py
```

### 运行特定测试类

```bash
uv run pytest tests/api_test.py::TestHealthCheck
```

### 运行特定测试方法

```bash
uv run pytest tests/api_test.py::TestHealthCheck::test_health_check_success
```

### 运行带详细输出的测试

```bash
uv run pytest tests/api_test.py -v -s
```

### 运行带覆盖率报告的测试

```bash
uv run pytest tests/api_test.py --cov=rag_core --cov=api_server --cov-report=html
```

### 只运行标记的测试

```bash
uv run pytest tests/api_test.py -m api
```

## 测试配置

测试配置位于 `pytest.ini` 文件中，包括：

- 测试发现模式
- 异步测试模式
- 输出选项
- 自定义标记

## Fixtures

测试使用以下 fixtures：

- `setup_test_env`: 自动设置测试环境变量（每个测试函数自动运行）
- `test_db_path`: 创建临时测试数据库
- `test_storage_path`: 创建临时文件存储目录
- `async_client`: 创建异步 HTTP 客户端
- `test_text_file`: 创建测试文本文件
- `test_pdf_file`: 创建测试 PDF 文件
- `empty_file`: 创建空文件（用于错误处理测试）
- `unsupported_file`: 创建不支持的文件类型（用于错误处理测试）

## 测试隔离

每个测试函数都是独立的：

1. 使用临时数据库和文件存储
2. 自动清理 RAG 实例缓存
3. 每个测试自动设置/清理环境变量

## 预期结果

- 所有健康检查测试应该通过
- 知识库管理测试应该通过
- 文件上传测试应该通过（对于支持的文件类型）
- 查询测试应该返回有效的响应（即使知识库为空）
- 错误处理测试应该正确返回错误状态码

## 故障排除

### 测试失败：端口已被使用

如果测试失败并显示端口已被使用，请检查 API 服务器是否正在运行：

```bash
# 如果需要，停止现有的 API 服务器
# 然后重新运行测试
```

### 测试失败：数据库锁定

测试使用临时数据库，但如果有其他进程持有数据库锁，测试可能会失败。确保：

1. 关闭所有数据库连接
2. 停止其他使用数据库的进程

### 异步测试问题

如果遇到异步测试问题，确保安装了 `pytest-asyncio` 并且配置正确。

## 扩展测试

要添加新的测试：

1. 在 `tests/api_test.py` 中创建新的测试类或方法
2. 使用适当的 fixtures
3. 遵循命名约定：`test_*`
4. 添加适当的标记（如 `@pytest.mark.asyncio`）

示例：

```python
class TestNewFeature:
    """新功能测试"""

    @pytest.mark.asyncio
    async def test_new_endpoint(self, async_client: AsyncClient):
        """测试新的 API 端点"""
        response = await async_client.get("/api/v1/new-endpoint")
        assert response.status_code == 200
```

## 持续集成

这些测试可以集成到 CI/CD 流程中：

```yaml
# .github/workflows/test.yml 示例
name: Tests
on: [push, pull_request]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - uses: actions/setup-python@v2
        with:
          python-version: '3.12'
      - run: pip install -r requirements.txt
      - run: pytest tests/api_test.py
```

## 相关文件

- `api_server/main.py` - API 服务器实现
- `rag_core/pipeline/sqlite_rag.py` - RAG 管道实现
- `rag_core/config/models.py` - 数据模型
- `rag_core/config/sqlite_config.py` - SQLite 配置
- `pytest.ini` - Pytest 配置
- `pyproject.toml` - 项目依赖
