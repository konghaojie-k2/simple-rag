# PageIndex Integration - Startup Guide

## Quick Start

### 1. Environment Setup

Create `.env` file in project root with the following configuration:

```env
# ============ LLM Configuration ============
# Chat model (Moonshot / OpenAI compatible)
OPENAI_API_BASE=https://api.moonshot.cn/v1
OPENAI_API_KEY=your-moonshot-api-key
DEFAULT_CHAT_MODEL=kimi-k2.5

# ============ Embedding Configuration ============
# Ollama local embedding
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_BASE_URL=http://localhost:11434
EMBEDDING_API_KEY=ollama
DEFAULT_EMBEDDING_MODEL=qwen3-embedding:4b

# ============ PageIndex Configuration ============
PAGEINDEX_ENABLED=true
PAGEINDEX_OPENAI_API_KEY=your-openai-api-key
PAGEINDEX_OPENAI_BASE_URL=https://api.openai.com/v1
PAGEINDEX_MODEL=gpt-4o

# ============ SQLite Configuration ============
SQLITE_DB_PATH=./data/rag.db
FILE_STORAGE_PATH=./data/files

# ============ API Server Configuration ============
API_HOST=127.0.0.1
API_PORT=8002
LOG_LEVEL=INFO
```

### 2. Start Required Services

#### Start Ollama (for Embeddings)
```bash
# Make sure Ollama is running
ollama serve

# Pull the embedding model if not exists
ollama pull qwen3-embedding:4b
```

#### Start the API Server
```bash
cd "C:\CODE\simple rag"
uv run python api_server/main.py
```

Server will start at: http://127.0.0.1:8002

### 3. Verify Installation

#### Check API Health
```bash
curl http://127.0.0.1:8002/health
```

Expected response includes:
```json
{
  "status": "healthy",
  "mode": "SQLite + PageIndex",
  "version": "2.0.0",
  "engines": {
    "vector": { "status": "enabled", "chunk_count": 0 },
    "pageindex": { "status": "enabled", "doc_count": 0 }
  }
}
```

#### Access API Documentation
- Swagger UI: http://127.0.0.1:8002/docs
- ReDoc: http://127.0.0.1:8002/redoc

---

## API Usage Examples

### 1. Create Knowledge Base
```bash
curl -X POST http://127.0.0.1:8002/api/v1/knowledge-bases \
  -H "Content-Type: application/json" \
  -d '{"name": "my-docs", "description": "My document collection"}'
```

### 2. Upload Document (Auto-routed)
```bash
# The system automatically chooses: vector or pageindex
curl -X POST http://127.0.0.1:8002/api/v1/knowledge-bases/my-docs/chunks/upload \
  -F "file=@./your-document.pdf"
```

Response includes routing decision:
```json
{
  "task_id": "xxx-xxx-xxx",
  "message": "Document upload task created",
  "filename": "your-document.pdf"
}
```

### 3. Check Upload Progress
```bash
curl http://127.0.0.1:8002/api/v1/tasks/{task_id}
```

Response shows which index was used:
```json
{
  "status": "completed",
  "result": {
    "index_type": "pageindex",  // or "vector"
    "analysis": {
      "page_count": 50,
      "has_toc": true,
      "pageindex_score": 0.85
    }
  }
}
```

### 4. Query (Auto-routed)
```bash
curl -X POST http://127.0.0.1:8002/api/v1/query \
  -H "Content-Type: application/json" \
  -d '{
    "question": "Compare the differences between vector search and PageIndex",
    "knowledge_base": "my-docs"
  }'
```

---

## Smart Routing Logic

### Upload Routing Decision

| Condition | Index Type | Reason |
|-----------|------------|--------|
| Non-PDF file | `vector` | PageIndex only supports PDF |
| PDF < 10 pages | `vector` | Short documents don't need tree structure |
| PDF 10-20 pages, no structure | `vector` | No hierarchy advantage |
| PDF 20-50 pages + TOC | `pageindex` | Structured long document benefits |
| PDF > 50 pages | `pageindex` | Complex documents benefit from reasoning |

### Query Routing Decision

| Query Pattern | Engine | Reason |
|--------------|--------|--------|
| "What is X?" | `vector` | Simple semantic match |
| "Compare X and Y" | `pageindex` | Requires cross-section reasoning |
| "What's the trend of X?" | `pageindex` | Requires temporal understanding |
| "What does Chapter 3 say?" | `pageindex` | Uses tree structure navigation |
| Keyword search | `vector` | Fast matching |
| General query | `hybrid` | Parallel execution + merge |

---

## Troubleshooting

### Issue: Ollama Connection Failed
```
Error: Failed to connect to Ollama
```
**Solution:**
1. Ensure Ollama is running: `ollama serve`
2. Check the model exists: `ollama list`
3. Pull if missing: `ollama pull qwen3-embedding:4b`

### Issue: PageIndex Initialization Failed
```
Error: PageIndex initialization failed
```
**Solution:**
1. Check `PAGEINDEX_OPENAI_API_KEY` is set correctly
2. Verify OpenAI API has credits
3. Set `PAGEINDEX_ENABLED=false` to disable if not needed

### Issue: SQLite Database Locked
```
Error: database is locked
```
**Solution:**
1. Close other connections to the database
2. Call `/api/v1/admin/clear-cache` to reset connections

---

## Configuration Reference

### PageIndexConfig Options

| Option | Default | Description |
|--------|---------|-------------|
| `PAGEINDEX_ENABLED` | `true` | Enable/disable PageIndex |
| `PAGEINDEX_OPENAI_API_KEY` | - | OpenAI API key for tree generation |
| `PAGEINDEX_OPENAI_BASE_URL` | `https://api.openai.com/v1` | OpenAI API base URL |
| `PAGEINDEX_MODEL` | `gpt-4o` | Model for tree generation |
| `PAGEINDEX_MAX_PAGES_PER_NODE` | `10` | Max pages per tree node |
| `PAGEINDEX_MAX_TOKENS_PER_NODE` | `20000` | Max tokens per node |

---

## File Structure

```
simple-rag/
├── rag_core/
│   ├── pipeline/
│   │   ├── sqlite_rag.py      # Vector retrieval engine
│   │   └── pageindex_rag.py   # PageIndex reasoning engine (NEW)
│   ├── router/
│   │   ├── __init__.py
│   │   ├── upload_router.py   # Smart upload routing (NEW)
│   │   └── query_router.py    # Smart query routing (NEW)
│   └── config/
│       └── models.py          # Updated with PageIndexConfig
├── api_server/
│   └── main.py                # Updated with smart routing
└── tests/
    └── test_pageindex.py      # Integration tests (NEW)
```

---

## Support

- API Docs: http://127.0.0.1:8002/docs
- Health Check: http://127.0.0.1:8002/health
- PageIndex Official: https://pageindex.ai
- PageIndex GitHub: https://github.com/vectifyai/pageindex
