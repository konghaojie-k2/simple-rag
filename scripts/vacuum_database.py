#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库压缩脚本
使用 VACUUM 命令压缩数据库文件，减小文件大小
"""

import sqlite3
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data/db/vector_store.db"

print("=" * 50)
print("数据库压缩脚本")
print("=" * 50)
print(f"数据库路径: {DB_PATH}")

if not DB_PATH.exists():
    print(f"\n[错误] 数据库文件不存在: {DB_PATH}")
    exit(1)

# 获取压缩前的文件大小
before_size = DB_PATH.stat().st_size
print(f"\n压缩前文件大小: {before_size:,} 字节 ({before_size / 1024 / 1024:.2f} MB)")

# 连接数据库并执行 VACUUM
print("\n正在压缩数据库...")
conn = sqlite3.connect(DB_PATH)
cursor = conn.cursor()

try:
    cursor.execute("VACUUM")
    conn.close()

    # 获取压缩后的文件大小
    after_size = DB_PATH.stat().st_size
    saved_bytes = before_size - after_size
    saved_percent = (saved_bytes / before_size) * 100

    print("\n" + "=" * 50)
    print("压缩完成!")
    print("=" * 50)
    print(f"压缩后文件大小: {after_size:,} 字节 ({after_size / 1024 / 1024:.2f} MB)")
    print(f"节省空间: {saved_bytes:,} 字节 ({saved_percent:.1f}%)")

except Exception as e:
    print(f"\n[错误] 压缩失败: {e}")
    exit(1)
