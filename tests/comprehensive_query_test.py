#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
查询功能综合测试脚本
测试 RAG 系统的查询 API，包括单知识库和跨知识库查询
"""

import os
import sys
import time
import json
from pathlib import Path
from typing import Dict, Any, List
import requests

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))


class QueryTester:
    """查询功能测试器"""

    def __init__(self, base_url: str = "http://127.0.0.1:8002"):
        self.base_url = base_url
        self.results = []
        self.test_count = 0
        self.pass_count = 0
        self.fail_count = 0

    def log_test(self, test_name: str, status: str, details: str = "", response_time: float = 0):
        """记录测试结果"""
        result = {
            "test_name": test_name,
            "status": status,  # PASS, FAIL, WARN
            "details": details,
            "response_time": response_time
        }
        self.results.append(result)
        self.test_count += 1

        if status == "PASS":
            self.pass_count += 1
        elif status == "FAIL":
            self.fail_count += 1

        # 打印结果
        status_symbol = "✓" if status == "PASS" else "✗" if status == "FAIL" else "⚠"
        print(f"{status_symbol} {test_name}: {status} ({response_time:.2f}s)")
        if details:
            print(f"  详情: {details}")

    def check_server_health(self) -> bool:
        """检查服务器健康状态"""
        try:
            response = requests.get(f"{self.base_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                print(f"\n✓ 服务器运行正常")
                print(f"  存储模式: {data.get('mode', 'unknown')}")
                print(f"  知识库数量: {data.get('system_stats', {}).get('knowledge_bases', {}).get('total', 0)}")
                print(f"  总文件数: {data.get('system_stats', {}).get('files', {}).get('total', 0)}")
                print(f"  总分块数: {data.get('system_stats', {}).get('chunks', {}).get('total', 0)}")
                return True
            return False
        except Exception as e:
            print(f"✗ 服务器健康检查失败: {str(e)}")
            return False

    def get_chunk_count(self, knowledge_base: str = "default") -> int:
        """获取知识库的分块数量"""
        try:
            response = requests.get(
                f"{self.base_url}/api/v1/chunks",
                params={"knowledge_base": knowledge_base},
                timeout=5
            )
            if response.status_code == 200:
                chunks = response.json()
                return sum(chunk.get("chunk_count", 0) for chunk in chunks)
            return 0
        except Exception as e:
            print(f"  获取分块数量失败: {str(e)}")
            return 0

    def test_query(self, question: str, knowledge_base: str = "default",
                  expected_in_answer: str = None) -> Dict[str, Any]:
        """执行查询测试"""
        try:
            start_time = time.time()

            payload = {
                "question": question,
                "knowledge_base": knowledge_base,
                "top_k": 5,
                "threshold": 0.7
            }

            response = requests.post(
                f"{self.base_url}/api/v1/query",
                json=payload,
                timeout=30
            )

            response_time = time.time() - start_time

            if response.status_code == 200:
                data = response.json()

                # 验证响应结构
                required_fields = ["answer", "sources", "query", "processing_time", "knowledge_base"]
                missing_fields = [f for f in required_fields if f not in data]

                if missing_fields:
                    return {
                        "success": False,
                        "error": f"响应缺少字段: {missing_fields}",
                        "response_time": response_time,
                        "data": data
                    }

                # 检查是否包含预期内容
                if expected_in_answer and expected_in_answer not in data.get("answer", ""):
                    return {
                        "success": False,
                        "error": f"答案中未找到预期内容: {expected_in_answer}",
                        "response_time": response_time,
                        "answer": data.get("answer", "")[:200]
                    }

                return {
                    "success": True,
                    "response_time": response_time,
                    "answer_length": len(data.get("answer", "")),
                    "sources_count": len(data.get("sources", [])),
                    "data": data
                }
            else:
                return {
                    "success": False,
                    "error": f"HTTP {response.status_code}: {response.text}",
                    "response_time": response_time
                }

        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "response_time": 0
            }

    def run_basic_query_tests(self):
        """运行基础查询测试"""
        print("\n" + "="*60)
        print("基础查询测试")
        print("="*60)

        # 首先检查是否有分块数据
        chunk_count = self.get_chunk_count("default")
        print(f"\n当前知识库分块数: {chunk_count}")

        if chunk_count == 0:
            print("\n⚠ 知识库为空，跳过查询测试")
            self.log_test(
                "基础查询测试",
                "WARN",
                "知识库为空，请先上传并处理文档"
            )
            return

        # 测试用例
        test_cases = [
            {
                "name": "基本概念查询",
                "question": "什么是prompt engineering？",
                "kb": "default"
            },
            {
                "name": "技术参数查询",
                "question": "解释LLM配置中的temperature参数",
                "kb": "default"
            },
            {
                "name": "对比查询",
                "question": "top-K和top-P采样有什么区别？",
                "kb": "default"
            },
            {
                "name": "具体技术查询",
                "question": "描述Chain of Thought提示技术",
                "kb": "default"
            },
            {
                "name": "提示技术查询",
                "question": "什么是few-shot prompting？",
                "kb": "default"
            }
        ]

        for test_case in test_cases:
            result = self.test_query(
                test_case["question"],
                test_case["kb"]
            )

            if result["success"]:
                self.log_test(
                    test_case["name"],
                    "PASS",
                    f"答案长度: {result['answer_length']}, 源文档数: {result['sources_count']}",
                    result["response_time"]
                )
            else:
                self.log_test(
                    test_case["name"],
                    "FAIL",
                    result["error"],
                    result["response_time"]
                )

    def run_edge_case_tests(self):
        """运行边界情况测试"""
        print("\n" + "="*60)
        print("边界情况测试")
        print("="*60)

        edge_cases = [
            {
                "name": "空查询测试",
                "question": "",
                "kb": "default",
                "should_fail": True
            },
            {
                "name": "超长查询测试",
                "question": "什么是prompt engineering？ " * 50,
                "kb": "default",
                "should_fail": False
            },
            {
                "name": "特殊字符查询",
                "question": "测试 @#$%^&*() 特殊字符",
                "kb": "default",
                "should_fail": False
            },
            {
                "name": "无关查询测试",
                "question": "如何制作巧克力蛋糕？",
                "kb": "default",
                "should_fail": False
            }
        ]

        for test_case in edge_cases:
            result = self.test_query(
                test_case["question"],
                test_case["kb"]
            )

            if test_case["should_fail"]:
                # 期望失败的情况
                if not result["success"]:
                    self.log_test(
                        test_case["name"],
                        "PASS",
                        "正确处理了无效输入",
                        result["response_time"]
                    )
                else:
                    self.log_test(
                        test_case["name"],
                        "WARN",
                        "应该失败但成功了",
                        result["response_time"]
                    )
            else:
                # 期望成功的情况
                if result["success"]:
                    self.log_test(
                        test_case["name"],
                        "PASS",
                        f"答案长度: {result['answer_length']}",
                        result["response_time"]
                    )
                else:
                    self.log_test(
                        test_case["name"],
                        "FAIL",
                        result["error"],
                        result["response_time"]
                    )

    def test_cross_knowledge_base_query(self):
        """测试跨知识库查询"""
        print("\n" + "="*60)
        print("跨知识库查询测试")
        print("="*60)

        # 测试跨所有知识库查询
        result = self.test_query(
            "什么是prompt engineering？",
            "all"
        )

        if result["success"]:
            self.log_test(
                "跨知识库查询",
                "PASS",
                f"答案长度: {result['answer_length']}, 源文档数: {result['sources_count']}",
                result["response_time"]
            )
        else:
            # 如果没有多个知识库，可能会失败
            self.log_test(
                "跨知识库查询",
                "WARN",
                result.get("error", "可能需要创建多个知识库"),
                result.get("response_time", 0)
            )

    def test_invalid_knowledge_base(self):
        """测试无效知识库查询"""
        print("\n" + "="*60)
        print("无效知识库测试")
        print("="*60)

        result = self.test_query(
            "测试问题",
            "nonexistent_kb_12345"
        )

        # 应该返回空知识库消息而不是崩溃
        if result["success"]:
            answer = result.get("data", {}).get("answer", "")
            if "为空" in answer or "不存在" in answer:
                self.log_test(
                    "无效知识库查询",
                    "PASS",
                    "正确处理了不存在的知识库",
                    result["response_time"]
                )
            else:
                self.log_test(
                    "无效知识库查询",
                    "WARN",
                    f"意外响应: {answer[:100]}",
                    result["response_time"]
                )
        else:
            self.log_test(
                "无效知识库查询",
                "PASS",
                "正确拒绝了无效知识库",
                result["response_time"]
            )

    def test_query_parameters(self):
        """测试查询参数"""
        print("\n" + "="*60)
        print("查询参数测试")
        print("="*60)

        # 测试不同的 top_k 值
        for top_k in [1, 3, 10]:
            try:
                start_time = time.time()
                payload = {
                    "question": "什么是prompt engineering？",
                    "knowledge_base": "default",
                    "top_k": top_k
                }
                response = requests.post(
                    f"{self.base_url}/api/v1/query",
                    json=payload,
                    timeout=30
                )
                response_time = time.time() - start_time

                if response.status_code == 200:
                    data = response.json()
                    sources_count = len(data.get("sources", []))
                    self.log_test(
                        f"top_k={top_k} 参数测试",
                        "PASS",
                        f"返回 {sources_count} 个源文档",
                        response_time
                    )
                else:
                    self.log_test(
                        f"top_k={top_k} 参数测试",
                        "FAIL",
                        f"HTTP {response.status_code}",
                        response_time
                    )
            except Exception as e:
                self.log_test(
                    f"top_k={top_k} 参数测试",
                    "FAIL",
                    str(e),
                    0
                )

    def run_all_tests(self):
        """运行所有测试"""
        print("\n" + "="*60)
        print("RAG 系统查询功能综合测试")
        print("="*60)
        print(f"测试时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"API 地址: {self.base_url}")

        # 1. 健康检查
        if not self.check_server_health():
            print("\n✗ 服务器未运行，测试终止")
            return

        # 2. 基础查询测试
        self.run_basic_query_tests()

        # 3. 边界情况测试
        self.run_edge_case_tests()

        # 4. 跨知识库查询
        self.test_cross_knowledge_base_query()

        # 5. 无效知识库测试
        self.test_invalid_knowledge_base()

        # 6. 查询参数测试
        self.test_query_parameters()

        # 生成报告
        self.generate_report()

    def generate_report(self):
        """生成测试报告"""
        print("\n" + "="*60)
        print("测试结果汇总")
        print("="*60)

        # 计算平均响应时间
        response_times = [r["response_time"] for r in self.results if r["response_time"] > 0]
        avg_time = sum(response_times) / len(response_times) if response_times else 0
        max_time = max(response_times) if response_times else 0
        min_time = min(response_times) if response_times else 0

        print(f"\n总测试数: {self.test_count}")
        print(f"通过: {self.pass_count} ({self.pass_count/self.test_count*100:.1f}%)")
        print(f"失败: {self.fail_count} ({self.fail_count/self.test_count*100:.1f}%)")
        print(f"警告: {self.test_count - self.pass_count - self.fail_count}")

        print(f"\n性能统计:")
        print(f"平均响应时间: {avg_time:.2f}秒")
        print(f"最大响应时间: {max_time:.2f}秒")
        print(f"最小响应时间: {min_time:.2f}秒")

        # 生成详细报告文件
        report_path = PROJECT_ROOT / "tests" / "QUERY_TEST_REPORT.md"
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("# 查询功能测试报告\n\n")
            f.write(f"**测试时间**: {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"**API 地址**: {self.base_url}\n\n")

            f.write("## 测试结果摘要\n\n")
            f.write("| 测试类别 | 测试数量 | 通过 | 失败 | 通过率 |\n")
            f.write("|---------|---------|------|------|--------|\n")
            f.write(f"| 总计 | {self.test_count} | {self.pass_count} | {self.fail_count} | {self.pass_count/self.test_count*100:.1f}% |\n\n")

            f.write("## 性能分析\n\n")
            f.write(f"- **平均响应时间**: {avg_time:.2f}秒\n")
            f.write(f"- **最大响应时间**: {max_time:.2f}秒\n")
            f.write(f"- **最小响应时间**: {min_time:.2f}秒\n\n")

            f.write("## 详细测试结果\n\n")
            for i, result in enumerate(self.results, 1):
                status_symbol = "✓" if result["status"] == "PASS" else "✗" if result["status"] == "FAIL" else "⚠"
                f.write(f"### {i}. {result['test_name']}\n\n")
                f.write(f"**状态**: {status_symbol} {result['status']}\n")
                f.write(f"**响应时间**: {result['response_time']:.2f}秒\n")
                if result["details"]:
                    f.write(f"**详情**: {result['details']}\n")
                f.write("\n")

            f.write("## 建议\n\n")
            if self.fail_count > 0:
                f.write("### 需要修复的问题\n\n")
                failed_tests = [r for r in self.results if r["status"] == "FAIL"]
                for test in failed_tests:
                    f.write(f"- **{test['test_name']}**: {test['details']}\n")
                f.write("\n")

            if avg_time > 2:
                f.write("### 性能优化建议\n\n")
                f.write("- 平均响应时间较长，建议优化向量检索性能\n")
                f.write("- 考虑增加缓存机制\n")
                f.write("- 检查数据库查询效率\n\n")

        print(f"\n详细报告已保存至: {report_path}")


def main():
    """主函数"""
    tester = QueryTester()
    tester.run_all_tests()


if __name__ == "__main__":
    main()
