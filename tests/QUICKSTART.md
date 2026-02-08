# API 测试快速指南

## 快速开始

### 1. 安装测试依赖

```bash
cd "C:\CODE\simple rag"
uv sync --extra test
```

### 2. 运行所有测试

```bash
uv run pytest tests/api_test.py -v
```

### 3. 使用测试运行器（推荐）

```bash
# 运行所有测试
python run_tests.py

# 运行特定测试类
python run_tests.py --class TestHealthCheck

# 运行特定测试函数
python run_tests.py --function TestHealthCheck::test_health_check_success

# 生成覆盖率报告
python run_tests.py --coverage
```

## 常用测试命令

### 基本测试

```bash
# 运行所有测试
uv run pytest tests/api_test.py

# 详细输出
uv run pytest tests/api_test.py -v

# 显示打印输出
uv run pytest tests/api_test.py -v -s
```

### 运行特定测试

```bash
# 运行特定测试类
uv run pytest tests/api_test.py::TestHealthCheck

# 运行特定测试方法
uv run pytest tests/api_test.py::TestHealthCheck::test_health_check_success

# 运行多个测试类
uv run pytest tests/api_test.py::TestHealthCheck tests/api_test.py::TestKnowledgeBases
```

### 使用标记

```bash
# 只运行 API 测试
uv run pytest tests/api_test.py -m api

# 只运行知识库测试
uv run pytest tests/api_test.py -m knowledge_base

# 只运行快速测试（排除慢速测试）
uv run pytest tests/api_test.py -m "not slow"
```

### 覆盖率报告

```bash
# 终端覆盖率报告
uv run pytest tests/api_test.py --cov=rag_core --cov=api_server --cov-report=term

# HTML 覆盖率报告
uv run pytest tests/api_test.py --cov=rag_core --cov=api_server --cov-report=html

# 组合报告
uv run pytest tests/api_test.py --cov=rag_core --cov=api_server --cov-report=term-missing --cov-report=html
```

### 并行运行（需要 pytest-xdist）

```bash
# 使用所有 CPU 核心
uv run pytest tests/api_test.py -n auto

# 使用特定数量的进程
uv run pytest tests/api_test.py -n 4
```

## 测试类别

### 按功能分类

1. **健康检查测试** (`TestHealthCheck`)
   - 测试系统健康状态
   - 验证基本端点可访问性

2. **知识库管理** (`TestKnowledgeBases`)
   - 创建、列出、删除知识库
   - 验证知识库隔离

3. **文件上传** (`TestFileUpload`)
   - 测试各种文件类型上传
   - 验证文件大小和类型限制

4. **文件处理** (`TestFileProcessing`)
   - 测试文件分块处理
   - 验证处理流程

5. **RAG 查询** (`TestRAGQuery`)
   - 测试知识库查询
   - 验证跨知识库查询

6. **任务管理** (`TestTaskManagement`)
   - 测试任务状态查询
   - 验证任务清理功能

## 预期测试结果

### 第一次运行

大多数测试应该通过，但某些查询测试可能返回：
- 空知识库响应（正常）
- 模拟的 LLM 响应（如果没有配置真实的 API）

### 常见问题

**问题 1：测试数据库锁定**
```bash
# 解决方案：确保没有其他进程在使用数据库
# 或者在每次测试后自动清理
```

**问题 2：异步测试失败**
```bash
# 确保 pytest-asyncio 已安装
uv sync --extra test
```

**问题 3：导入错误**
```bash
# 确保从项目根目录运行
cd "C:\CODE\simple rag"
```

## 调试测试

### 使用 pdb 调试

```bash
# 在测试中设置断点
uv run pytest tests/api_test.py::TestHealthCheck::test_health_check_success --pdb
```

### 只运行失败的测试

```bash
# 第一次运行
uv run pytest tests/api_test.py

# 只重新运行失败的测试
uv run pytest tests/api_test.py --lf
```

### 先运行失败的测试，然后运行其他测试

```bash
uv run pytest tests/api_test.py --ff
```

## CI/CD 集成

### GitHub Actions 示例

```yaml
name: API Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.12'

      - name: Install uv
        run: pip install uv

      - name: Install dependencies
        run: |
          uv sync --extra test

      - name: Run tests
        run: |
          uv run pytest tests/api_test.py -v --tb=short

      - name: Upload coverage
        if: success()
        run: |
          uv run pytest tests/api_test.py --cov=rag_core --cov=api_server --cov-report=xml
```

## 性能测试

### 测量测试执行时间

```bash
uv run pytest tests/api_test.py --durations=10
```

### 最慢的 10 个测试

```bash
uv run pytest tests/api_test.py --durations=10 -v
```

## 扩展测试

### 添加新测试

1. 在 `tests/api_test.py` 中添加测试类或方法
2. 使用适当的 fixtures
3. 运行测试验证

示例：

```python
class TestNewFeature:
    """新功能测试"""

    @pytest.mark.asyncio
    async def test_new_api_endpoint(self, async_client: AsyncClient):
        """测试新的 API 端点"""
        response = await async_client.get("/api/v1/new-feature")
        assert response.status_code == 200
        assert "data" in response.json()
```

### 添加新的 Fixtures

```python
@pytest.fixture(scope="function")
async def authenticated_client(async_client: AsyncClient) -> AsyncClient:
    """创建已认证的客户端"""
    # 执行登录
    # 设置认证令牌
    return async_client
```

## 最佳实践

1. **保持测试独立**：每个测试应该独立运行，不依赖其他测试
2. **使用适当的 fixtures**：利用 fixtures 进行设置和清理
3. **清晰的测试名称**：使用描述性的测试名称
4. **测试正常和异常情况**：既测试成功路径，也测试错误处理
5. **使用标记**：为测试添加标记以便于组织和运行
6. **保持测试快速**：避免不必要的延迟和等待
7. **模拟外部依赖**：对于外部服务，使用模拟对象

## 参考资源

- [Pytest 文档](https://docs.pytest.org/)
- [HTTPX 文档](https://www.python-httpx.org/)
- [FastAPI 测试指南](https://fastapi.tiangolo.com/tutorial/testing/)
