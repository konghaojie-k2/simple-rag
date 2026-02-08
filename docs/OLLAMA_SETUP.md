#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# Ollama 本地模型配置指南

## Ollama 简介

Ollama 是一个本地运行大语言模型的工具，支持多种开源模型，包括 Llama、Qwen、Mistral 等。使用 Ollama 可以：

- **完全本地运行** - 数据不需要发送到外部服务器
- **免费使用** - 无需 API 费用
- **隐私保护** - 敏感数据保留在本地
- **多种模型** - 支持聊天、Embedding 等多种模型

---

## 1. 安装 Ollama

### Windows
1. 访问 [ollama.com](https://ollama.com) 下载 Windows 版本
2. 安装后运行 `ollama --version` 验证安装

### macOS
```bash
brew install ollama
```

### Linux
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

---

## 2. 拉取模型

### 拉取聊天模型
```bash
# Qwen2.5 7B (推荐，中文支持好)
ollama pull qwen2.5:7b

# 其他选择
ollama pull llama3.2
ollama pull mistral
ollama pull phi3
```

### 拉取 Embedding 模型
```bash
# Qwen3 Embedding (推荐，中文)
ollama pull qwen3-embedding:4b

# Nomic Embed Text (英文)
ollama pull nomic-embed-text

# Mxbai Embed Large (多语言)
ollama pull mxbai-embed-large

# All-MiniLM (轻量级)
ollama pull all-minilm
```

### 查看已安装模型
```bash
ollama list
```

---

## 3. 启动 Ollama 服务

```bash
# 启动服务
ollama serve

# 或在后台运行 (Linux/Mac)
nohup ollama serve &
```

服务默认运行在 `http://localhost:11434`

---

## 4. 配置 RAG 系统

### 方式1: 修改 `.env` 文件

```bash
# 模型配置
DEFAULT_CHAT_MODEL=qwen2.5:7b
DEFAULT_EMBEDDING_MODEL=nomic-embed-text

# Ollama 配置
OLLAMA_BASE_URL=http://localhost:11434
OPENAI_API_BASE=http://localhost:11434/v1
OPENAI_API_KEY=ollama
```

### 方式2: 环境变量设置

```bash
export OLLAMA_BASE_URL=http://localhost:11434
export DEFAULT_CHAT_MODEL=qwen2.5:7b
export DEFAULT_EMBEDDING_MODEL=nomic-embed-text
```

---

## 5. 混合模式配置（可选）

混合模式允许使用不同的服务提供商：
- Chat 模型使用云服务（如 Moonshot AI）
- Embedding 模型使用本地 Ollama

### 混合模式 `.env` 配置

```bash
# Chat 模型（Moonshot AI）
DEFAULT_CHAT_MODEL=kimi-k2.5
OPENAI_API_BASE=https://api.moonshot.cn/v1
OPENAI_API_KEY=your-moonshot-api-key-here

# Embedding 模型（Ollama 本地）
DEFAULT_EMBEDDING_MODEL=qwen3-embedding:4b
EMBEDDING_BASE_URL=http://localhost:11434
EMBEDDING_API_KEY=ollama

# Ollama 配置
OLLAMA_BASE_URL=http://localhost:11434
```

---

## 6. 启动服务

```bash
# 同步依赖
uv sync

# 启动后端
uv run api_server/main.py
```

---

## 7. 常用模型列表

| 模型 | 类型 | 大小 | 特点 |
|------|------|------|------|
| `qwen2.5:7b` | 聊天 | ~4.5GB | 中文支持好 |
| `llama3.2` | 聊天 | ~2GB | 综合能力强 |
| `mistral` | 聊天 | ~4GB | 法语支持好 |
| `phi3` | 聊天 | ~2GB | 轻量级 |
| `qwen3-embedding:4b` | Embedding | ~2GB | 中文支持好 |
| `nomic-embed-text` | Embedding | ~274MB | 英文 |
| `mxbai-embed-large` | Embedding | ~668MB | 多语言 |
| `all-minilm` | Embedding | ~120MB | 轻量级 |

---

## 8. 测试连接

### 测试 Ollama 服务
```bash
curl http://localhost:11434/api/tags
```

### 测试 Embedding
```bash
curl http://localhost:11434/api/embed -d '{
  "model": "qwen3-embedding:4b",
  "input": "Hello, world!"
}'
```

---

## 9. 故障排查

### 问题1: 连接被拒绝
```bash
# 确认 Ollama 服务正在运行
curl http://localhost:11434/api/tags
```

### 问题2: 模型未找到
```bash
# 列出已安装模型
ollama list

# 拉取模型
ollama pull nomic-embed-text
```

### 问题3: CUDA/GPU 错误
```bash
# CPU 模式运行（默认）
set OLLAMA_NUM_THREADS=4

# 指定 GPU
set CUDA_VISIBLE_DEVICES=0
```

---

## 10. 性能优化

### 调整线程数
```bash
set OLLAMA_NUM_THREADS=8
```

### 调整内存限制
```bash
set OLLAMA_MAX_VRAM=2048
```

### 使用 GPU (NVIDIA)
```bash
# 确保 CUDA 已安装
nvidia-smi

# Ollama 会自动使用 GPU
```

---

## 11. 相关资源

- Ollama 官网: https://ollama.com
- 模型库: https://ollama.com/library
- GitHub: https://github.com/ollama/ollama
