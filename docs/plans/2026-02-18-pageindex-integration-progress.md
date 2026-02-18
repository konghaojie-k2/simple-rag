# PageIndex 集成项目 - 进度报告与后续计划

> 创建日期: 2026-02-18  
> 分支: feature/pageindex-integration  
> 状态: 核心功能已完成，待进一步测试优化

---

## 已完成功能

### 1. 后端核心实现

#### 1.1 PageIndex RAG 引擎
文件: rag_core/pipeline/pageindex_rag.py

- PDF 文档处理
- LLM 驱动的树结构生成
- 树搜索导航算法
- 推理式检索实现

#### 1.2 智能路由系统
文件:
- rag_core/router/upload_router.py
- rag_core/router/query_router.py

上传路由:
- 自动检测文档类型（PDF/非PDF）
- 分析文档结构（页数、目录、章节）
- 计算 PageIndex 适用性分数
- 自动选择索引方式

查询路由:
- 查询复杂度分析（简单/复杂/混合）
- 模式匹配（对比、趋势、章节导航等）
- 自动选择检索引擎
- 并行查询 + 结果融合

#### 1.3 API 集成
文件: api_server/main.py

- 智能文件上传处理
- 智能查询路由
- 知识库 CRUD 操作
- 详细的日志记录

### 2. 前端适配

文件:
- frontend/src/pages/upload.js
- frontend/src/pages/query.js
- frontend/src/services/api.js

- URL 参数解析
- 知识库选择器同步
- 错误处理增强

### 3. 配置与文档

新增文件:
- STARTUP_GUIDE.md - 启动指南
- start_server.py - Python 启动脚本
- start_server.bat - Windows 启动脚本
- tests/test_pageindex.py - 集成测试

---

## 当前存在的问题

### 1. 效果验证不足
- PageIndex 树结构生成质量未充分测试
- 复杂查询的检索精度待验证
- 与纯向量检索的对比测试缺失

### 2. 性能问题
- PageIndex 文档处理速度较慢（需要多次 LLM 调用）
- 大文档的树生成可能超时
- 并行查询时资源竞争

### 3. 用户体验细节
- 文件处理进度显示不够详细
- 查询结果没有显示使用的引擎信息（虽然后端有日志）
- 上传/查询后的知识库状态刷新不及时

### 4. 边界情况处理
- 扫描版 PDF 的处理
- 非标准 PDF 格式的错误处理
- PageIndex API Key 失效时的降级策略

---

## 待优化任务清单

### 高优先级

#### Task 1: 完善查询日志到前端
目标: 让用户能看到查询使用了哪种引擎

文件:
- 修改: api_server/main.py
- 修改: frontend/src/components/query/ChatInterface.js
- 修改: frontend/src/pages/query.js

实现:
1. API 返回中添加 engine_used 和 routing_info
2. 前端显示查询方式标签（向量检索 / PageIndex 推理）
3. 可选：显示匹配的模式和复杂度分数

#### Task 2: 上传进度增强
目标: 显示正在使用的索引方式

文件:
- 修改: frontend/src/components/upload/DropzoneUpload.js
- 修改: api_server/main.py（任务进度更新）

实现:
1. 进度条添加当前阶段标签
2. 显示分析结果（"检测到结构化文档，使用 PageIndex..."）

#### Task 3: PageIndex 失败降级优化
目标: 确保 PageIndex 失败时能无缝切换到向量检索

文件:
- 修改: rag_core/pipeline/pageindex_rag.py
- 修改: rag_core/router/upload_router.py

实现:
1. 添加超时处理
2. 捕获特定错误并标记降级
3. 记录降级原因

### 中优先级

#### Task 4: 效果对比测试
目标: 验证 PageIndex 相比纯向量检索的优势

文件:
- 创建: tests/benchmark_pageindex.py

测试场景:
1. 长文档（>50页）的章节定位查询
2. 跨章节对比查询
3. 时序趋势分析查询
4. 对比纯向量检索的准确率和召回率

#### Task 5: 参数可配置化
目标: 让阈值参数可通过环境变量配置

文件:
- 修改: rag_core/router/upload_router.py
- 修改: .env.example

配置项:
- PAGEINDEX_MIN_PAGES (默认: 10)
- PAGEINDEX_SCORE_THRESHOLD (默认: 0.5)
- PAGEINDEX_MAX_PAGES_PER_NODE (默认: 10)

#### Task 6: 扫描版 PDF 检测
目标: 自动识别扫描版 PDF 并跳过 PageIndex

文件:
- 修改: rag_core/router/upload_router.py

实现:
1. 检测文本密度极低的情况
2. 返回明确的错误提示

### 低优先级

#### Task 7: 前端增强显示
- 知识库卡片显示索引类型统计（Vector / PageIndex 文档数）
- 文件列表显示索引进度/状态

#### Task 8: 缓存优化
- 缓存已分析的文档结构
- 避免重复 LLM 调用

#### Task 9: 文档完善
- 添加架构图
- 添加性能基准测试报告
- 添加故障排除指南

---

## 已知限制

1. PageIndex 仅支持 PDF - 其他格式自动使用向量检索
2. 需要 OpenAI API Key - 用于树结构生成
3. 中文支持待验证 - 树结构生成的章节识别可能不准确
4. 长文档处理慢 - 50页以上文档可能需要 30-60 秒

---

## 回滚方案

如需禁用 PageIndex：

在 .env 中设置:
PAGEINDEX_ENABLED=false

系统会自动回退到纯向量检索模式。

---

## 后续建议

1. 收集用户反馈 - 了解哪些查询场景下 PageIndex 效果更好
2. A/B 测试 - 对比启用/禁用 PageIndex 的用户满意度
3. 混合策略优化 - 根据实际数据调整路由策略
4. 成本监控 - PageIndex 使用 GPT-4o，需要监控 API 调用成本

---

## 代码提交建议

当前分支已修改以下文件:

modified:
- api_server/main.py
- pyproject.toml
- rag_core/__init__.py
- rag_core/config/models.py

new file:
- rag_core/pipeline/pageindex_rag.py
- rag_core/router/__init__.py
- rag_core/router/upload_router.py
- rag_core/router/query_router.py
- tests/test_pageindex.py
- STARTUP_GUIDE.md
- start_server.py
- start_server.bat

frontend modified:
- src/pages/upload.js
- src/pages/query.js
- src/services/api.js

建议提交信息:
git add -A
git commit -m "feat: integrate PageIndex dual-engine RAG system

- Add PageIndex reasoning-based retrieval engine
- Implement smart upload routing (auto-select vector/pageindex)
- Implement smart query routing (complexity-based engine selection)
- Add detailed logging for routing decisions
- Frontend: Fix knowledge base selector from URL params
- Add startup scripts and documentation

Closes #pageindex-integration"

