#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""智能查询路由器 - 自动分析查询并选择最佳检索引擎"""

import re
import time
from typing import List, Dict, Any, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from ..config.models import IndexType, QueryAnalysis, RAGResponse
from ..utils.logger import rag_logger


class QueryRouter:
    """
    智能查询路由器

    自动分析查询特征，决定使用向量检索、PageIndex 还是混合模式
    """

    # 复杂查询模式（需要推理）
    COMPLEX_PATTERNS = [
        (r"对比|比较|差异|区别", "comparison"),
        (r"趋势|变化|增长|下降|波动", "trend"),
        (r"为什么|原因|导致|因素", "causality"),
        (r"如何|怎么|步骤|流程|方法", "procedure"),
        (r"关系|关联|联系|影响", "relationship"),
        (r"第[一二三四五六七八九十\d]+[章节条]|Chapter\s*\d+", "navigation"),
        (r"总结|概括|概述|综述", "summary"),
        (r"分析|解读|解释", "analysis"),
        (r"哪些|分别|各自", "enumeration"),
    ]

    # 简单查询模式
    SIMPLE_PATTERNS = [
        (r"什么是|是什么|定义", "definition"),
        (r"有(哪些|没有)|存在", "existence"),
        (r"多少|几(个|年|月)", "quantity"),
    ]

    def __init__(
        self,
        vector_rag=None,
        pageindex_rag=None,
        pageindex_enabled: bool = True
    ):
        """
        初始化查询路由器

        Args:
            vector_rag: 向量检索 RAG 实例
            pageindex_rag: PageIndex RAG 实例
            pageindex_enabled: PageIndex 是否可用
        """
        self.vector_rag = vector_rag
        self.pageindex_rag = pageindex_rag
        self.pageindex_enabled = pageindex_enabled
        self.logger = rag_logger

    def analyze_query(self, question: str) -> QueryAnalysis:
        """
        分析查询特征

        Args:
            question: 用户问题

        Returns:
            查询分析结果
        """
        analysis = QueryAnalysis()
        patterns_matched = []

        for pattern, pattern_type in self.COMPLEX_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                patterns_matched.append(f"complex:{pattern_type}")

        for pattern, pattern_type in self.SIMPLE_PATTERNS:
            if re.search(pattern, question, re.IGNORECASE):
                patterns_matched.append(f"simple:{pattern_type}")

        analysis.patterns_matched = patterns_matched

        complex_count = len([p for p in patterns_matched if p.startswith("complex:")])
        simple_count = len([p for p in patterns_matched if p.startswith("simple:")])

        if complex_count > 0:
            analysis.query_type = "complex_reasoning"
            analysis.complexity_score = 0.6 + (complex_count * 0.1)
        elif simple_count > 0:
            analysis.query_type = "simple"
            analysis.complexity_score = 0.2 + (simple_count * 0.05)
        elif len(question) < 15:
            analysis.query_type = "simple"
            analysis.complexity_score = 0.2
        else:
            analysis.query_type = "hybrid"
            analysis.complexity_score = 0.4

        analysis.complexity_score = min(analysis.complexity_score, 1.0)

        return analysis

    def get_available_engines(self) -> List[str]:
        """获取可用的检索引擎列表"""
        engines = []

        if self.vector_rag is not None:
            chunk_count = self.vector_rag.get_chunk_count()
            if chunk_count > 0:
                engines.append(IndexType.VECTOR)

        if self.pageindex_enabled and self.pageindex_rag is not None:
            doc_count = self.pageindex_rag.get_document_count()
            if doc_count > 0:
                engines.append(IndexType.PAGEINDEX)

        return engines

    def route_and_query(
        self, 
        question: str, 
        top_k: int = 5
    ) -> Tuple[RAGResponse, str, Dict[str, Any]]:
        """
        路由查询到最佳引擎并返回结果

        Args:
            question: 用户问题
            top_k: 返回结果数量

        Returns:
            (RAG响应, 使用的引擎, 路由详情)
        """
        start_time = time.time()

        analysis = self.analyze_query(question)

        engines = self.get_available_engines()
        
        routing_info = {
            "question": question[:100],
            "query_type": analysis.query_type,
            "complexity_score": round(analysis.complexity_score, 2),
            "patterns_matched": analysis.patterns_matched,
            "available_engines": engines,
            "selected_engine": "",
            "reason": ""
        }

        if not engines:
            routing_info["selected_engine"] = "none"
            routing_info["reason"] = "No documents in knowledge base"
            return RAGResponse(
                answer="知识库为空，请先上传文档。",
                query=question,
                processing_time=time.time() - start_time
            ), "none", routing_info

        if len(engines) == 1:
            engine = engines[0]
            routing_info["selected_engine"] = engine
            routing_info["reason"] = f"Single engine available: {engine}"
            self.logger.info(f"[ROUTING] Single engine: {engine} | Query: {question[:50]}")
            return self._query_single_engine(engine, question, top_k), engine, routing_info

        if analysis.query_type == "complex_reasoning":
            if IndexType.PAGEINDEX in engines:
                routing_info["selected_engine"] = "pageindex"
                routing_info["reason"] = f"Complex query (score: {analysis.complexity_score:.2f}), patterns: {analysis.patterns_matched}"
                self.logger.info(f"[ROUTING] Complex query -> PageIndex | Score: {analysis.complexity_score:.2f} | Patterns: {analysis.patterns_matched} | Query: {question[:50]}")
                result = self._query_with_fallback(
                    [IndexType.PAGEINDEX, IndexType.VECTOR],
                    question, top_k
                )
                return result[0], result[1], routing_info

        elif analysis.query_type == "simple":
            routing_info["selected_engine"] = "vector"
            routing_info["reason"] = f"Simple query (score: {analysis.complexity_score:.2f})"
            self.logger.info(f"[ROUTING] Simple query -> Vector | Score: {analysis.complexity_score:.2f} | Query: {question[:50]}")
            result = self._query_with_fallback(
                [IndexType.VECTOR, IndexType.PAGEINDEX],
                question, top_k
            )
            return result[0], result[1], routing_info

        routing_info["selected_engine"] = "hybrid"
        routing_info["reason"] = f"Hybrid mode - parallel execution"
        self.logger.info(f"[ROUTING] Hybrid mode | Query: {question[:50]}")
        return self._query_parallel_merge(engines, question, top_k)

    def _query_single_engine(
        self, engine: str, question: str, top_k: int
    ) -> RAGResponse:
        """查询单个引擎"""
        try:
            if engine == IndexType.VECTOR:
                return self.vector_rag.query(question)
            elif engine == IndexType.PAGEINDEX:
                return self.pageindex_rag.query(question, top_k)
        except Exception as e:
            self.logger.error(f"引擎 {engine} 查询失败: {str(e)}")
            return RAGResponse(
                answer=f"查询失败: {str(e)}",
                query=question,
                processing_time=0
            )

    def _query_with_fallback(
        self, 
        engine_priority: List[str], 
        question: str, 
        top_k: int
    ) -> Tuple[RAGResponse, str]:
        """按优先级查询，失败时降级到下一个引擎"""
        last_error = None

        for engine in engine_priority:
            try:
                if engine == IndexType.VECTOR and self.vector_rag:
                    result = self.vector_rag.query(question)
                    self.logger.info(f"[ROUTING] Fallback -> Vector (success)")
                    return result, engine
                elif engine == IndexType.PAGEINDEX and self.pageindex_rag:
                    result = self.pageindex_rag.query(question, top_k)
                    self.logger.info(f"[ROUTING] Fallback -> PageIndex (success)")
                    return result, engine
            except Exception as e:
                self.logger.warning(f"[ROUTING] Engine {engine} failed, trying fallback: {str(e)}")
                last_error = e

        return RAGResponse(
            answer=f"所有引擎查询失败: {str(last_error)}",
            query=question,
            processing_time=0
        ), "failed"

    def _query_parallel_merge(
        self, 
        engines: List[str], 
        question: str, 
        top_k: int
    ) -> Tuple[RAGResponse, str]:
        """并行查询多个引擎并合并结果"""
        results: Dict[str, RAGResponse] = {}

        def query_engine(engine: str) -> Tuple[str, RAGResponse]:
            try:
                if engine == IndexType.VECTOR:
                    return engine, self.vector_rag.query(question)
                elif engine == IndexType.PAGEINDEX:
                    return engine, self.pageindex_rag.query(question, top_k)
            except Exception as e:
                self.logger.error(f"[ROUTING] Engine {engine} query failed: {str(e)}")
                return engine, RAGResponse(
                    answer=f"查询失败: {str(e)}",
                    query=question,
                    processing_time=0
                )

        self.logger.info(f"[ROUTING] Parallel query started | Engines: {engines} | Query: {question[:50]}")

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = {executor.submit(query_engine, e): e for e in engines}

            for future in as_completed(futures):
                engine, result = future.result()
                results[engine] = result
                self.logger.info(f"[ROUTING] Engine {engine} completed | Sources: {len(result.sources)} | Time: {result.processing_time:.2f}s")

        if IndexType.PAGEINDEX in results and results[IndexType.PAGEINDEX].sources:
            primary_result = results[IndexType.PAGEINDEX]
            primary_engine = IndexType.PAGEINDEX

            if IndexType.VECTOR in results and results[IndexType.VECTOR].sources:
                vector_sources = results[IndexType.VECTOR].sources[:2]
                existing_contents = {s.get("content", "") for s in primary_result.sources}

                for source in vector_sources:
                    if source.get("content", "") not in existing_contents:
                        primary_result.sources.append(source)

            self.logger.info(f"[ROUTING] Primary: PageIndex | Merged {len(primary_result.sources)} sources total")

        elif IndexType.VECTOR in results:
            primary_result = results[IndexType.VECTOR]
            primary_engine = IndexType.VECTOR
            self.logger.info(f"[ROUTING] Primary: Vector | Sources: {len(primary_result.sources)}")
        else:
            primary_result = list(results.values())[0] if results else RAGResponse(
                answer="无法获取查询结果",
                query=question,
                processing_time=0
            )
            primary_engine = list(results.keys())[0] if results else "none"
            self.logger.info(f"[ROUTING] No valid results | Primary: {primary_engine}")

        total_time = sum(r.processing_time for r in results.values())
        primary_result.processing_time = total_time / len(results) if results else 0

        return primary_result, primary_engine

    def update_rag_instances(
        self, 
        vector_rag=None, 
        pageindex_rag=None
    ):
        """更新 RAG 实例"""
        if vector_rag is not None:
            self.vector_rag = vector_rag
        if pageindex_rag is not None:
            self.pageindex_rag = pageindex_rag

    def set_pageindex_enabled(self, enabled: bool):
        """设置 PageIndex 是否可用"""
        self.pageindex_enabled = enabled
