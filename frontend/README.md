#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# RAG 知识管理系统 - 前端UI设计系统

## 概述

这是一个基于 Next.js 14 + Material-UI v5 的现代化RAG知识管理系统前端界面。

## 技术栈

- **框架**: Next.js 14
- **UI库**: Material-UI v5
- **样式**: Emotion (CSS-in-JS)
- **状态管理**: React Hooks
- **HTTP客户端**: Axios
- **字体**: Inter + Roboto + JetBrains Mono

## 设计系统

### 色彩方案

#### 主色调
- **Primary**: #3B82F6 (深岩蓝)
- **Secondary**: #8B5CF6 (紫罗兰)
- **Accent**: #F59E0B (琥珀金)

#### 状态色
- **Success**: #10B981 (翡翠绿)
- **Error**: #EF4444 (红色)
- **Warning**: #F59E0B (橙色)
- **Info**: #06B6D4 (青色)

#### 背景色 (深色主题)
- **Default**: #0A0E17 (深岩黑)
- **Paper**: #111827 (深灰)
- **Elevated**: #1F2937 (抬高层)

### 字体系统

| 用途 | 字体 | 字重 |
|------|------|------|
| 标题 | Inter | 600/700 |
| 正文 | Roboto | 300/400/500 |
| 代码 | JetBrains Mono | 400/500 |

### 间距系统

- Mobile: 8px 基准
- Tablet: 12px 基准
- Desktop: 16px 基准

### 形状系统

- 小圆角: 8px
- 标准圆角: 12px
- 大圆角: 16px

## 组件结构

```
frontend/src/
├── components/
│   ├── icons/
│   │   └── CustomIcons.js          # 自定义图标组件
│   ├── knowledge-base/
│   │   └── KnowledgeBaseCard.js     # 知识库卡片
│   ├── layout/
│   │   ├── AppHeader.js             # 顶部栏
│   │   ├── Sidebar.js               # 侧边栏导航
│   │   └── MainLayout.js            # 主布局
│   ├── query/
│   │   └── ChatInterface.js         # 聊天查询界面
│   └── upload/
│       └── DropzoneUpload.js        # 拖拽上传组件
├── pages/
│   └── dashboard.js                 # 仪表盘页面
├── services/
│   └── api.js                       # API服务
├── styles/
│   └── globals.css                  # 全局样式
└── theme/
    └── index.js                     # 主题配置
```

## 主要功能

### 1. 仪表盘
- 知识库统计概览
- 知识库卡片展示
- 创建/删除知识库
- 实时数据更新

### 2. 文件上传
- 拖拽上传支持
- 多文件并发上传
- 实时进度显示
- 文件类型验证

### 3. 智能查询
- 对话式问答界面
- Markdown响应渲染
- 来源引用展示
- 消息历史记录

### 4. 文档管理
- 文档列表展示
- 分块状态监控
- 批量操作支持

## 安装和运行

```bash
# 进入前端目录
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev

# 构建生产版本
npm run build

# 启动生产服务器
npm run start
```

## 环境变量

创建 `.env.local` 文件：

```bash
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

## API集成

前端通过以下API端点与后端通信：

| 方法 | 端点 | 功能 |
|------|------|------|
| GET | /knowledge-bases | 获取所有知识库 |
| POST | /knowledge-bases | 创建知识库 |
| DELETE | /knowledge-bases/{name} | 删除知识库 |
| POST | /knowledge-bases/{kb}/files/upload | 上传文件 |
| POST | /knowledge-bases/{kb}/chunks/upload | 处理文件 |
| POST | /knowledge-bases/{kb}/query | 语义查询 |

## 设计特点

### 1. 深色主题优先
- 采用深色背景降低视觉疲劳
- 高对比度确保可读性
- 精心调配的色彩系统

### 2. 动画和过渡
- 流畅的页面切换动画
- 悬停状态反馈
- 加载状态指示

### 3. 响应式设计
- 移动端优先
- 平板和桌面优化
- 自适应布局

### 4. 可访问性
- 键盘导航支持
- 焦点可见性
- 语义化HTML

## 浏览器支持

- Chrome (最新版)
- Firefox (最新版)
- Safari (最新版)
- Edge (最新版)

## 性能优化

- 代码分割
- 图片优化
- 懒加载
- 缓存策略

## 未来扩展

- [ ] 国际化支持
- [ ] 主题切换
- [ ] 离线支持 (PWA)
- [ ] 实时通知
- [ ] 数据可视化图表
