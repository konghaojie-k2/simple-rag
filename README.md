#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RAG 知识管理系统

基于 SQLite + FastAPI + LangChain + Next.js 的RAG知识管理系统，支持多知识库隔离、文档处理、向量检索和智能问答。

## 项目结构

```
simple rag/
├── api_server/          # FastAPI 后端服务
├── rag_core/           # RAG 核心 SDK
├── frontend/           # Next.js 前端界面
├── data/               # 数据目录
│   ├── db/            # SQLite 数据库
│   └── sample_docs/   # 示例文档
├── notebooks/          # Jupyter 笔记本
├── examples/           # 代码示例
├── scripts/            # 工具脚本
├── docs/               # 项目文档
└── research/           # 研究报告
```

## 快速开始

### 1. 环境准备

确保已安装：
- Python 3.12+
- Node.js 18+
- uv (Python 包管理器)

### 2. 安装依赖

```bash
# 后端依赖（使用 uv）
uv sync

# 前端依赖
cd frontend
npm install
cd ..
```

### 3. 配置环境变量

```bash
# 复制环境变量模板
cp env.example .env
```

编辑 `.env` 文件：

#### 方式1: 使用本地 Ollama（推荐）

```bash
# 模型配置
DEFAULT_CHAT_MODEL=qwen2.5:7b
DEFAULT_EMBEDDING_MODEL=nomic-embed-text

# Ollama 配置
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_BASE=http://localhost:11434/v1
OPENAI_API_KEY=ollama
```

> 📖 详细配置请参考：[docs/OLLAMA_SETUP.md](docs/OLLAMA_SETUP.md)

#### 方式2: 使用阿里云 DashScope

```bash
# 模型配置
DEFAULT_CHAT_MODEL=qwen-max
DEFAULT_EMBEDDING_MODEL=text-embedding-v2

# API配置
OPENAI_API_BASE=https://dashscope.aliyuncs.com/compatible-mode/v1/
OPENAI_API_KEY=your-dashscope-api-key-here
```

### 4. 启动服务

#### 启动后端服务

```bash
# 方式1：使用 uv（推荐）
uv run api_server/main.py

# 方式2：使用 python
python -m api_server.main
```

后端服务将在 `http://localhost:8002` 启动

#### 启动前端服务

```bash
cd frontend

# 开发模式
npm run dev

# 生产构建
npm run build
npm start
```

前端服务将在 `http://localhost:3000` 启动

## 服务地址

| 服务 | 地址 | 说明 |
|------|------|------|
| 前端界面 | http://localhost:3000 | Next.js 前端 |
| API 服务 | http://localhost:8002 | FastAPI 后端 |
| API 文档 | http://localhost:8002/docs | Swagger 文档 |
| 健康检查 | http://localhost:8002/health | 系统状态 |

## 主要功能

### 后端功能

- **知识库管理**：创建、删除、列表知识库
- **文件上传**：支持 PDF、DOCX、TXT、MD 格式
- **文档处理**：智能分块、向量化存储
- **语义检索**：基于 SQLite-Vec 的向量搜索
- **智能问答**：结合 LLM 的 RAG 问答

### 前端功能

- **仪表盘**：知识库统计、卡片展示
- **文件上传**：拖拽上传、进度显示
- **智能查询**：对话式问答、来源引用
- **文档管理**：文档列表、状态监控

## 开发指南

### 后端开发

```bash
# 运行测试
uv run pytest

# 代码检查
uv run ruff check
```

### 前端开发

```bash
# 代码检查
npm run lint

# 类型检查
npm run build
```

## 部署

### 后端部署

```bash
# 构建生产版本
uv run build

# 启动服务
uv run api_server/main.py --prod
```

### 前端部署

```bash
# 构建静态文件
cd frontend
npm run build

# 使用 Next.js 启动
npm start
```

## 技术栈

### 后端
- **框架**：FastAPI
- **向量存储**：SQLite-Vec
- **LLM**：LangChain + 阿里云 DashScope
- **文件处理**：PyPDF2, python-docx

### 前端
- **框架**：Next.js 14
- **UI库**：Material-UI v5
- **状态**：React Hooks
- **HTTP**：Axios

## 常见问题

### 1. 数据库文件找不到

确保 `data/db/` 目录存在，系统会自动创建数据库文件。

### 2. LLM API 调用失败

检查 `.env` 文件中的 API 密钥是否正确配置。

### 3. 前端无法连接后端

确保后端服务已启动，并检查 `frontend/src/services/api.js` 中的 API 地址配置。

## 许可证

MIT License
