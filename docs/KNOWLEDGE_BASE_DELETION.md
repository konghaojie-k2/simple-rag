# 知识库删除接口 - 数据库组织匹配说明

## API 接口

### 1. 删除整个知识库
```
DELETE /api/v1/knowledge-bases/{kb_name}
```

### 2. 清空知识库内容（保留知识库）
```
DELETE /api/v1/knowledge-bases/{kb_name}/clear
```

### 3. 删除知识库中的单个文件
```
DELETE /api/v1/knowledge-bases/{kb_name}/files/{file_id}
```

---

## 新数据库组织结构

每个知识库使用独立的表前缀，实现完全的数据隔离：

### 表命名规则
| 表类型 | 命名格式 | 示例 (kb_name="default") |
|--------|----------|------------------------|
| 知识库元数据 | `kb_{kb_name}` | `kb_default` |
| 文件表 | `files_{kb_name}` | `files_default` |
| 文档元数据 | `metadata_{kb_name}` | `metadata_default` |
| 向量表（主表） | `vec_{kb_name}` | `vec_default` |
| 向量子表（SQLite-vec） | `vec_{kb_name}_*` | `vec_default_vec`, `vec_default_vec_chunks`, 等 |

---

## 删除操作覆盖范围

### clear_knowledge_base(kb_name) 方法

**清理内容**：
1. ✅ 向量表主表：`DELETE FROM vec_{kb_name}`
2. ✅ 向量子表：删除所有 `vec_{kb_name}_*` 子表
3. ✅ 元数据表：`DELETE FROM metadata_{kb_name}`
4. ✅ 文件表：`DELETE FROM files_{kb_name}`
5. ✅ 知识库记录：`DELETE FROM kb_{kb_name}`
6. ✅ 自增序列：重置 `sqlite_sequence`
7. ✅ **物理文件**：删除 `files/{kb_name}/*` 下的所有文件

**代码位置**：`rag_core/pipeline/sqlite_rag.py:978-1038`

---

## SQLite-vec 子表说明

SQLite-vec 在创建向量表时会自动创建以下子表：
- `vec_{kb_name}_vec` - 向量数据
- `vec_{kb_name}_vec_chunks` - 向量分块
- `vec_{kb_name}_vec_rowids` - 行ID映射
- `vec_{kb_name}_vec_info` - 元信息
- `vec_{kb_name}_vec_vector_chunks00` - 大向量分块

清理代码会尝试删除这些子表（如果存在），避免孤立表。

---

## 物理文件清理

### 文件存储路径
```
files/
└── {kb_name}/          # 按知识库分类
    └── {hash[:2]}/     # 哈希前两位
        └── {hash[2:]}  # 剩余哈希值
```

### 清理逻辑
1. 查询数据库获取所有 `storage_path`
2. 逐个删除物理文件
3. 记录删除数量和失败情况

---

## 与旧架构的对比

| 项目 | 旧架构 (Supabase) | 新架构 (SQLite + sqlite-vec) |
|------|------------------|------------------------------|
| 表隔离 | 单个表 + collection_id 列 | 每个知识库独立表 |
| 向量存储 | Supabase Vector | SQLite-vec 扩展 |
| 文件存储 | Supabase Storage | 本地文件系统 |
| 清理复杂度 | 简单 (单表 DELETE) | 复杂 (多表 + 物理文件) |

---

## 注意事项

1. **并发安全**：删除操作在事务中执行，确保原子性
2. **缓存清理**：API服务器会从 `rag_instances_cache` 中移除已删除的知识库实例
3. **级联删除**：删除知识库会自动删除所有关联的文件和分块
4. **物理文件**：删除操作会同时清理磁盘上的物理文件
