#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
RAG API 测试运行器

简化的测试运行脚本，用于快速执行 API 测试。
"""

import os
import sys
import subprocess
from pathlib import Path

# 添加项目根目录到路径
PROJECT_ROOT = Path(__file__).resolve().parents[0]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def run_tests(
    test_file: str = "tests/api_test.py",
    verbose: bool = True,
    coverage: bool = False,
    marker: str = None,
    function: str = None
):
    """
    运行测试

    Args:
        test_file: 测试文件路径
        verbose: 是否显示详细输出
        coverage: 是否生成覆盖率报告
        marker: 只运行带有特定标记的测试
        function: 运行特定的测试函数
    """
    # 构建 pytest 命令
    cmd = ["uv", "run", "pytest"]

    # 添加详细输出
    if verbose:
        cmd.append("-v")

    # 添加覆盖率
    if coverage:
        cmd.extend([
            "--cov=rag_core",
            "--cov=api_server",
            "--cov-report=html",
            "--cov-report=term"
        ])

    # 添加标记过滤器
    if marker:
        cmd.extend(["-m", marker])

    # 添加测试路径
    if function:
        cmd.append(f"{test_file}::{function}")
    else:
        cmd.append(test_file)

    # 添加额外的 pytest 选项
    cmd.extend([
        "--tb=short",
        "--disable-warnings",
        "--color=yes"
    ])

    print(f"运行命令: {' '.join(cmd)}")
    print("-" * 80)

    # 运行测试
    result = subprocess.run(cmd, cwd=PROJECT_ROOT)

    return result.returncode


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description="RAG API 测试运行器",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 运行所有测试
  python run_tests.py

  # 运行特定测试类
  python run_tests.py --class TestHealthCheck

  # 运行特定测试函数
  python run_tests.py --function TestHealthCheck::test_health_check_success

  # 运行带标记的测试
  python run_tests.py --marker api

  # 运行带覆盖率报告的测试
  python run_tests.py --coverage

  # 简化输出
  python run_tests.py --quiet
        """
    )

    parser.add_argument(
        "--class",
        dest="test_class",
        help="运行特定的测试类"
    )

    parser.add_argument(
        "--function",
        dest="test_function",
        help="运行特定的测试函数"
    )

    parser.add_argument(
        "--marker", "-m",
        help="只运行带有特定标记的测试"
    )

    parser.add_argument(
        "--coverage", "-c",
        action="store_true",
        help="生成覆盖率报告"
    )

    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="简化输出"
    )

    parser.add_argument(
        "--file", "-f",
        default="tests/api_test.py",
        help="测试文件路径（默认: tests/api_test.py）"
    )

    args = parser.parse_args()

    # 确定测试目标
    test_target = args.file
    if args.test_function:
        test_target = f"{args.file}::{args.test_function}"
    elif args.test_class:
        test_target = f"{args.file}::{args.test_class}"

    # 运行测试
    exit_code = run_tests(
        test_file=test_target,
        verbose=not args.quiet,
        coverage=args.coverage,
        marker=args.marker
    )

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
