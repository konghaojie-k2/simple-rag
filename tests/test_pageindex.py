#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PageIndex 集成测试

测试智能路由功能：
1. 上传路由器：文档分析 + 索引选择
2. 查询路由器：查询分析 + 引擎选择
"""

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from rag_core.router import UploadRouter, QueryRouter
from rag_core.config.models import IndexType, PageIndexConfig
from rag_core.utils.logger import setup_logger

logger = setup_logger(log_level="DEBUG")


def test_upload_router_analysis():
    """Test upload router document analysis"""
    print("\n" + "=" * 60)
    print("Test Upload Router - Document Analysis")
    print("=" * 60)

    router = UploadRouter(pageindex_enabled=True)

    print("\n1. Test query pattern matching")
    test_queries = [
        ("什么是机器学习", "simple"),
        ("对比一下A和B的区别", "complex_reasoning"),
        ("2023年的销售趋势如何", "complex_reasoning"),
        ("第三章讲了什么", "complex_reasoning"),
        ("如何安装这个软件", "complex_reasoning"),
        ("多少钱", "simple"),
        ("为什么会出现这个错误", "complex_reasoning"),
        ("有什么功能", "simple"),
    ]

    from rag_core.router.query_router import QueryRouter as QR
    qr = QR(vector_rag=None, pageindex_rag=None, pageindex_enabled=True)

    for query, expected_type in test_queries:
        analysis = qr.analyze_query(query)
        status = "[OK]" if expected_type in analysis.query_type else "[FAIL]"
        print(f"  {status} '{query}' -> {analysis.query_type} (complexity: {analysis.complexity_score:.2f})")

    print("\n2. Test file type detection")
    test_files = [
        ("document.pdf", "application/pdf", True),
        ("report.docx", "application/docx", False),
        ("data.txt", "text/plain", False),
        ("manual.pdf", None, True),
    ]

    for filename, content_type, expected_is_pdf in test_files:
        is_pdf = router._is_pdf(Path(filename).suffix, content_type)
        status = "[OK]" if is_pdf == expected_is_pdf else "[FAIL]"
        print(f"  {status} {filename} -> is_pdf={is_pdf}")

    print("\nUpload router basic test completed!")


def test_query_router_analysis():
    """Test query router query analysis"""
    print("\n" + "=" * 60)
    print("Test Query Router - Query Analysis")
    print("=" * 60)

    from rag_core.router.query_router import QueryRouter as QR
    qr = QR(vector_rag=None, pageindex_rag=None, pageindex_enabled=True)

    test_cases = [
        ("什么是RAG？", "simple"),
        ("对比向量检索和 PageIndex 的优缺点", "complex_reasoning"),
        ("第三章介绍了哪些内容", "complex_reasoning"),
        ("如何配置系统", "complex_reasoning"),
        ("总结一下这份报告的核心观点", "complex_reasoning"),
        ("有多少个文件", "simple"),
        ("2022年和2023年的收入对比", "complex_reasoning"),
        ("解释一下这个概念", "complex_reasoning"),
    ]

    for query, expected_type in test_cases:
        analysis = qr.analyze_query(query)
        matched = expected_type in analysis.query_type
        status = "[OK]" if matched else "[FAIL]"
        print(f"  {status} Query: {query}")
        print(f"      Type: {analysis.query_type}, Complexity: {analysis.complexity_score:.2f}")
        print(f"      Patterns: {analysis.patterns_matched}")
        print()

    print("Query router basic test completed!")


def test_pageindex_score():
    """Test PageIndex suitability score calculation"""
    print("\n" + "=" * 60)
    print("Test PageIndex Suitability Score")
    print("=" * 60)

    router = UploadRouter(pageindex_enabled=True)

    from rag_core.config.models import DocumentAnalysis

    test_cases = [
        {"page_count": 5, "has_toc": False, "has_chapters": False, "text_density": 0.5},
        {"page_count": 15, "has_toc": False, "has_chapters": False, "text_density": 0.5},
        {"page_count": 25, "has_toc": True, "has_chapters": False, "text_density": 0.5},
        {"page_count": 30, "has_toc": True, "has_chapters": True, "text_density": 0.6},
        {"page_count": 60, "has_toc": True, "has_chapters": True, "text_density": 0.8},
        {"page_count": 100, "has_toc": True, "has_chapters": True, "text_density": 0.9},
    ]

    print("\nScore calculation rules:")
    print("  Pages >= 50: +0.35")
    print("  Pages >= 20: +0.25")
    print("  Pages >= 10: +0.15")
    print("  Has TOC: +0.30")
    print("  Has chapters: +0.20")
    print("  Text density >= 0.5: +0.15")
    print("  >= 0.5 recommends PageIndex\n")

    for case in test_cases:
        analysis = DocumentAnalysis(**case)
        score = router._calculate_pageindex_score(analysis)
        recommended = IndexType.PAGEINDEX if score >= 0.5 else IndexType.VECTOR
        print(f"  Pages={case['page_count']:3d}, TOC={str(case['has_toc']):5s}, "
              f"Chapters={str(case['has_chapters']):5s} -> Score={score:.2f} -> {recommended}")

    print("\nScore calculation test completed!")


def test_config():
    """Test config classes"""
    print("\n" + "=" * 60)
    print("Test Config Classes")
    print("=" * 60)

    config = PageIndexConfig(
        enabled=True,
        openai_api_key="test-key",
        openai_base_url="https://api.openai.com/v1",
        model="gpt-4o"
    )

    print(f"  enabled: {config.enabled}")
    print(f"  model: {config.model}")
    print(f"  max_pages_per_node: {config.max_pages_per_node}")

    print("\nConfig class test completed!")


def main():
    """Run all tests"""
    print("\n" + "=" * 60)
    print("PageIndex Integration Tests")
    print("=" * 60)

    try:
        test_config()
        test_upload_router_analysis()
        test_query_router_analysis()
        test_pageindex_score()

        print("\n" + "=" * 60)
        print("All tests completed!")
        print("=" * 60)

    except Exception as e:
        logger.error(f"Test failed: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
