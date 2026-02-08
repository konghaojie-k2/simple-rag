# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A RAG (Retrieval-Augmented Generation) knowledge management system built with SQLite, FastAPI, and LangChain. The system supports multi-knowledge base isolation, document processing, chunk management, and semantic querying.

**Project Management**: Uses `uv` for package management (configured for Chinese mirror at https://pypi.tuna.tsinghua.edu.cn/simple)

**Development Environment**: Windows - avoid using `&&` in commands, use sequential commands or proper Windows syntax.

**Frontend Stack**: Next.js 14.0.0, React 18.2.0, Material-UI v5, Axios for API calls

## Project File Structure

```
simple-rag/
├── frontend/              # Next.js frontend application
│   ├── src/              # Frontend source files
│   │   ├── app/         # Next.js App Router pages
│   │   ├── components/  # React components
│   │   ├── services/    # API service layer
│   │   └── utils/       # Frontend utilities
│   ├── public/          # Static assets
│   └── package.json     # Frontend dependencies
├── api_server/          # FastAPI REST API backend
├── rag_core/            # RAG SDK library (Python)
├── data/                # Local file storage
├── tests/               # Test files
└── pyproject.toml       # Python project configuration
```

## Architecture

### Three-Tier Knowledge Management

The system follows a hierarchical structure:

1. **Knowledge Base Layer**
   - Top-level isolation boundary
   - Each knowledge base maps to a separate SQLite collection/table

2. **File Layer**
   - Original files stored in local file system (via `LocalFileStorage`)
   - Metadata includes file_hash for deduplication
   - Files belong to specific knowledge bases via `collection_name`

3. **Chunk/Metadata Layer**
   - Processed document chunks with vector embeddings
   - Links to original files via `file_id`
   - Vector isolation by collection_name in SQLite-vec

### Core Components

**rag_core/** - RAG SDK library
- `config/models.py` - Data models (RAGConfig, Document, RAGResponse)
- `config/sqlite_config.py` - SQLite connection configuration
- `pipeline/sqlite_rag.py` - Main RAG implementation with vector operations
- `utils/file_processor.py` - File parsing (PDF, DOCX, TXT, MD)
- `utils/text_splitter.py` - Intelligent chunk splitting (paragraph → sentence → character)
- `utils/local_file_storage.py` - File storage (local file system)

**api_server/** - FastAPI REST API
- Multi-knowledge base support via `rag_instances_cache`
- Background task processing for file uploads
- Three-tier API endpoints reflecting the hierarchy

### Multi-Knowledge Base Isolation

Critical: Each knowledge base uses a separate `collection_name` in SQLite for true data isolation:

```
knowledge_base_name  ->  SQLite collection_name
"default"            ->  "default"
"tech_docs"          ->  "tech_docs"
```

RAG instances are cached per knowledge base in `api_server/main.py`:
```python
rag_instances_cache: Dict[str, SQLiteVecRAG] = {}
```

## Common Commands

### Running the API Server
```bash
uv run api_server/main.py
```

### Running Python Files (Windows)
```bash
cd "C:\CODE\simple rag"
uv run test_framework.py
```

### Environment Setup
Copy `env.example` to `.env` and configure:
- SQLite database path
- LLM configuration (base_url, api_key, model names)
- API server settings (host, port)

## Key Implementation Details

### File Upload Flow (Two-Stage)

1. **Upload Original File Only** (`POST /api/v1/knowledge-bases/{kb}/files/upload`)
   - Stores file in local file system
   - Creates file record
   - No vector processing

2. **Process to Chunks** (`POST /api/v1/knowledge-bases/{kb}/chunks/upload`)
   - Parses file content
   - Splits into chunks using `SmartTextSplitter`
   - Creates vector embeddings
   - Stores in SQLite-vec with collection isolation
   - Creates metadata record linking chunks to file

### Vector Store Configuration

Uses `sqlite-vec` for vector storage with connection pooling:
```python
_db_engine = create_engine(
    connection_string,
    pool_pre_ping=True,
    pool_recycle=3600,
    pool_size=15,
    max_overflow=10
)
```

Batch processing to avoid prepared statement conflicts (batch_size=5).

### Text Splitting Strategy

1. Split by paragraphs (double newlines)
2. Split large paragraphs by sentences (`.!?。！？；;`)
3. Split large sentences by character count
4. Add overlap between chunks for context continuity

### Critical Gotchas

- **Windows Path Handling**: Always use double quotes for paths with spaces
- **Database Connection Cleanup**: RAG instances have `__del__` to dispose connections
- **Collection Name Mismatch**: `collection_name` in SQLiteConfig MUST match SQLite collection name for queries to work
- **Batch Processing**: Small batch sizes (5) avoid SQLite prepared statement limits
- **Cache Invalidation**: Use `POST /api/v1/admin/clear-cache` to clear RAG instance cache after database changes

## File Encoding Standards

**Python Files (.py)**:
Must include at the top of every Python file:
```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
```

**JavaScript/TypeScript Files (.js, .ts, .tsx)**:
- Do NOT add Python shebang comments
- Use ES6+ import statements
- Add file descriptions using JSDoc comments if needed:
```javascript
/**
 * Component description
 * @author Your Name
 */
```

**CSS/SCSS Files (.css, .scss)**:
- Use CSS block comments `/* */` for descriptions
- Do NOT use Python-style `#` comments
- Keep comments concise and relevant

**JSON Files (.json)**:
- Do NOT add any comments
- Maintain pure JSON format for compatibility
- Use descriptive key names instead of comments

**All Files**:
- Use UTF-8 encoding
- Ensure consistent line endings (LF preferred)
- Trim trailing whitespace

## Frontend Development

### Technology Stack
- **Next.js 14.0.0** - React framework with App Router
- **React 18.2.0** - UI library
- **Material-UI v5** - Component library and styling
- **Axios** - HTTP client for API communication
- **TypeScript** - Type-safe JavaScript (for .ts/.tsx files)

### Frontend Development Commands

Navigate to frontend directory first:
```bash
cd "C:\CODE\simple rag\frontend"
```

Install dependencies:
```bash
npm install
```

Run development server:
```bash
npm run dev
```

Build for production:
```bash
npm run build
```

Start production server:
```bash
npm start
```

### Frontend API Integration

The frontend communicates with the FastAPI backend using:
- Base URL: Configured in frontend environment variables
- Axios interceptors for request/response handling
- TypeScript interfaces for type safety with API responses

Example API service structure:
```typescript
// services/api.ts
import axios from 'axios';

const api = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000',
  headers: {
    'Content-Type': 'application/json',
  },
});

export default api;
```

### Component Development Guidelines

- Use Material-UI components as building blocks
- Implement responsive design using MUI's breakpoints
- Keep components small and focused (Single Responsibility Principle)
- Use TypeScript interfaces for props
- Follow React best practices (hooks, functional components)

## Testing

Test notebooks should be placed in project root. Clean up temporary test files after use.
