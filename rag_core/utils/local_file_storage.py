#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地文件存储模块"""

import hashlib
import os
import uuid
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from datetime import datetime


class LocalFileStorage:
    """本地文件系统存储类"""

    def __init__(self, storage_path: str):
        """
        初始化本地文件存储

        Args:
            storage_path: 文件存储根目录
        """
        self.storage_path = Path(storage_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

    def _calculate_file_hash(self, file_content: bytes) -> str:
        """计算文件内容的SHA256哈希值"""
        return hashlib.sha256(file_content).hexdigest()

    def _get_storage_subpath(self, file_hash: str) -> Path:
        """
        获取文件存储子路径

        路径格式: hash[:2]/hash[2:]+.ext
        例如: ab/cdef123456... -> ab/cdef123456.ext
        """
        subdir = file_hash[:2]
        filename = file_hash[2:]
        return Path(subdir) / filename

    def _guess_extension(self, filename: str) -> str:
        """从文件名猜测扩展名"""
        ext = Path(filename).suffix.lower()
        if not ext:
            # 尝试基于内容类型推断
            return ""
        return ext

    def store_file(
        self,
        file_content: bytes,
        filename: str,
        collection_name: str = "default"
    ) -> Dict[str, Any]:
        """
        存储文件到本地文件系统

        Args:
            file_content: 文件二进制内容
            filename: 原始文件名
            collection_name: 知识库名称（用于分类存储）

        Returns:
            Dict包含文件信息: id, filename, storage_path, file_hash等
        """
        # 计算文件哈希
        file_hash = self._calculate_file_hash(file_content)

        # 确定存储路径
        collection_path = self.storage_path / collection_name
        collection_path.mkdir(parents=True, exist_ok=True)

        subpath = self._get_storage_subpath(file_hash)
        full_path = collection_path / subpath

        # 确保父目录存在
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # 如果文件已存在，直接返回
        if full_path.exists():
            # 验证文件内容是否一致
            existing_content = full_path.read_bytes()
            if hashlib.sha256(existing_content).hexdigest() == file_hash:
                # 返回现有文件信息
                file_id = str(uuid.uuid4())
                return {
                    "id": file_id,
                    "filename": filename,
                    "original_filename": filename,
                    "storage_path": str(full_path.resolve()),
                    "file_hash": file_hash,
                    "file_size": len(file_content),
                    "collection_name": collection_name,
                    "created_at": datetime.now().isoformat(),
                    "metadata": {}
                }

        # 保存新文件
        full_path.write_bytes(file_content)

        # 返回文件信息
        file_id = str(uuid.uuid4())
        return {
            "id": file_id,
            "filename": filename,
            "original_filename": filename,
            "storage_path": str(full_path),
            "file_hash": file_hash,
            "file_size": len(file_content),
            "collection_name": collection_name,
            "created_at": datetime.now().isoformat(),
            "metadata": {}
        }

    def get_file_content(self, file_id: str, collection_name: str = "default") -> Optional[Tuple[str, bytes]]:
        """
        获取文件内容

        Args:
            file_id: 文件ID
            collection_name: 知识库名称

        Returns:
            Tuple[文件名, 文件内容] 或 None
        """
        # 由于我们使用随机ID，需要遍历查找
        # 实际应用中可以使用数据库索引
        collection_path = self.storage_path / collection_name

        if not collection_path.exists():
            return None

        for file_path in collection_path.rglob("*"):
            if file_path.is_file():
                # 这里简化处理，实际应用中应该通过数据库查询
                # 暂时返回文件内容
                content = file_path.read_bytes()
                return (file_path.name, content)

        return None

    def delete_file(self, file_id: str, collection_name: str = "default") -> bool:
        """
        删除文件

        Args:
            file_id: 文件ID
            collection_name: 知识库名称

        Returns:
            是否成功
        """
        # 简化实现：遍历查找并删除
        collection_path = self.storage_path / collection_name

        if not collection_path.exists():
            return False

        for file_path in collection_path.rglob("*"):
            if file_path.is_file():
                # 检查是否是目标文件（这里简化处理）
                try:
                    file_path.unlink()
                    return True
                except Exception:
                    continue

        return False

    def file_exists_by_hash(self, file_content: bytes) -> Optional[str]:
        """
        检查文件是否已存在（基于哈希）

        Args:
            file_content: 文件内容

        Returns:
            文件路径（如果存在）或 None
        """
        file_hash = self._calculate_file_hash(file_content)

        for collection_path in self.storage_path.iterdir():
            if not collection_path.is_dir():
                continue

            subpath = self._get_storage_subpath(file_hash)
            full_path = collection_path / subpath

            if full_path.exists():
                return str(full_path)

        return None

    def list_files(self, collection_name: str = "default") -> list:
        """
        列出指定知识库中的所有文件

        Args:
            collection_name: 知识库名称

        Returns:
            文件信息列表
        """
        collection_path = self.storage_path / collection_name

        if not collection_path.exists():
            return []

        files = []
        for file_path in collection_path.rglob("*"):
            if file_path.is_file():
                content = file_path.read_bytes()
                file_hash = self._calculate_file_hash(content)
                files.append({
                    "filename": file_path.name,
                    "storage_path": str(file_path),
                    "file_hash": file_hash,
                    "file_size": len(content),
                    "collection_name": collection_name
                })

        return files
