#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""智能上传路由器 - 自动分析文档并选择最佳索引方式"""

import re
from typing import Tuple, Optional
from pathlib import Path

from ..config.models import IndexType, DocumentAnalysis
from ..utils.logger import rag_logger


class UploadRouter:
    """
    智能上传路由器

    自动分析文档特征，决定使用向量检索还是 PageIndex 推理检索
    """

    # PageIndex 阈值配置
    PAGEINDEX_MIN_PAGES = 10
    PAGEINDEX_LONG_DOC_PAGES = 20
    PAGEINDEX_VERY_LONG_DOC_PAGES = 50

    # 目录/章节关键词（多语言）
    TOC_KEYWORDS = [
        "目录", "目次", "contents", "table of contents",
        "index", "概述", "overview", "introduction",
        "章节", "chapter", "section", "part"
    ]

    # 章节标题模式
    CHAPTER_PATTERNS = [
        r"第[一二三四五六七八九十\d]+[章节部篇]",
        r"Chapter\s*\d+",
        r"Section\s*\d+",
        r"Part\s*\d+",
        r"[一二三四五六七八九十]+[、.．]",
        r"\d+[\.．]\s+\S+",
        r"^\d+\.\d+\s+\S+"
    ]

    def __init__(self, pageindex_enabled: bool = True):
        """
        初始化上传路由器

        Args:
            pageindex_enabled: PageIndex 是否可用
        """
        self.pageindex_enabled = pageindex_enabled
        self.logger = rag_logger

    def analyze_and_route(
        self, 
        file_content: bytes, 
        filename: str,
        content_type: str = None
    ) -> Tuple[str, DocumentAnalysis]:
        """
        分析文档并决定索引方式

        Args:
            file_content: 文件内容
            filename: 文件名
            content_type: MIME 类型

        Returns:
            (索引类型, 文档分析结果)
        """
        analysis = DocumentAnalysis()

        try:
            file_ext = Path(filename).suffix.lower()

            # 检查是否为PDF
            if not self._is_pdf(file_ext, content_type):
                analysis.recommended_index = IndexType.VECTOR
                analysis.pageindex_score = 0.0
                self.logger.info(f"[UPLOAD] Non-PDF file -> Vector | File: {filename} | Ext: {file_ext}")
                return IndexType.VECTOR, analysis

            # 检查PageIndex是否启用
            if not self.pageindex_enabled:
                analysis.recommended_index = IndexType.VECTOR
                self.logger.info(f"[UPLOAD] PageIndex disabled -> Vector | File: {filename}")
                return IndexType.VECTOR, analysis

            # 获取页数
            page_count = self._get_page_count(file_content)
            analysis.page_count = page_count

            # 短文档使用向量检索
            if page_count < self.PAGEINDEX_MIN_PAGES:
                analysis.recommended_index = IndexType.VECTOR
                analysis.pageindex_score = 0.0
                self.logger.info(f"[UPLOAD] Short document ({page_count} pages < {self.PAGEINDEX_MIN_PAGES}) -> Vector | File: {filename}")
                return IndexType.VECTOR, analysis

            # 分析文档结构
            text = self._extract_sample_text(file_content, max_pages=10)
            analysis.has_toc = self._detect_table_of_contents(text)
            analysis.has_chapters = self._detect_chapters(text)
            analysis.text_density = self._calculate_text_density(file_content, page_count)

            # 计算分数
            score = self._calculate_pageindex_score(analysis)
            analysis.pageindex_score = score

            # 记录详细分析
            self.logger.info(
                f"[UPLOAD] Document analysis | File: {filename} | "
                f"Pages: {page_count} | TOC: {analysis.has_toc} | "
                f"Chapters: {analysis.has_chapters} | "
                f"TextDensity: {analysis.text_density:.2f} | "
                f"Score: {score:.2f}"
            )

            if score >= 0.5:
                analysis.recommended_index = IndexType.PAGEINDEX
                self.logger.info(
                    f"[UPLOAD] Decision -> PageIndex | Score: {score:.2f} (>= 0.5) | File: {filename} | "
                    f"Reason: Structured document suitable for reasoning-based retrieval"
                )
                return IndexType.PAGEINDEX, analysis
            else:
                analysis.recommended_index = IndexType.VECTOR
                self.logger.info(
                    f"[UPLOAD] Decision -> Vector | Score: {score:.2f} (< 0.5) | File: {filename} | "
                    f"Reason: Document doesn't meet PageIndex criteria (need TOC/chapters or >20 pages)"
                )
                return IndexType.VECTOR, analysis

        except Exception as e:
            self.logger.error(f"[UPLOAD] Analysis failed: {str(e)} | File: {filename} | Fallback to Vector")
            analysis.recommended_index = IndexType.VECTOR
            return IndexType.VECTOR, analysis

    def _is_pdf(self, file_ext: str, content_type: str = None) -> bool:
        """检查是否为 PDF 文件"""
        if file_ext == ".pdf":
            return True
        if content_type and "pdf" in content_type.lower():
            return True
        return False

    def _get_page_count(self, file_content: bytes) -> int:
        """获取 PDF 页数"""
        try:
            import fitz
            doc = fitz.open(stream=file_content, filetype="pdf")
            count = doc.page_count
            doc.close()
            return count
        except Exception as e:
            self.logger.warning(f"获取页数失败: {str(e)}")
            return 0

    def _extract_sample_text(
        self, file_content: bytes, max_pages: int = 10
    ) -> str:
        """提取样本文本（前几页）"""
        try:
            import fitz
            doc = fitz.open(stream=file_content, filetype="pdf")
            text_parts = []
            for i in range(min(max_pages, doc.page_count)):
                page = doc[i]
                text_parts.append(page.get_text())
            doc.close()
            return "\n".join(text_parts)
        except Exception as e:
            self.logger.warning(f"提取文本失败: {str(e)}")
            return ""

    def _detect_table_of_contents(self, text: str) -> bool:
        """检测是否有目录"""
        text_lower = text.lower()
        for keyword in self.TOC_KEYWORDS:
            if keyword.lower() in text_lower:
                return True

        toc_patterns = [
            r"目录.*?\n.*?\.\.\..*?\d+",
            r"Contents.*?\n.*?\.\.\..*?\d+",
            r"\.{3,}\s*\d+$"
        ]
        for pattern in toc_patterns:
            if re.search(pattern, text, re.MULTILINE | re.IGNORECASE):
                return True

        return False

    def _detect_chapters(self, text: str) -> bool:
        """检测是否有章节结构"""
        lines = text.split("\n")
        chapter_count = 0

        for line in lines[:50]:
            line = line.strip()
            if not line:
                continue

            for pattern in self.CHAPTER_PATTERNS:
                if re.match(pattern, line, re.IGNORECASE):
                    chapter_count += 1
                    break

        return chapter_count >= 2

    def _calculate_text_density(
        self, file_content: bytes, page_count: int
    ) -> float:
        """计算文本密度（用于判断是否为扫描件或图像密集型）"""
        if page_count == 0:
            return 0.0

        try:
            import fitz
            doc = fitz.open(stream=file_content, filetype="pdf")

            total_chars = 0
            for i in range(min(10, doc.page_count)):
                page = doc[i]
                text = page.get_text()
                total_chars += len(text)

            doc.close()

            avg_chars_per_page = total_chars / min(10, page_count)

            if avg_chars_per_page > 1000:
                return 0.8
            elif avg_chars_per_page > 500:
                return 0.5
            elif avg_chars_per_page > 200:
                return 0.3
            else:
                return 0.1

        except Exception:
            return 0.5

    def _calculate_pageindex_score(self, analysis: DocumentAnalysis) -> float:
        """
        计算 PageIndex 适用性分数

        分数范围: 0.0 - 1.0
        >= 0.5: 推荐使用 PageIndex
        < 0.5: 推荐使用向量检索
        """
        score = 0.0

        page_count = analysis.page_count

        if page_count >= self.PAGEINDEX_VERY_LONG_DOC_PAGES:
            score += 0.35
        elif page_count >= self.PAGEINDEX_LONG_DOC_PAGES:
            score += 0.25
        elif page_count >= self.PAGEINDEX_MIN_PAGES:
            score += 0.15

        if analysis.has_toc:
            score += 0.30

        if analysis.has_chapters:
            score += 0.20

        if analysis.text_density >= 0.5:
            score += 0.15
        elif analysis.text_density >= 0.3:
            score += 0.10

        return min(score, 1.0)

    def get_recommended_index(self, analysis: DocumentAnalysis) -> str:
        """获取推荐的索引类型"""
        return analysis.recommended_index
