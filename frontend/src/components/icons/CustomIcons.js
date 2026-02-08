/**
 * 自定义图标组件
 * 提供RAG系统特定的图标
 */

import { createSvgIcon } from '@mui/material/utils';

// 数据库图标
export const DatabaseIcon = createSvgIcon(
  <path d="M12 2C6.48 2 2 4.02 2 6.5S6.48 11 12 11s10-2.02 10-4.5S17.52 2 12 2zm0 13c-5.52 0-10-2.02-10-4.5V14c0 2.48 4.48 4.5 10 4.5s10-2.02 10-4.5v-3.5c0 2.48-4.48 4.5-10 4.5zm0 7c-5.52 0-10-2.02-10-4.5V21c0 2.48 4.48 4.5 10 4.5s10-2.02 10-4.5v-3.5c0 2.48-4.48 4.5-10 4.5z" />,
  'Database'
);

// 神经网络图标
export const NeuralNetworkIcon = createSvgIcon(
  <g>
    <circle cx="12" cy="12" r="2" />
    <circle cx="6" cy="6" r="1.5" />
    <circle cx="18" cy="6" r="1.5" />
    <circle cx="6" cy="18" r="1.5" />
    <circle cx="18" cy="18" r="1.5" />
    <path d="M7.5 7L10.5 10M16.5 7L13.5 10M7.5 17L10.5 14M16.5 17L13.5 14" />
  </g>,
  'NeuralNetwork'
);

// 文档向量图标
export const VectorDocumentIcon = createSvgIcon(
  <g>
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <path d="M14 2v6h6M16 13H8M16 17H8M10 9H8" stroke="currentColor" strokeWidth="1" fill="none" />
  </g>,
  'VectorDocument'
);

// 知识图谱图标
export const KnowledgeGraphIcon = createSvgIcon(
  <g>
    <circle cx="12" cy="6" r="2" />
    <circle cx="6" cy="14" r="2" />
    <circle cx="18" cy="14" r="2" />
    <circle cx="10" cy="20" r="2" />
    <circle cx="14" cy="20" r="2" />
    <path d="M12 8L7 12M12 8L17 12M7 16L9 19M17 16L15 19" />
  </g>,
  'KnowledgeGraph'
);

// 智能搜索图标
export const SmartSearchIcon = createSvgIcon(
  <g>
    <circle cx="11" cy="11" r="6" />
    <path d="M21 21l-4.35-4.35M11 8a3 3 0 0 0-3 3M15 11h.01M9 15l2-2" />
    <path d="M13 9l2 2M9 13l2-2" />
  </g>,
  'SmartSearch'
);

// 上传云图标
export const CloudUploadIcon = createSvgIcon(
  <path d="M19.35 10.04C18.67 6.59 15.64 4 12 4 9.11 4 6.6 5.64 5.35 8.04 2.34 8.36 0 10.91 0 14c0 3.31 2.69 6 6 6h13c2.76 0 5-2.24 5-5 0-2.64-2.05-4.78-4.65-4.96zM14 13v4h-4v-4H7l5-5 5 5h-3z" />,
  'CloudUpload'
);

// 聊天AI图标
export const ChatAIIcon = createSvgIcon(
  <g>
    <path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z" />
    <circle cx="9" cy="10" r="1.5" />
    <circle cx="15" cy="10" r="1.5" />
    <path d="M9 15c1.5 1.5 4.5 1.5 6 0" />
  </g>,
  'ChatAI'
);

// 分块图标
export const ChunkIcon = createSvgIcon(
  <g>
    <rect x="3" y="3" width="8" height="8" rx="1" />
    <rect x="13" y="3" width="8" height="8" rx="1" />
    <rect x="3" y="13" width="8" height="8" rx="1" />
    <rect x="13" y="13" width="8" height="8" rx="1" />
    <path d="M7 7h2M7 11h2M17 7h2M17 11h2M7 15h2M7 19h2M17 15h2M17 19h2" />
  </g>,
  'Chunk'
);

// 设置齿轮图标
export const SettingsGearsIcon = createSvgIcon(
  <g>
    <circle cx="12" cy="12" r="3" />
    <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z" />
  </g>,
  'SettingsGears'
);

// 仪表盘图标
export const DashboardIcon = createSvgIcon(
  <g>
    <rect x="3" y="3" width="7" height="7" />
    <rect x="14" y="3" width="7" height="7" />
    <rect x="14" y="14" width="7" height="7" />
    <path d="M3 14h7v7H3z" />
  </g>,
  'Dashboard'
);

// RAG Logo 图标
export const RAGLogoIcon = createSvgIcon(
  <g>
    <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-1 17.93c-3.95-.49-7-3.85-7-7.93 0-.62.08-1.21.21-1.79L9 15v1c0 1.1.9 2 2 2v1.93zm6.9-2.54c-.26-.81-1-1.39-1.9-1.39h-1v-3c0-.55-.45-1-1-1H8v-2h2c.55 0 1-.45 1-1V7h2c1.1 0 2-.9 2-2v-.41c2.93 1.19 5 4.06 5 7.41 0 2.08-.8 3.97-2.1 5.39z" />
  </g>,
  'RAGLogo'
);

// 主题切换图标
export const ThemeToggleIcon = createSvgIcon(
  <g>
    <path d="M12 3a9 9 0 1 0 9 9c0-.46-.04-.92-.1-1.36a5.389 5.389 0 0 1-4.4 2.26 5.403 5.403 0 0 1-3.14-9.8c-.44-.06-.9-.1-1.36-.1z" />
  </g>,
  'ThemeToggle'
);

// 文件夹图标
export const FolderIcon = createSvgIcon(
  <path d="M10 4H4c-1.1 0-1.99.9-1.99 2L2 18c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V8c0-1.1-.9-2-2-2h-8l-2-2z" />,
  'Folder'
);

// 删除图标
export const DeleteIcon = createSvgIcon(
  <path d="M6 19c0 1.1.9 2 2 2h8c1.1 0 2-.9 2-2V7H6v12zM19 4h-3.5l-1-1h-5l-1 1H5v2h14V4z" />,
  'Delete'
);

// 编辑图标
export const EditIcon = createSvgIcon(
  <path d="M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z" />,
  'Edit'
);

// 刷新图标
export const RefreshIcon = createSvgIcon(
  <path d="M17.65 6.35C16.2 4.9 14.21 4 12 4c-4.42 0-7.99 3.58-7.99 8s3.57 8 7.99 8c3.73 0 6.84-2.55 7.73-6h-2.08c-.82 2.33-3.04 4-5.65 4-3.31 0-6-2.69-6-6s2.69-6 6-6c1.66 0 3.14.69 4.22 1.78L13 11h7V4l-2.35 2.35z" />,
  'Refresh'
);

// 检查图标
export const CheckCircleIcon = createSvgIcon(
  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z" />,
  'CheckCircle'
);

// 错误图标
export const ErrorIcon = createSvgIcon(
  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-2h2v2zm0-4h-2V7h2v6z" />,
  'Error'
);

// 信息图标
export const InfoIcon = createSvgIcon(
  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z" />,
  'Info'
);

// 警告图标
export const WarningIcon = createSvgIcon(
  <path d="M1 21h22L12 2 1 21zm12-3h-2v-2h2v2zm0-4h-2v-4h2v4z" />,
  'Warning'
);

export default {
  DatabaseIcon,
  NeuralNetworkIcon,
  VectorDocumentIcon,
  KnowledgeGraphIcon,
  SmartSearchIcon,
  CloudUploadIcon,
  ChatAIIcon,
  ChunkIcon,
  SettingsGearsIcon,
  DashboardIcon,
  RAGLogoIcon,
  ThemeToggleIcon,
  FolderIcon,
  DeleteIcon,
  EditIcon,
  RefreshIcon,
  CheckCircleIcon,
  ErrorIcon,
  InfoIcon,
  WarningIcon,
};
