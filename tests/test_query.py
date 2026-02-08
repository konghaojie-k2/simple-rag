#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询功能测试脚本
"""

import os
import sys
import time
import json
import sqlite3
from pathlib import Path

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


def check_database():
    """检查数据库状态"""
    db_path = PROJECT_ROOT / "data" / "db" / "vector_store.db"

    if not db_path.exists():
        print("Database file not found")
        return {"file_count": 0, "chunk_count": 0}

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM files_default")
        file_count = cursor.fetchone()[0]

        chunk_count = 0
        try:
            cursor.execute("SELECT COUNT(*) FROM vec_default")
            chunk_count = cursor.fetchone()[0]
        except:
            pass

        conn.close()

        return {"file_count": file_count, "chunk_count": chunk_count}

    except Exception as e:
        print(f"Error checking database: {e}")
        return {"file_count": 0, "chunk_count": 0}


def test_query_api():
    """测试查询API"""
    import requests

    base_url = "http://127.0.0.1:8002"
    results = []

    print("="*60)
    print("Query Functionality Test")
    print("="*60)
    print(f"Test time: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # Check database first
    print("\nDatabase Status:")
    print("-"*40)
    db_status = check_database()
    print(f"Files: {db_status['file_count']}")
    print(f"Chunks: {db_status['chunk_count']}")

    # 1. Health check
    print("\n1. Health Check")
    print("-"*40)
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"PASS: Server is running")
            print(f"  Status: {data.get('status', 'unknown')}")
            print(f"  Mode: {data.get('mode', 'unknown')}")

            stats = data.get('system_stats', {})
            kb_count = stats.get('knowledge_bases', {}).get('total', 0)
            file_count = stats.get('files', {}).get('total', 0)
            chunk_count = stats.get('chunks', {}).get('total', 0)

            print(f"  Knowledge bases: {kb_count}")
            print(f"  Files: {file_count}")
            print(f"  Chunks: {chunk_count}")

            results.append({
                "test": "Health Check",
                "status": "PASS",
                "details": f"Files:{file_count}, Chunks:{chunk_count}"
            })
        else:
            print(f"FAIL: Health check failed - HTTP {response.status_code}")
            results.append({
                "test": "Health Check",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"FAIL: Health check failed - {str(e)}")
        results.append({
            "test": "Health Check",
            "status": "FAIL",
            "details": str(e)
        })

    # 2. Get knowledge bases
    print("\n2. Get Knowledge Bases")
    print("-"*40)
    try:
        response = requests.get(f"{base_url}/api/v1/knowledge-bases", timeout=5)
        if response.status_code == 200:
            kbs = response.json()
            print(f"PASS: Found {len(kbs)} knowledge base(s)")
            for kb in kbs:
                print(f"  - {kb.get('name')}: {kb.get('file_count')} files, {kb.get('chunk_count')} chunks")
            results.append({
                "test": "Get Knowledge Bases",
                "status": "PASS",
                "details": f"{len(kbs)} KB(s)"
            })
        else:
            print(f"FAIL: HTTP {response.status_code}")
            results.append({
                "test": "Get Knowledge Bases",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"FAIL: {str(e)}")
        results.append({
            "test": "Get Knowledge Bases",
            "status": "FAIL",
            "details": str(e)
        })

    # 3. Get files list
    print("\n3. Get Files List")
    print("-"*40)
    try:
        response = requests.get(
            f"{base_url}/api/v1/files",
            params={"knowledge_base": "default"},
            timeout=5
        )
        if response.status_code == 200:
            files = response.json()
            print(f"PASS: Found {len(files)} file(s)")
            for file in files[:3]:
                print(f"  - {file.get('filename')}: {file.get('file_size')} bytes")
            results.append({
                "test": "Get Files List",
                "status": "PASS",
                "details": f"{len(files)} file(s)"
            })
        else:
            print(f"FAIL: HTTP {response.status_code}")
            results.append({
                "test": "Get Files List",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"FAIL: {str(e)}")
        results.append({
            "test": "Get Files List",
            "status": "FAIL",
            "details": str(e)
        })

    # 4. Test query functionality
    print("\n4. Test Query Functionality")
    print("-"*40)

    if db_status["chunk_count"] == 0:
        print("SKIP: No chunks in database")
        print("  Note: Documents need to be processed into chunks first")
        results.append({
            "test": "Query Functionality",
            "status": "SKIP",
            "details": "No chunks available"
        })
    else:
        test_queries = [
            "What is prompt engineering?",
            "Explain the temperature parameter in LLM configuration"
        ]

        for query in test_queries:
            try:
                start_time = time.time()
                payload = {
                    "question": query,
                    "knowledge_base": "default",
                    "top_k": 5
                }
                response = requests.post(
                    f"{base_url}/api/v1/query",
                    json=payload,
                    timeout=30
                )
                response_time = time.time() - start_time

                if response.status_code == 200:
                    data = response.json()
                    answer = data.get("answer", "")
                    sources = data.get("sources", [])
                    print(f"PASS: Query '{query[:30]}...'")
                    print(f"  Response time: {response_time:.2f}s")
                    print(f"  Answer length: {len(answer)} chars")
                    print(f"  Sources: {len(sources)}")
                    results.append({
                        "test": f"Query: {query[:30]}",
                        "status": "PASS",
                        "details": f"{response_time:.2f}s, {len(sources)} sources"
                    })
                else:
                    print(f"FAIL: Query '{query[:30]}...'")
                    print(f"  HTTP {response.status_code}")
                    results.append({
                        "test": f"Query: {query[:30]}",
                        "status": "FAIL",
                        "details": f"HTTP {response.status_code}"
                    })
            except Exception as e:
                print(f"FAIL: Query '{query[:30]}...'")
                print(f"  Error: {str(e)}")
                results.append({
                    "test": f"Query: {query[:30]}",
                    "status": "FAIL",
                    "details": str(e)
                })

    # 5. Test invalid knowledge base
    print("\n5. Test Invalid Knowledge Base")
    print("-"*40)
    try:
        payload = {
            "question": "Test question",
            "knowledge_base": "nonexistent_kb",
            "top_k": 5
        }
        response = requests.post(
            f"{base_url}/api/v1/query",
            json=payload,
            timeout=10
        )

        if response.status_code == 200:
            data = response.json()
            answer = data.get("answer", "")
            if "empty" in answer.lower() or "not exist" in answer.lower():
                print(f"PASS: Correctly handled invalid knowledge base")
                print(f"  Response: {answer[:100]}")
                results.append({
                    "test": "Invalid Knowledge Base",
                    "status": "PASS",
                    "details": "Correctly handled"
                })
            else:
                print(f"WARN: Unexpected response for invalid KB")
                results.append({
                    "test": "Invalid Knowledge Base",
                    "status": "WARN",
                    "details": "Unexpected response"
                })
        else:
            print(f"FAIL: HTTP {response.status_code}")
            results.append({
                "test": "Invalid Knowledge Base",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"FAIL: {str(e)}")
        results.append({
            "test": "Invalid Knowledge Base",
            "status": "FAIL",
            "details": str(e)
        })

    # Generate report
    print("\n" + "="*60)
    print("Test Results Summary")
    print("="*60)

    pass_count = sum(1 for r in results if r["status"] == "PASS")
    fail_count = sum(1 for r in results if r["status"] == "FAIL")
    skip_count = sum(1 for r in results if r["status"] == "SKIP")
    warn_count = sum(1 for r in results if r["status"] == "WARN")
    total_count = len(results)

    print(f"\nTotal tests: {total_count}")
    print(f"Passed: {pass_count} ({pass_count/total_count*100:.1f}%)")
    print(f"Failed: {fail_count} ({fail_count/total_count*100:.1f}%)")
    print(f"Skipped: {skip_count} ({skip_count/total_count*100:.1f}%)")
    print(f"Warnings: {warn_count} ({warn_count/total_count*100:.1f}%)")

    # Save report
    report_path = PROJECT_ROOT / "tests" / "QUERY_TEST_REPORT.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# Query Functionality Test Report\n\n")
        f.write(f"**Test Date**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**API URL**: http://127.0.0.1:8002\n\n")

        f.write("## Test Results Summary\n\n")
        f.write("| Category | Total | Pass | Fail | Skip | Warn |\n")
        f.write("|----------|-------|------|------|------|------|\n")
        f.write(f"| Overall | {total_count} | {pass_count} | {fail_count} | {skip_count} | {warn_count} |\n\n")

        f.write("## Detailed Results\n\n")
        for i, result in enumerate(results, 1):
            status_symbol = "PASS" if result["status"] == "PASS" else "FAIL" if result["status"] == "FAIL" else "SKIP" if result["status"] == "SKIP" else "WARN"
            f.write(f"### {i}. {result['test']}\n\n")
            f.write(f"**Status**: {status_symbol}\n")
            f.write(f"**Details**: {result['details']}\n\n")

        f.write("## Database Status\n\n")
        f.write(f"- Files: {db_status['file_count']}\n")
        f.write(f"- Chunks: {db_status['chunk_count']}\n\n")

        if db_status['chunk_count'] == 0:
            f.write("## Recommendations\n\n")
            f.write("### Action Required: Upload and Process Documents\n\n")
            f.write("The database currently has no chunks. You need to:\n")
            f.write("1. Upload document files\n")
            f.write("2. Process documents into chunks\n")
            f.write("3. Generate vector embeddings\n\n")
            f.write("Use these API endpoints:\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/files/upload - Upload files\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/chunks/upload - Process into chunks\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/files/{file_id}/process - Process uploaded files\n\n")

    print(f"\nDetailed report saved to: {report_path}")


if __name__ == "__main__":
    test_query_api()
