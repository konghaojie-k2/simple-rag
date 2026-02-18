#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
API Server Startup Script
Run this to start the Knowledge Management API with PageIndex integration
"""

import os
import sys
import subprocess
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))


def check_env_file():
    """Check if .env file exists"""
    env_file = PROJECT_ROOT / ".env"
    if not env_file.exists():
        print("=" * 60)
        print("WARNING: .env file not found!")
        print("=" * 60)
        print("\nPlease create .env file with the following configuration:")
        print("""
# LLM Configuration
OPENAI_API_BASE=https://api.moonshot.cn/v1
OPENAI_API_KEY=your-api-key
DEFAULT_CHAT_MODEL=kimi-k2.5

# Embedding (Ollama)
OLLAMA_BASE_URL=http://localhost:11434
EMBEDDING_BASE_URL=http://localhost:11434
DEFAULT_EMBEDDING_MODEL=qwen3-embedding:4b

# PageIndex
PAGEINDEX_ENABLED=true
PAGEINDEX_OPENAI_API_KEY=your-openai-key
PAGEINDEX_MODEL=gpt-4o

# Storage
SQLITE_DB_PATH=./data/rag.db
FILE_STORAGE_PATH=./data/files
        """)
        return False
    return True


def check_ollama():
    """Check if Ollama is accessible"""
    import requests
    try:
        response = requests.get("http://localhost:11434/api/tags", timeout=5)
        if response.status_code == 200:
            print("[OK] Ollama is running")
            return True
    except Exception:
        print("[WARNING] Ollama is not running at http://localhost:11434")
        print("  Please start Ollama: ollama serve")
        return False
    return False


def create_directories():
    """Create necessary directories"""
    dirs = [
        PROJECT_ROOT / "data",
        PROJECT_ROOT / "data" / "files",
        PROJECT_ROOT / "logs",
    ]
    for d in dirs:
        d.mkdir(parents=True, exist_ok=True)
    print("[OK] Directories created")


def main():
    print("=" * 60)
    print("Knowledge Management API - Startup")
    print("Version: 2.0.0 (with PageIndex integration)")
    print("=" * 60)
    print()

    # Check environment
    print("Checking environment...")
    
    if not check_env_file():
        print("\n[ERROR] Please create .env file first!")
        sys.exit(1)
    
    print("[OK] .env file found")
    
    check_ollama()
    
    create_directories()
    
    print()
    print("-" * 60)
    print("Starting API server...")
    print("API URL: http://127.0.0.1:8002")
    print("Docs: http://127.0.0.1:8002/docs")
    print("-" * 60)
    print()
    
    # Start the server
    os.chdir(PROJECT_ROOT)
    subprocess.run([sys.executable, "api_server/main.py"])


if __name__ == "__main__":
    main()
