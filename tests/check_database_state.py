#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查数据库状态的脚本
"""

import os
import sys
import sqlite3
from pathlib import Path

# 添加项目根目录到 Python 路径
PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

def check_database():
    """检查 SQLite 数据库状态"""
    db_path = PROJECT_ROOT / "data" / "db" / "vector_store.db"

    if not db_path.exists():
        print(f"数据库文件不存在: {db_path}")
        return

    print(f"数据库路径: {db_path}")

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # 获取所有表名
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()

        print(f"\n数据库中的表:")
        for table in tables:
            table_name = table[0]
            print(f"  - {table_name}")

            # 获取表的行数
            try:
                cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
                count = cursor.fetchone()[0]
                print(f"    行数: {count}")

                # 获取表结构
                cursor.execute(f"PRAGMA table_info({table_name})")
                columns = cursor.fetchall()
                print(f"    列:")
                for col in columns:
                    print(f"      - {col[1]} ({col[2]})")

                # 如果是文档相关表，显示一些示例数据
                if "doc" in table_name.lower() or "chunk" in table_name.lower():
                    try:
                        cursor.execute(f"SELECT * FROM {table_name} LIMIT 3")
                        rows = cursor.fetchall()
                        if rows:
                            print(f"    示例数据:")
                            for i, row in enumerate(rows, 1):
                                print(f"      {i}. {row[:3]}")  # 只显示前3列
                    except Exception as e:
                        print(f"    无法获取示例数据: {e}")

            except Exception as e:
                print(f"    无法获取表信息: {e}")

            print()

        conn.close()
        return True

    except Exception as e:
        print(f"检查数据库失败: {e}")
        return False


def check_collection_data():
    """检查特定集合的数据"""
    db_path = PROJECT_ROOT / "data" / "db" / "vector_store.db"

    if not db_path.exists():
        return

    try:
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        # 检查 default 集合
        collection_name = "default"

        # 检查 vec_docs 表
        try:
            cursor.execute(f"SELECT COUNT(*) FROM vec_docs WHERE collection_name = ?", (collection_name,))
            doc_count = cursor.fetchone()[0]
            print(f"'{collection_name}' 集合的文档数: {doc_count}")

            if doc_count > 0:
                cursor.execute(f"""
                    SELECT id, filename, chunk_count, created_at
                    FROM vec_docs
                    WHERE collection_name = ?
                    LIMIT 5
                """, (collection_name,))
                docs = cursor.fetchall()
                print(f"最近的文档:")
                for doc in docs:
                    print(f"  - ID: {doc[0]}, 文件名: {doc[1]}, 分块数: {doc[2]}, 创建时间: {doc[3]}")
        except Exception as e:
            print(f"无法检查文档数据: {e}")

        # 检查向量表
        try:
            # 尝试不同的向量表名称
            possible_tables = ["vec_default_chunks", "vss_default_chunks", "default_chunks"]
            for table in possible_tables:
                try:
                    cursor.execute(f"SELECT COUNT(*) FROM {table}")
                    vector_count = cursor.fetchone()[0]
                    print(f"向量表 '{table}' 的记录数: {vector_count}")
                    break
                except:
                    continue
        except Exception as e:
            print(f"无法检查向量数据: {e}")

        conn.close()

    except Exception as e:
        print(f"检查集合数据失败: {e}")


if __name__ == "__main__":
    print("检查数据库状态")
    print("="*60)
    check_database()
    print("\n检查集合数据")
    print("="*60)
    check_collection_data()
