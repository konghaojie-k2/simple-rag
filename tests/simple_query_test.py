#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简单查询功能测试
测试基本的查询功能，不依赖外部服务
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


def check_database_content():
    """检查数据库内容"""
    db_path = PROJECT_ROOT / "data" / "db" / "vector_store.db"

    if not db_path.exists():
        print("数据库文件不存在")
        return {
            "has_files": False,
            "has_chunks": False,
            "file_count": 0,
            "chunk_count": 0
        }

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # 检查文件表
        cursor.execute("SELECT COUNT(*) FROM files_default")
        file_count = cursor.fetchone()[0]

        # 检查向量表
        chunk_count = 0
        try:
            cursor.execute("SELECT COUNT(*) FROM vec_default")
            chunk_count = cursor.fetchone()[0]
        except:
            pass

        # 检查元数据表
        metadata_count = 0
        try:
            cursor.execute("SELECT COUNT(*) FROM metadata_default")
            metadata_count = cursor.fetchone()[0]
        except:
            pass

        conn.close()

        return {
            "has_files": file_count > 0,
            "has_chunks": chunk_count > 0,
            "file_count": file_count,
            "chunk_count": chunk_count,
            "metadata_count": metadata_count
        }

    except Exception as e:
        print(f"检查数据库失败: {e}")
        return {
            "has_files": False,
            "has_chunks": False,
            "file_count": 0,
            "chunk_count": 0
        }


def test_api_endpoint(base_url: str = "http://127.0.0.1:8002"):
    """测试 API 端点"""
    import requests

    results = []

    # 1. 健康检查
    print("\n1. 健康检查")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"PASS: 服务器运行正常")
            print(f"  状态: {data.get('status', 'unknown')}")
            print(f"  模式: {data.get('mode', 'unknown')}")

            # 获取系统统计
            stats = data.get('system_stats', {})
            kb_count = stats.get('knowledge_bases', {}).get('total', 0)
            file_count = stats.get('files', {}).get('total', 0)
            chunk_count = stats.get('chunks', {}).get('total', 0)

            print(f"  知识库数: {kb_count}")
            print(f"  文件数: {file_count}")
            print(f"  分块数: {chunk_count}")

            results.append({
                "test": "健康检查",
                "status": "PASS",
                "details": f"文件:{file_count}, 分块:{chunk_count}"
            })
        else:
            print(f"✗ 健康检查失败: HTTP {response.status_code}")
            results.append({
                "test": "健康检查",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"✗ 健康检查失败: {e}")
        results.append({
            "test": "健康检查",
            "status": "FAIL",
            "details": str(e)
        })

    # 2. 获取知识库列表
    print("\n2. 获取知识库列表")
    print("-" * 40)
    try:
        response = requests.get(f"{base_url}/api/v1/knowledge-bases", timeout=5)
        if response.status_code == 200:
            kbs = response.json()
            print(f"PASS: 获取到 {len(kbs)} 个知识库")
            for kb in kbs:
                print(f"  - {kb.get('name')}: {kb.get('file_count')} 个文件, {kb.get('chunk_count')} 个分块")
            results.append({
                "test": "获取知识库列表",
                "status": "PASS",
                "details": f"{len(kbs)} 个知识库"
            })
        else:
            print(f"✗ 获取知识库列表失败: HTTP {response.status_code}")
            results.append({
                "test": "获取知识库列表",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"✗ 获取知识库列表失败: {e}")
        results.append({
            "test": "获取知识库列表",
            "status": "FAIL",
            "details": str(e)
        })

    # 3. 获取文件列表
    print("\n3. 获取文件列表")
    print("-" * 40)
    try:
        response = requests.get(
            f"{base_url}/api/v1/files",
            params={"knowledge_base": "default"},
            timeout=5
        )
        if response.status_code == 200:
            files = response.json()
            print(f"✓ 获取到 {len(files)} 个文件")
            for file in files[:3]:  # 只显示前3个
                print(f"  - {file.get('filename')}: {file.get('file_size')} 字节")
            results.append({
                "test": "获取文件列表",
                "status": "PASS",
                "details": f"{len(files)} 个文件"
            })
        else:
            print(f"✗ 获取文件列表失败: HTTP {response.status_code}")
            results.append({
                "test": "获取文件列表",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"✗ 获取文件列表失败: {e}")
        results.append({
            "test": "获取文件列表",
            "status": "FAIL",
            "details": str(e)
        })

    # 4. 测试查询功能
    print("\n4. 测试查询功能")
    print("-" * 40)

    # 先检查是否有分块数据
    db_status = check_database_content()
    if db_status["chunk_count"] == 0:
        print("WARNING: 数据库中没有分块数据，跳过查询测试")
        print("  提示: 需要先上传文档并处理为分块")
        results.append({
            "test": "查询功能",
            "status": "SKIP",
            "details": "没有分块数据"
        })
    else:
        test_queries = [
            "什么是 prompt engineering?",
            "LLM 的 temperature 参数是什么?"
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
                    print(f"✓ 查询成功: {query}")
                    print(f"  响应时间: {response_time:.2f}秒")
                    print(f"  答案长度: {len(answer)} 字符")
                    print(f"  源文档数: {len(sources)}")
                    results.append({
                        "test": f"查询: {query[:30]}",
                        "status": "PASS",
                        "details": f"{response_time:.2f}s, {len(sources)} 个源"
                    })
                else:
                    print(f"✗ 查询失败: {query}")
                    print(f"  HTTP {response.status_code}: {response.text[:100]}")
                    results.append({
                        "test": f"查询: {query[:30]}",
                        "status": "FAIL",
                        "details": f"HTTP {response.status_code}"
                    })
            except Exception as e:
                print(f"✗ 查询失败: {query}")
                print(f"  错误: {e}")
                results.append({
                    "test": f"查询: {query[:30]}",
                    "status": "FAIL",
                    "details": str(e)
                })

    # 5. 测试无效知识库查询
    print("\n5. 测试无效知识库查询")
    print("-" * 40)
    try:
        payload = {
            "question": "测试问题",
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
            if "为空" in answer or "不存在" in answer:
                print(f"✓ 正确处理了无效知识库")
                print(f"  响应: {answer[:100]}")
                results.append({
                    "test": "无效知识库查询",
                    "status": "PASS",
                    "details": "正确处理"
                })
            else:
                print(f"⚠ 无效知识库返回了意外响应")
                results.append({
                    "test": "无效知识库查询",
                    "status": "WARN",
                    "details": "意外响应"
                })
        else:
            print(f"✗ 无效知识库查询失败: HTTP {response.status_code}")
            results.append({
                "test": "无效知识库查询",
                "status": "FAIL",
                "details": f"HTTP {response.status_code}"
            })
    except Exception as e:
        print(f"✗ 无效知识库查询失败: {e}")
        results.append({
            "test": "无效知识库查询",
            "status": "FAIL",
            "details": str(e)
        })

    return results


def generate_report(results: list):
    """生成测试报告"""
    print("\n" + "="*60)
    print("测试结果汇总")
    print("="*60)

    pass_count = sum(1 for r in results if r["status"] == "PASS")
    fail_count = sum(1 for r in results if r["status"] == "FAIL")
    skip_count = sum(1 for r in results if r["status"] == "SKIP")
    warn_count = sum(1 for r in results if r["status"] == "WARN")
    total_count = len(results)

    print(f"\n总测试数: {total_count}")
    print(f"通过: {pass_count} ({pass_count/total_count*100:.1f}%)")
    print(f"失败: {fail_count} ({fail_count/total_count*100:.1f}%)")
    print(f"跳过: {skip_count} ({skip_count/total_count*100:.1f}%)")
    print(f"警告: {warn_count} ({warn_count/total_count*100:.1f}%)")

    # 保存报告
    report_path = PROJECT_ROOT / "tests" / "SIMPLE_QUERY_TEST_REPORT.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("# 查询功能测试报告\n\n")
        f.write(f"**测试时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"**API 地址**: http://127.0.0.1:8002\n\n")

        f.write("## 测试结果摘要\n\n")
        f.write("| 测试类别 | 测试数量 | 通过 | 失败 | 跳过 | 警告 |\n")
        f.write("|---------|---------|------|------|------|------|\n")
        f.write(f"| 总计 | {total_count} | {pass_count} | {fail_count} | {skip_count} | {warn_count} |\n\n")

        f.write("## 详细测试结果\n\n")
        for i, result in enumerate(results, 1):
            status_symbol = "✓" if result["status"] == "PASS" else "✗" if result["status"] == "FAIL" else "⊘" if result["status"] == "SKIP" else "⚠"
            f.write(f"### {i}. {result['test']}\n\n")
            f.write(f"**状态**: {status_symbol} {result['status']}\n")
            f.write(f"**详情**: {result['details']}\n\n")

        f.write("## 数据库状态\n\n")
        db_status = check_database_content()
        f.write(f"- 文件数: {db_status['file_count']}\n")
        f.write(f"- 分块数: {db_status['chunk_count']}\n")
        f.write(f"- 元数据数: {db_status['metadata_count']}\n\n")

        if db_status['chunk_count'] == 0:
            f.write("## 建议\n\n")
            f.write("### ⚠️ 需要上传并处理文档\n\n")
            f.write("当前数据库中没有分块数据，需要：\n")
            f.write("1. 上传文档文件\n")
            f.write("2. 处理文档为分块\n")
            f.write("3. 生成向量嵌入\n\n")
            f.write("可以使用以下API端点：\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/files/upload - 上传文件\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/chunks/upload - 处理为分块\n")
            f.write("- POST /api/v1/knowledge-bases/{kb_name}/files/{file_id}/process - 处理已上传文件\n\n")

    print(f"\n详细报告已保存至: {report_path}")


def main():
    """主函数"""
    print("="*60)
    print("RAG 系统查询功能简单测试")
    print("="*60)
    print(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")

    # 检查数据库状态
    print("\n数据库状态:")
    print("-"*40)
    db_status = check_database_content()
    print(f"文件数: {db_status['file_count']}")
    print(f"分块数: {db_status['chunk_count']}")
    print(f"元数据数: {db_status['metadata_count']}")

    if db_status['file_count'] > 0 and db_status['chunk_count'] == 0:
        print("\nWARNING: 有文件但没有分块，需要处理文档")

    # 运行测试
    results = test_api_endpoint()

    # 生成报告
    generate_report(results)


if __name__ == "__main__":
    main()
