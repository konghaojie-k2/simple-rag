#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库重置脚本
清空所有知识库的数据，通过删除数据库文件并重建的方式
"""

import os
from pathlib import Path

# 项目根目录
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "data/db/vector_store.db"

print("=" * 50)
print("数据库重置脚本")
print("=" * 50)
print(f"数据库路径: {DB_PATH}")

if not DB_PATH.exists():
    print(f"\n[提示] 数据库文件不存在: {DB_PATH}")
    print("系统将在首次使用时自动创建数据库")
    exit(0)

# 获取当前文件大小
file_size = DB_PATH.stat().st_size
print(f"\n当前数据库文件大小: {file_size:,} 字节 ({file_size / 1024 / 1024:.2f} MB)")

# 确认操作
print("\n" + "=" * 50)
print("警告: 此操作将删除整个数据库文件！")
print("       所有知识库、文件和分块数据将被永久删除！")
print("=" * 50)
confirm = input("\n确认删除数据库? (输入 'yes' 继续): ")

if confirm.lower() != 'yes':
    print("\n操作已取消")
    exit(0)

# 删除数据库文件
print("\n正在删除数据库文件...")
try:
    os.remove(DB_PATH)
    print("  [OK] 数据库文件已删除")

    # 检查是否还有其他临时数据库文件
    db_dir = DB_PATH.parent
    other_files = list(db_dir.glob("*.db"))
    if other_files:
        print(f"\n发现其他数据库文件:")
        for f in other_files:
            size = f.stat().st_size
            print(f"  - {f.name}: {size:,} 字节")

        clean_other = input("\n是否同时删除其他数据库文件? (y/n): ")
        if clean_other.lower() == 'y':
            for f in other_files:
                os.remove(f)
                print(f"  [OK] 已删除: {f.name}")

except Exception as e:
    print(f"\n[错误] 删除失败: {e}")
    exit(1)

print("\n" + "=" * 50)
print("重置完成!")
print("=" * 50)
print("\n系统将在下次启动时自动创建新的数据库文件")
print("\n如需重新导入数据，请:")
print("  1. 启动 API 服务器: uv run api_server/main.py")
print("  2. 通过前端或 API 上传文件")
