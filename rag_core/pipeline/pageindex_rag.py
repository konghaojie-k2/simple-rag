#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""PageIndex RAG 实现 - 基于推理的检索引擎"""

import os
import json
import sqlite3
import uuid
import time
import re
import hashlib
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from contextlib import contextmanager

from langchain_openai import ChatOpenAI
from langchain.schema import Document as LangchainDocument

from ..config.models import PageIndexConfig, RAGResponse, IndexType
from ..config.sqlite_config import SQLiteConfig
from ..utils.logger import rag_logger


class PageIndexRAG:
    """PageIndex RAG 实现 - 基于树状索引的推理检索"""

    def __init__(self, pageindex_config: PageIndexConfig, sqlite_config: SQLiteConfig):
        """
        初始化 PageIndex RAG

        Args:
            pageindex_config: PageIndex 配置
            sqlite_config: SQLite 配置
        """
        self.pageindex_config = pageindex_config
        self.sqlite_config = sqlite_config
        self.logger = rag_logger

        self.sqlite_config.ensure_directories()

        self._setup_proxy()

        self.chat_model = self._init_chat_model()

        self._create_tables()

        self.logger.info(f"PageIndex RAG 初始化完成 - 知识库: {sqlite_config.collection_name}")

    def _setup_proxy(self):
        """设置代理配置"""
        if os.environ.get("HTTP_PROXY"):
            pass
        if os.environ.get("HTTPS_PROXY"):
            pass

    def _init_chat_model(self) -> ChatOpenAI:
        """初始化聊天模型用于推理"""
        try:
            return ChatOpenAI(
                model=self.pageindex_config.model,
                openai_api_key=self.pageindex_config.openai_api_key,
                openai_api_base=self.pageindex_config.openai_base_url,
                temperature=0.1,
                max_tokens=4096,
                timeout=120
            )
        except Exception as e:
            self.logger.error(f"PageIndex 聊天模型初始化失败: {str(e)}")
            raise

    @contextmanager
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.sqlite_config.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _get_tree_table_name(self) -> str:
        """获取树存储表名"""
        return f"pageindex_trees_{self.sqlite_config.collection_name}"

    def _get_docs_table_name(self) -> str:
        """获取文档表名"""
        return f"pageindex_docs_{self.sqlite_config.collection_name}"

    def _create_tables(self):
        """创建 PageIndex 存储表"""
        tree_table = self._get_tree_table_name()
        docs_table = self._get_docs_table_name()

        with self._get_connection() as conn:
            cursor = conn.cursor()

            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {docs_table} (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    original_filename TEXT,
                    file_hash TEXT,
                    page_count INTEGER,
                    status TEXT DEFAULT 'pending',
                    tree_generated INTEGER DEFAULT 0,
                    collection_name TEXT,
                    created_at TEXT,
                    updated_at TEXT
                )
            """)

            cursor.execute(f"""
                CREATE TABLE IF NOT EXISTS {tree_table} (
                    id TEXT PRIMARY KEY,
                    doc_id TEXT NOT NULL,
                    node_id TEXT NOT NULL,
                    parent_id TEXT,
                    title TEXT,
                    start_page INTEGER,
                    end_page INTEGER,
                    text_content TEXT,
                    summary TEXT,
                    depth INTEGER DEFAULT 0,
                    collection_name TEXT,
                    created_at TEXT,
                    FOREIGN KEY (doc_id) REFERENCES {docs_table}(id)
                )
            """)

            conn.commit()
            self.logger.info(f"PageIndex 表创建完成: {docs_table}, {tree_table}")

    def process_document(self, file_content: bytes, filename: str) -> Optional[str]:
        """
        处理文档并生成 PageIndex 树

        Args:
            file_content: 文件内容
            filename: 文件名

        Returns:
            文档 ID 或 None
        """
        try:
            file_hash = hashlib.sha256(file_content).hexdigest()
            docs_table = self._get_docs_table_name()

            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"SELECT id FROM {docs_table} WHERE file_hash = ?", (file_hash,))
                existing = cursor.fetchone()
                if existing:
                    self.logger.info(f"文档已存在: {existing['id']}")
                    return existing["id"]

            page_count = self._get_pdf_page_count(file_content)
            doc_id = str(uuid.uuid4())

            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"""
                    INSERT INTO {docs_table} 
                    (id, filename, original_filename, file_hash, page_count, status, collection_name, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    doc_id, filename, filename, file_hash, page_count,
                    "processing", self.sqlite_config.collection_name,
                    datetime.now().isoformat(), datetime.now().isoformat()
                ))
                conn.commit()

            tree = self._generate_tree(file_content, filename)

            if tree:
                self._store_tree(doc_id, tree)

                with self._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(f"""
                        UPDATE {docs_table} 
                        SET status = 'completed', tree_generated = 1, updated_at = ?
                        WHERE id = ?
                    """, (datetime.now().isoformat(), doc_id))
                    conn.commit()

                self.logger.info(f"PageIndex 树生成完成: {doc_id}")
                return doc_id
            else:
                with self._get_connection() as conn:
                    cursor = conn.cursor()
                    cursor.execute(f"""
                        UPDATE {docs_table} SET status = 'failed', updated_at = ? WHERE id = ?
                    """, (datetime.now().isoformat(), doc_id))
                    conn.commit()
                return None

        except Exception as e:
            self.logger.error(f"处理文档失败: {str(e)}")
            return None

    def _get_pdf_page_count(self, file_content: bytes) -> int:
        """获取 PDF 页数"""
        try:
            import fitz
            doc = fitz.open(stream=file_content, filetype="pdf")
            count = doc.page_count
            doc.close()
            return count
        except Exception as e:
            self.logger.warning(f"获取 PDF 页数失败: {str(e)}")
            return 0

    def _extract_text_from_pdf(self, file_content: bytes) -> List[Dict[str, Any]]:
        """从 PDF 提取文本（按页）"""
        try:
            import fitz
            doc = fitz.open(stream=file_content, filetype="pdf")
            pages = []
            for page_num in range(doc.page_count):
                page = doc[page_num]
                text = page.get_text()
                pages.append({
                    "page_num": page_num + 1,
                    "text": text,
                    "char_count": len(text)
                })
            doc.close()
            return pages
        except Exception as e:
            self.logger.error(f"PDF 文本提取失败: {str(e)}")
            return []

    def _generate_tree(self, file_content: bytes, filename: str) -> Optional[List[Dict]]:
        """
        使用 LLM 生成文档树结构

        这是 PageIndex 的核心：将文档转换为层级树结构
        """
        try:
            pages = self._extract_text_from_pdf(file_content)
            if not pages:
                self.logger.error("无法提取 PDF 文本")
                return None

            full_text = "\n\n".join([
                f"[Page {p['page_num']}]\n{p['text']}"
                for p in pages
            ])

            max_chars = 50000
            if len(full_text) > max_chars:
                full_text = full_text[:max_chars] + "\n... [文档过长，已截断]"

            prompt = f"""请分析以下文档内容，生成一个层级结构索引（类似目录）。

文档名: {filename}
总页数: {len(pages)}

文档内容:
{full_text}

请输出一个 JSON 格式的层级结构，包含以下字段：
- title: 章节标题
- node_id: 节点ID（格式：0001, 0002, ...）
- start_page: 起始页码
- end_page: 结束页码
- summary: 该章节的简要摘要（1-2句话）
- nodes: 子节点列表（如果有）

要求：
1. 识别文档的主要章节和子章节
2. 为每个章节标注页码范围
3. 提供简洁的摘要
4. 层级不超过3层

只输出 JSON 数组，不要有其他文字：
"""

            response = self.chat_model.invoke(prompt)
            response_text = response.content

            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if json_match:
                tree = json.loads(json_match.group())
                self._assign_node_ids(tree)
                return tree
            else:
                self.logger.warning("LLM 未返回有效 JSON，使用默认结构")
                return self._create_default_tree(pages, filename)

        except Exception as e:
            self.logger.error(f"生成树结构失败: {str(e)}")
            return self._create_default_tree(
                self._extract_text_from_pdf(file_content), filename
            )

    def _create_default_tree(self, pages: List[Dict], filename: str) -> List[Dict]:
        """创建默认的文档树结构（按页分组）"""
        nodes = []
        pages_per_node = self.pageindex_config.max_pages_per_node

        for i in range(0, len(pages), pages_per_node):
            chunk_pages = pages[i:i + pages_per_node]
            start_page = chunk_pages[0]["page_num"]
            end_page = chunk_pages[-1]["page_num"]

            combined_text = "\n".join([p["text"] for p in chunk_pages])
            summary = combined_text[:300] + "..." if len(combined_text) > 300 else combined_text

            nodes.append({
                "title": f"Section {i // pages_per_node + 1} (Pages {start_page}-{end_page})",
                "node_id": f"{(i // pages_per_node + 1):04d}",
                "start_page": start_page,
                "end_page": end_page,
                "summary": summary,
                "text": combined_text[:2000],
                "nodes": []
            })

        return nodes

    def _assign_node_ids(self, tree: List[Dict], prefix: str = ""):
        """为树节点分配 ID"""
        for i, node in enumerate(tree):
            node_id = f"{prefix}{i + 1:02d}" if prefix else f"{i + 1:04d}"
            node["node_id"] = node_id
            if "nodes" in node and node["nodes"]:
                self._assign_node_ids(node["nodes"], node_id)

    def _store_tree(self, doc_id: str, tree: List[Dict]):
        """将树结构存储到数据库"""
        tree_table = self._get_tree_table_name()

        with self._get_connection() as conn:
            cursor = conn.cursor()
            self._store_nodes_recursive(cursor, tree_table, doc_id, tree)
            conn.commit()

    def _store_nodes_recursive(
        self, cursor, table: str, doc_id: str, nodes: List[Dict], 
        parent_id: str = None, depth: int = 0
    ):
        """递归存储树节点"""
        for node in nodes:
            node_uuid = str(uuid.uuid4())
            cursor.execute(f"""
                INSERT INTO {table}
                (id, doc_id, node_id, parent_id, title, start_page, end_page,
                 text_content, summary, depth, collection_name, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                node_uuid, doc_id, node.get("node_id", ""), parent_id,
                node.get("title", ""), node.get("start_page", 0),
                node.get("end_page", 0), node.get("text", "")[:5000],
                node.get("summary", ""), depth, self.sqlite_config.collection_name,
                datetime.now().isoformat()
            ))

            if "nodes" in node and node["nodes"]:
                self._store_nodes_recursive(
                    cursor, table, doc_id, node["nodes"], node_uuid, depth + 1
                )

    def query(self, question: str, top_k: int = 5) -> RAGResponse:
        """
        使用 PageIndex 树结构进行推理检索

        Args:
            question: 用户问题
            top_k: 返回的最大节点数

        Returns:
            RAG 响应
        """
        start_time = time.time()

        try:
            relevant_nodes = self._tree_search(question, top_k)

            if not relevant_nodes:
                return RAGResponse(
                    answer="未找到相关内容。",
                    query=question,
                    processing_time=time.time() - start_time
                )

            context = self._build_context(relevant_nodes)

            prompt = f"""基于以下文档内容回答用户问题。

上下文内容：
{context}

用户问题：{question}

请基于上下文提供准确、详细的回答。如果上下文中没有相关信息，请明确说明。

回答："""

            response = self.chat_model.invoke(prompt)
            answer = response.content

            sources = []
            for node in relevant_nodes:
                sources.append({
                    "content": node.get("summary", "")[:200],
                    "metadata": {
                        "title": node.get("title", ""),
                        "node_id": node.get("node_id", ""),
                        "pages": f"{node.get('start_page', 0)}-{node.get('end_page', 0)}",
                        "doc_id": node.get("doc_id", "")
                    }
                })

            return RAGResponse(
                answer=answer,
                sources=sources,
                query=question,
                processing_time=time.time() - start_time
            )

        except Exception as e:
            self.logger.error(f"PageIndex 查询失败: {str(e)}")
            return RAGResponse(
                answer=f"查询过程中发生错误: {str(e)}",
                query=question,
                processing_time=time.time() - start_time
            )

    def _tree_search(self, question: str, top_k: int = 5) -> List[Dict]:
        """
        树搜索：从根节点开始，使用 LLM 决定导航路径

        这是 PageIndex 的核心搜索算法
        """
        try:
            tree_table = self._get_tree_table_name()
            docs_table = self._get_docs_table_name()

            with self._get_connection() as conn:
                cursor = conn.cursor()

                cursor.execute(f"""
                    SELECT t.*, d.filename, d.original_filename
                    FROM {tree_table} t
                    JOIN {docs_table} d ON t.doc_id = d.id
                    WHERE t.collection_name = ? AND d.status = 'completed'
                    ORDER BY t.depth, t.start_page
                """, (self.sqlite_config.collection_name,))

                all_nodes = []
                for row in cursor.fetchall():
                    all_nodes.append({
                        "id": row["id"],
                        "doc_id": row["doc_id"],
                        "node_id": row["node_id"],
                        "parent_id": row["parent_id"],
                        "title": row["title"],
                        "start_page": row["start_page"],
                        "end_page": row["end_page"],
                        "text": row["text_content"] or "",
                        "summary": row["summary"] or "",
                        "depth": row["depth"],
                        "filename": row["filename"]
                    })

            if not all_nodes:
                return []

            root_nodes = [n for n in all_nodes if n["depth"] == 0]

            relevant_nodes = self._llm_tree_navigate(question, root_nodes, all_nodes, top_k)

            return relevant_nodes

        except Exception as e:
            self.logger.error(f"树搜索失败: {str(e)}")
            return []

    def _llm_tree_navigate(
        self, question: str, current_level: List[Dict], 
        all_nodes: List[Dict], top_k: int
    ) -> List[Dict]:
        """使用 LLM 在树中导航找到最相关节点"""

        if not current_level:
            return []

        titles_text = "\n".join([
            f"{i+1}. [{n['node_id']}] {n['title']} (Pages {n['start_page']}-{n['end_page']})"
            f"{': ' + n['summary'][:100] if n.get('summary') else ''}"
            for i, n in enumerate(current_level[:20])
        ])

        prompt = f"""用户问题: {question}

以下是文档的章节列表，请选择与问题最相关的章节（可以选择多个，按相关性排序）：

{titles_text}

请返回最相关的章节编号（1-{min(len(current_level), 20)}），用逗号分隔。只返回数字，不要有其他内容。
例如：1,3,5
"""

        try:
            response = self.chat_model.invoke(prompt)
            response_text = response.content.strip()

            numbers = re.findall(r'\d+', response_text)
            selected_indices = [int(n) - 1 for n in numbers if 0 < int(n) <= len(current_level)]

            if not selected_indices:
                selected_indices = [0]

        except Exception:
            selected_indices = [0]

        relevant_nodes = []

        for idx in selected_indices[:top_k]:
            if idx < len(current_level):
                node = current_level[idx]

                children = [n for n in all_nodes if n["parent_id"] == node["id"]]

                if children:
                    child_results = self._llm_tree_navigate(question, children, all_nodes, max(1, top_k - len(relevant_nodes)))
                    relevant_nodes.extend(child_results)
                else:
                    relevant_nodes.append(node)

        return relevant_nodes[:top_k]

    def _build_context(self, nodes: List[Dict]) -> str:
        """构建上下文字符串"""
        context_parts = []
        for node in nodes:
            context_parts.append(
                f"【{node.get('title', 'Unknown')}】\n"
                f"位置: Pages {node.get('start_page', 0)}-{node.get('end_page', 0)}\n"
                f"内容: {node.get('text', '') or node.get('summary', '')}\n"
            )
        return "\n---\n".join(context_parts)

    def get_document_count(self) -> int:
        """获取已处理的文档数量"""
        docs_table = self._get_docs_table_name()
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(
                    f"SELECT COUNT(*) FROM {docs_table} WHERE status = 'completed'"
                )
                return cursor.fetchone()[0]
        except Exception:
            return 0

    def get_documents(self) -> List[Dict]:
        """获取所有文档信息"""
        docs_table = self._get_docs_table_name()
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"""
                    SELECT * FROM {docs_table} 
                    WHERE collection_name = ?
                    ORDER BY created_at DESC
                """, (self.sqlite_config.collection_name,))

                results = []
                for row in cursor.fetchall():
                    results.append({
                        "id": row["id"],
                        "filename": row["filename"],
                        "original_filename": row["original_filename"],
                        "page_count": row["page_count"],
                        "status": row["status"],
                        "tree_generated": row["tree_generated"],
                        "created_at": row["created_at"]
                    })
                return results
        except Exception:
            return []

    def delete_document(self, doc_id: str) -> bool:
        """删除文档及其树结构"""
        docs_table = self._get_docs_table_name()
        tree_table = self._get_tree_table_name()

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"DELETE FROM {tree_table} WHERE doc_id = ?", (doc_id,))
                cursor.execute(f"DELETE FROM {docs_table} WHERE id = ?", (doc_id,))
                conn.commit()

            self.logger.info(f"PageIndex 文档已删除: {doc_id}")
            return True
        except Exception as e:
            self.logger.error(f"删除文档失败: {str(e)}")
            return False

    def clear_all(self) -> bool:
        """清空所有 PageIndex 数据"""
        docs_table = self._get_docs_table_name()
        tree_table = self._get_tree_table_name()

        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute(f"DELETE FROM {tree_table}")
                cursor.execute(f"DELETE FROM {docs_table}")
                conn.commit()

            self.logger.info(f"PageIndex 知识库已清空: {self.sqlite_config.collection_name}")
            return True
        except Exception as e:
            self.logger.error(f"清空失败: {str(e)}")
            return False
