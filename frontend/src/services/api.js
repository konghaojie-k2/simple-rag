/**
 * RAG API Service
 * 与后端API服务器通信的服务层
 */

import axios from 'axios';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000/api/v1';

const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
});

// 请求拦截器
api.interceptors.request.use(
  (config) => {
    // 可以在这里添加认证token
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// 响应拦截器
api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error);
    // 提取后端返回的错误消息
    const message = error.response?.data?.detail || error.message || 'Unknown error';
    const enhancedError = new Error(message);
    enhancedError.status = error.response?.status;
    enhancedError.originalError = error;
    return Promise.reject(enhancedError);
  }
);

// ==================== 知识库管理 ====================

/**
 * 获取所有知识库
 * @returns {Promise<Array>} 知识库列表
 */
export const getKnowledgeBases = async () => {
  const response = await api.get('/knowledge-bases');
  return response.data;
};

/**
 * 创建知识库
 * @param {Object} data - { name: string, description?: string }
 * @returns {Promise<Object>} 创建的知识库信息
 */
export const createKnowledgeBase = async (data) => {
  const response = await api.post('/knowledge-bases', data);
  return response.data;
};

/**
 * 删除知识库
 * @param {string} kbName - 知识库名称
 * @returns {Promise<Object>} 删除结果
 */
export const deleteKnowledgeBase = async (kbName) => {
  const response = await api.delete(`/knowledge-bases/${kbName}`);
  return response.data;
};

/**
 * 获取知识库详情
 * @param {string} kbName - 知识库名称
 * @returns {Promise<Object>} 知识库详情
 */
export const getKnowledgeBase = async (kbName) => {
  const response = await api.get(`/knowledge-bases/${kbName}`);
  return response.data;
};

// ==================== 文件管理 ====================

/**
 * 上传文件到知识库
 * @param {string} kbName - 知识库名称
 * @param {File} file - 文件对象
 * @returns {Promise<Object>} 上传结果 { file_id, filename, ... }
 */
export const uploadFile = async (kbName, file) => {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post(
    `/knowledge-bases/${kbName}/files/upload`,
    formData,
    {
      timeout: 60000, // 文件上传可能需要更长时间
    }
  );
  return response.data;
};

/**
 * 处理文件为chunks
 * @param {string} kbName - 知识库名称
 * @param {string} fileId - 文件ID
 * @returns {Promise<Object>} 处理结果
 */
export const processFile = async (kbName, fileId) => {
  const response = await api.post(
    `/knowledge-bases/${kbName}/files/${fileId}/process`,
    {},
    { timeout: 120000 } // 文件处理可能需要更长时间
  );
  return response.data;
};

/**
 * 上传并处理文件（一步完成）
 * @param {string} kbName - 知识库名称
 * @param {File} file - 文件对象
 * @param {Function} onProgress - 进度回调
 * @returns {Promise<Object>} 处理结果
 */
export const uploadAndProcessFile = async (kbName, file, onProgress) => {
  // 第一步：上传文件
  onProgress?.({ stage: 'uploading', progress: 0 });
  const uploadResult = await uploadFile(kbName, file);
  onProgress?.({ stage: 'uploading', progress: 100 });

  // 第二步：处理文件
  onProgress?.({ stage: 'processing', progress: 0 });
  const processResult = await processFile(kbName, uploadResult.file_id);
  onProgress?.({ stage: 'processing', progress: 100 });

  return {
    ...uploadResult,
    ...processResult,
  };
};

/**
 * 获取知识库的文件列表
 * @param {string} kbName - 知识库名称
 * @returns {Promise<Array>} 文件列表
 */
export const getFiles = async (kbName) => {
  const response = await api.get(`/knowledge-bases/${kbName}/files`);
  return response.data.files || [];
};

/**
 * 删除文件
 * @param {string} kbName - 知识库名称
 * @param {string} fileId - 文件ID
 * @returns {Promise<Object>} 删除结果
 */
export const deleteFile = async (kbName, fileId) => {
  const response = await api.delete(`/knowledge-bases/${kbName}/files/${fileId}`);
  return response.data;
};

// ==================== 语义查询 ====================

/**
 * 执行语义查询
 * @param {string} kbName - 知识库名称
 * @param {string} question - 问题
 * @param {Object} options - 查询选项
 * @returns {Promise<Object>} 查询结果 { answer, sources, ... }
 */
export const queryKnowledge = async (kbName, question, options = {}) => {
  const response = await api.post(`/knowledge-bases/${kbName}/query`, {
    question,
    ...options,
  });
  return response.data;
};

/**
 * 流式查询（使用SSE）
 * @param {string} kbName - 知识库名称
 * @param {string} question - 问题
 * @param {Function} onMessage - 消息回调
 * @param {Function} onError - 错误回调
 * @param {Function} onComplete - 完成回调
 * @returns {Function} 取消函数
 */
export const streamQuery = (kbName, question, onMessage, onError, onComplete) => {
  const eventSource = new EventSource(
    `${API_BASE_URL}/knowledge-bases/${kbName}/query/stream?question=${encodeURIComponent(question)}`
  );

  eventSource.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data);
      onMessage?.(data);

      if (data.done) {
        eventSource.close();
        onComplete?.(data);
      }
    } catch (error) {
      console.error('Parse error:', error);
    }
  };

  eventSource.onerror = (error) => {
    console.error('SSE Error:', error);
    eventSource.close();
    onError?.(error);
  };

  // 返回取消函数
  return () => eventSource.close();
};

// ==================== 系统状态 ====================

/**
 * 获取系统健康状态
 * @returns {Promise<Object>} 健康状态
 */
export const getHealthStatus = async () => {
  const response = await api.get('/health');
  return response.data;
};

/**
 * 获取系统统计信息
 * @returns {Promise<Object>} 统计信息
 */
export const getSystemStats = async () => {
  const response = await api.get('/stats');
  return response.data;
};

/**
 * 清除缓存
 * @returns {Promise<Object>} 操作结果
 */
export const clearCache = async () => {
  const response = await api.post('/admin/clear-cache');
  return response.data;
};

// ==================== 旧版API（兼容） ====================

/**
 * @deprecated 使用 uploadFile 代替
 */
export const uploadDocument = async (file) => {
  return uploadFile('default', file);
};

/**
 * @deprecated 使用 queryKnowledge 代替
 */
export const askQuestion = async (question) => {
  return queryKnowledge('default', question);
};

/**
 * @deprecated 使用 getFiles 代替
 */
export const getDocuments = async () => {
  return getFiles('default');
};

/**
 * @deprecated 使用 deleteKnowledgeBase 代替
 */
export const deleteDocuments = async () => {
  return deleteKnowledgeBase('default');
};

/**
 * 获取任务进度
 * @param {string} taskId - 任务ID
 * @returns {Promise<Object>} 任务状态 { task_id, status, progress, message, ... }
 */
export const getProgress = async (taskId) => {
  const response = await api.get(`/progress/${taskId}`);
  return response.data;
};

// ==================== 配置管理 ====================

/**
 * 获取系统配置
 * @returns {Promise<Object>} 配置信息
 */
export const getConfig = async () => {
  const response = await api.get('/config');
  return response.data;
};

/**
 * 更新系统配置
 * @param {Object} config - 配置对象
 * @returns {Promise<Object>} 更新结果
 */
export const updateConfig = async (config) => {
  const response = await api.post('/config', config);
  return response.data;
};

export default api;

