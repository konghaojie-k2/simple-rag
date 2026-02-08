/**
 * 拖拽上传组件
 * 支持拖拽和点击上传文件
 */

import { useState, useCallback, useRef } from 'react';
import {
  Box,
  Paper,
  Typography,
  Button,
  LinearProgress,
  Alert,
  Chip,
  Stack,
  IconButton,
} from '@mui/material';
import {
  CloudUpload as CloudUploadIcon,
  Delete as DeleteIcon,
  CheckCircle as CheckCircleIcon,
  Error as ErrorIcon,
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';
import { useDropzone } from 'react-dropzone';
import { uploadAndProcessFile } from '../../services/api';

function DropzoneUpload({
  knowledgeBase,
  onUploadComplete,
  onUploadError,
  maxFiles = 10,
  maxSize = 50 * 1024 * 1024, // 50MB
  accept = {
    'application/pdf': ['.pdf'],
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
    'application/msword': ['.doc'],
    'text/plain': ['.txt'],
    'text/markdown': ['.md'],
  },
}) {
  const theme = useTheme();
  const [uploadingFiles, setUploadingFiles] = useState([]);
  const [completedFiles, setCompletedFiles] = useState([]);
  const [rejectedFiles, setRejectedFiles] = useState([]);
  const fileInputRef = useRef(null);

  const onDrop = useCallback((acceptedFiles, rejected) => {
    // 处理接受的文件
    const newFiles = acceptedFiles.map((file) => ({
      file,
      id: `${file.name}-${Date.now()}`,
      progress: 0,
      status: 'uploading',
    }));

    setUploadingFiles((prev) => [...prev, ...newFiles]);

    // 处理拒绝的文件
    const newRejected = rejected.map((rejection) => ({
      file: rejection.file,
      errors: rejection.errors,
      id: `rejected-${rejection.file.name}-${Date.now()}`,
    }));

    setRejectedFiles((prev) => [...prev, ...newRejected]);

    // 开始上传
    newFiles.forEach((fileObj) => uploadFile(fileObj));
  }, [knowledgeBase]);

  const uploadFile = async (fileObj) => {
    try {
      // 确保 knowledgeBase 是字符串（从对象中提取 name 属性）
      const kbName = typeof knowledgeBase === 'object' ? knowledgeBase.name : knowledgeBase;
      // 调用实际的API
      await uploadAndProcessFile(
        kbName,
        fileObj.file,
        (progress) => {
          // 更新上传进度
          setUploadingFiles((prev) =>
            prev.map((f) =>
              f.id === fileObj.id
                ? {
                    ...f,
                    progress: progress.stage === 'uploading'
                      ? progress.progress * 0.4  // 上传阶段占40%
                      : 40 + progress.progress * 0.6,  // 处理阶段占60%
                  }
                : f
            )
          );
        }
      );

      // 移动到已完成列表
      setUploadingFiles((prev) => prev.filter((f) => f.id !== fileObj.id));
      setCompletedFiles((prev) => [...prev, { ...fileObj, progress: 100, status: 'completed' }]);

      onUploadComplete?.(fileObj.file);
    } catch (error) {
      setUploadingFiles((prev) =>
        prev.map((f) =>
          f.id === fileObj.id
            ? { ...f, status: 'error', error: error.message || '上传失败' }
            : f
        )
      );

      onUploadError?.(fileObj.file, error);

      // 3秒后移除错误文件
      setTimeout(() => {
        setUploadingFiles((prev) => prev.filter((f) => f.id !== fileObj.id));
      }, 3000);
    }
  };

  const { getRootProps, getInputProps, isDragActive, isDragReject } = useDropzone({
    onDrop,
    maxFiles,
    maxSize,
    accept,
    multiple: true,
  });

  const handleRemoveCompleted = (id) => {
    setCompletedFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleRemoveRejected = (id) => {
    setRejectedFiles((prev) => prev.filter((f) => f.id !== id));
  };

  return (
    <Box>
      {/* 上传区域 */}
      <Paper
        {...getRootProps()}
        sx={{
          p: 6,
          textAlign: 'center',
          cursor: 'pointer',
          border: `2px dashed ${
            isDragActive
              ? isDragReject
                ? theme.palette.error.main
                : theme.palette.primary.main
              : theme.palette.divider
          }`,
          background: isDragActive
            ? isDragReject
              ? `${theme.palette.error.main}10`
              : `${theme.palette.primary.main}10`
            : 'transparent',
          transition: 'all 0.3s ease',
          '&:hover': {
            borderColor: theme.palette.primary.light,
            background: `${theme.palette.primary.main}5`,
          },
        }}
      >
        <input {...getInputProps()} />
        <Box
          sx={{
            width: 80,
            height: 80,
            mx: 'auto',
            mb: 3,
            borderRadius: '50%',
            background: `linear-gradient(135deg, ${theme.palette.primary.main}20, ${theme.palette.secondary.main}20)`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
          }}
        >
          <CloudUploadIcon sx={{ fontSize: 40, color: 'primary.light' }} />
        </Box>

        <Typography variant="h6" gutterBottom>
          {isDragActive
            ? isDragReject
              ? '不支持的文件类型'
              : '放开以上传文件'
            : '拖拽文件到此处，或点击选择'}
        </Typography>

        <Typography variant="body2" sx={{ color: 'text.secondary', mb: 2 }}>
          支持 PDF, DOCX, DOC, TXT, MD 格式，最大 50MB
        </Typography>

        <Typography variant="caption" sx={{ color: 'text.disabled' }}>
          最多同时上传 {maxFiles} 个文件
        </Typography>
      </Paper>

      {/* 上传中的文件 */}
      {uploadingFiles.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="subtitle2" gutterBottom>
            上传中 ({uploadingFiles.length})
          </Typography>
          <Stack spacing={2}>
            {uploadingFiles.map((fileObj) => (
              <Box
                key={fileObj.id}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  background: theme.palette.background.elevated,
                  border: `1px solid ${theme.palette.divider}`,
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', mb: 1 }}>
                  <Typography variant="body2" noWrap sx={{ flex: 1 }}>
                    {fileObj.file.name}
                  </Typography>
                  <Chip
                    label={fileObj.status === 'error' ? '失败' : `${fileObj.progress}%`}
                    size="small"
                    color={fileObj.status === 'error' ? 'error' : 'primary'}
                  />
                </Box>
                <LinearProgress
                  variant="determinate"
                  value={fileObj.progress}
                  sx={{
                    height: 6,
                    borderRadius: 3,
                    backgroundColor: `${theme.palette.primary.main}20`,
                  }}
                />
                {fileObj.status === 'error' && (
                  <Alert severity="error" sx={{ mt: 1 }}>
                    {fileObj.error}
                  </Alert>
                )}
              </Box>
            ))}
          </Stack>
        </Box>
      )}

      {/* 已完成的文件 */}
      {completedFiles.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="subtitle2" gutterBottom>
            已完成 ({completedFiles.length})
          </Typography>
          <Stack spacing={1}>
            {completedFiles.map((fileObj) => (
              <Box
                key={fileObj.id}
                sx={{
                  p: 2,
                  borderRadius: 2,
                  background: `${theme.palette.success.main}10`,
                  border: `1px solid ${theme.palette.success.main}30`,
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'space-between',
                }}
              >
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
                  <CheckCircleIcon sx={{ color: 'success.light', fontSize: 20 }} />
                  <Typography variant="body2">{fileObj.file.name}</Typography>
                </Box>
                <IconButton
                  size="small"
                  onClick={() => handleRemoveCompleted(fileObj.id)}
                >
                  <DeleteIcon fontSize="small" />
                </IconButton>
              </Box>
            ))}
          </Stack>
        </Box>
      )}

      {/* 被拒绝的文件 */}
      {rejectedFiles.length > 0 && (
        <Box sx={{ mt: 3 }}>
          <Typography variant="subtitle2" gutterBottom>
            无法上传 ({rejectedFiles.length})
          </Typography>
          <Stack spacing={1}>
            {rejectedFiles.map((fileObj) => (
              <Alert
                key={fileObj.id}
                severity="error"
                onClose={() => handleRemoveRejected(fileObj.id)}
              >
                <Typography variant="body2">{fileObj.file.name}</Typography>
                {fileObj.errors.map((error, index) => (
                  <Typography key={index} variant="caption" display="block">
                    {error.message}
                  </Typography>
                ))}
              </Alert>
            ))}
          </Stack>
        </Box>
      )}
    </Box>
  );
}

export default DropzoneUpload;
