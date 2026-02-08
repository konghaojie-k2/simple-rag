#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SQLite配置"""

from pathlib import Path
from pydantic import BaseModel

# 获取项目根目录
PROJECT_ROOT = Path(__file__).resolve().parents[2]


class SQLiteConfig(BaseModel):
    """SQLite数据库配置"""

    # SQLite数据库路径
    db_path: str = "./data/db/vector_store.db"

    # 文件存储路径（用户上传的文件）
    file_storage_path: str = "./files"

    # 向量存储配置
    collection_name: str = "default"

    # 知识库名称
    knowledge_base_name: str = "default"

    @classmethod
    def from_env(cls, env_dict: dict) -> "SQLiteConfig":
        """从环境变量创建配置"""
        db_path = env_dict.get("SQLITE_DB_PATH", "./data/db/vector_store.db")
        file_storage_path = env_dict.get("FILE_STORAGE_PATH", "./files")

        # 确保路径是相对于项目根目录的绝对路径
        if not Path(db_path).is_absolute():
            db_path = str((PROJECT_ROOT / db_path).resolve())
        if not Path(file_storage_path).is_absolute():
            file_storage_path = str((PROJECT_ROOT / file_storage_path).resolve())

        return cls(
            db_path=db_path,
            file_storage_path=file_storage_path,
            collection_name=env_dict.get("SQLITE_COLLECTION_NAME", "default"),
            knowledge_base_name=env_dict.get("SQLITE_KNOWLEDGE_BASE_NAME", "default")
        )

    @property
    def sqlite_url(self) -> str:
        """获取SQLite连接URL"""
        return f"sqlite:///{self.db_path}"

    def ensure_directories(self):
        """确保必要的目录存在"""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.file_storage_path).mkdir(parents=True, exist_ok=True)
