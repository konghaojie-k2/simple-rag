/**
 * RAG Knowledge Management System - Documents Page
 * 文档管理页面 - 查看和管理知识库中的文件
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Button,
  IconButton,
  Chip,
  Breadcrumbs,
  Link as MuiLink,
  Alert,
  Snackbar,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Stack,
  Tooltip,
} from '@mui/material';
import {
  Delete as DeleteIcon,
  Description as FileIcon,
  Folder as FolderIcon,
} from '@mui/icons-material';
import { useRouter } from 'next/router';
import Link from 'next/link';
import { designPalette } from '../theme';
import { getKnowledgeBases, getFiles, deleteFile } from '../services/api';

export default function DocumentsPage() {
  const router = useRouter();
  const { kb: kbName } = router.query;

  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [selectedKB, setSelectedKB] = useState(kbName || '');
  const [files, setFiles] = useState([]);
  const [loading, setLoading] = useState(false);
  const [filesLoading, setFilesLoading] = useState(false);
  const [deleteDialog, setDeleteDialog] = useState({
    open: false,
    file: null,
  });
  const [notification, setNotification] = useState({
    open: false,
    message: '',
    severity: 'success',
  });

  useEffect(() => {
    loadKnowledgeBases();
  }, []);

  useEffect(() => {
    if (kbName) {
      setSelectedKB(kbName);
    }
  }, [kbName]);

  useEffect(() => {
    if (selectedKB) {
      loadFiles();
    }
  }, [selectedKB]);

  const loadKnowledgeBases = async () => {
    setLoading(true);
    try {
      const data = await getKnowledgeBases();
      setKnowledgeBases(data.knowledge_bases || data || []);
      if (!kbName && data.length > 0) {
        setSelectedKB(data[0]?.name || data.knowledge_bases?.[0]?.name || '');
      }
    } catch (error) {
      console.error('Failed to load knowledge bases:', error);
      showNotification('加载知识库列表失败', 'error');
    } finally {
      setLoading(false);
    }
  };

  const loadFiles = async () => {
    if (!selectedKB) return;

    setFilesLoading(true);
    try {
      const data = await getFiles(selectedKB);
      setFiles(data || []);
    } catch (error) {
      console.error('Failed to load files:', error);
      showNotification('加载文件列表失败', 'error');
    } finally {
      setFilesLoading(false);
    }
  };

  const handleKBChange = (event) => {
    const newKB = event.target.value;
    setSelectedKB(newKB);
    router.replace(`/documents?kb=${newKB}`, undefined, { shallow: true });
  };

  const handleDeleteClick = (file) => {
    setDeleteDialog({ open: true, file });
  };

  const handleDeleteConfirm = async () => {
    if (!deleteDialog.file || !selectedKB) return;

    try {
      await deleteFile(selectedKB, deleteDialog.file.id);
      showNotification('文件已删除', 'success');
      loadFiles();
    } catch (error) {
      console.error('Delete error:', error);
      showNotification('删除失败: ' + (error.message || '未知错误'), 'error');
    } finally {
      setDeleteDialog({ open: false, file: null });
    }
  };

  const handleDeleteCancel = () => {
    setDeleteDialog({ open: false, file: null });
  };

  const showNotification = (message, severity = 'success') => {
    setNotification({ open: true, message, severity });
  };

  const handleCloseNotification = () => {
    setNotification({ ...notification, open: false });
  };

  const formatFileSize = (bytes) => {
    if (!bytes) return '-';
    const sizes = ['B', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(1024));
    return Math.round((bytes / Math.pow(1024, i)) * 100) / 100 + ' ' + sizes[i];
  };

  const formatDate = (dateString) => {
    if (!dateString) return '-';
    return new Date(dateString).toLocaleString('zh-CN');
  };

  const getFileTypeIcon = (fileName) => {
    const ext = fileName.split('.').pop()?.toLowerCase();
    const color = getFileTypeColor(ext);
    return <FileIcon sx={{ color }} />;
  };

  const getFileTypeColor = (ext) => {
    const colors = {
      pdf: designPalette.error.main,
      doc: designPalette.primary.main,
      docx: designPalette.primary.main,
      txt: designPalette.text.secondary,
      md: designPalette.success.main,
    };
    return colors[ext] || designPalette.text.secondary;
  };

  return (
    <Box
      sx={{
        minHeight: '100vh',
        backgroundColor: designPalette.background.primary,
      }}
    >
      {/* 头部区域 */}
      <Box
        sx={{
          borderBottom: `1px solid ${designPalette.divider}`,
          backgroundColor: designPalette.background.card,
        }}
      >
        <Container maxWidth="xl" sx={{ py: 3 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
            <Breadcrumbs separator="›" aria-label="breadcrumb">
              <MuiLink
                component={Link}
                href="/dashboard"
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                  color: designPalette.text.secondary,
                  textDecoration: 'none',
                }}
              >
                仪表盘
              </MuiLink>
              <Typography
                color="text.primary"
                sx={{
                  display: 'flex',
                  alignItems: 'center',
                }}
              >
                文档管理
              </Typography>
            </Breadcrumbs>

            {/* 知识库选择器 */}
            {!loading && knowledgeBases.length > 0 && (
              <FormControl
                size="small"
                sx={{
                  minWidth: 200,
                  '& .MuiOutlinedInput-root': {
                    borderRadius: 2,
                  },
                }}
              >
                <InputLabel>选择知识库</InputLabel>
                <Select
                  value={selectedKB}
                  onChange={handleKBChange}
                  label="选择知识库"
                >
                  {knowledgeBases.map((kb) => (
                    <MenuItem key={kb.name} value={kb.name}>
                      {kb.name} {kb.file_count !== undefined && `(${kb.file_count} 文档)`}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>
            )}
          </Box>
        </Container>
      </Box>

      {/* 主内容区 */}
      <Container maxWidth="xl" sx={{ py: 4 }}>
        <Stack spacing={4}>
          {/* 页面标题 */}
          <Box>
            <Typography
              variant="h4"
              sx={{
                fontFamily: 'Crimson Pro, serif',
                color: designPalette.text.primary,
                mb: 1,
              }}
            >
              文档管理
            </Typography>
            <Typography
              variant="body1"
              sx={{
                color: designPalette.text.tertiary,
              }}
            >
              查看和管理知识库中的文档
            </Typography>
          </Box>

          {/* 文件列表 */}
          {loading ? (
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ py: 8, textAlign: 'center' }}>
                <Typography sx={{ color: designPalette.text.secondary }}>
                  加载中...
                </Typography>
              </CardContent>
            </Card>
          ) : knowledgeBases.length === 0 ? (
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
                backgroundColor: `${designPalette.primary.main}04`,
              }}
            >
              <CardContent sx={{ py: 8, textAlign: 'center' }}>
                <Typography
                  variant="h6"
                  sx={{
                    mb: 2,
                    color: designPalette.text.secondary,
                  }}
                >
                  暂无可用知识库
                </Typography>
                <Typography
                  variant="body2"
                  sx={{
                    mb: 4,
                    color: designPalette.text.tertiary,
                  }}
                >
                  请先创建知识库并上传文档
                </Typography>
                <Button
                  variant="contained"
                  component={Link}
                  href="/dashboard"
                  sx={{
                    backgroundColor: designPalette.primary.main,
                    '&:hover': {
                      backgroundColor: designPalette.primary.dark,
                    },
                  }}
                >
                  前往仪表盘
                </Button>
              </CardContent>
            </Card>
          ) : !selectedKB ? (
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
                backgroundColor: `${designPalette.primary.main}04`,
              }}
            >
              <CardContent sx={{ py: 8, textAlign: 'center' }}>
                <Typography
                  variant="h6"
                  sx={{
                    color: designPalette.text.secondary,
                  }}
                >
                  请选择知识库
                </Typography>
              </CardContent>
            </Card>
          ) : (
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ p: 0 }}>
                <TableContainer>
                  <Table>
                    <TableHead>
                      <TableRow
                        sx={{
                          backgroundColor: `${designPalette.background.elevated}`,
                        }}
                      >
                        <TableCell>文件名</TableCell>
                        <TableCell>大小</TableCell>
                        <TableCell>上传时间</TableCell>
                        <TableCell>状态</TableCell>
                        <TableCell align="right">操作</TableCell>
                      </TableRow>
                    </TableHead>
                    <TableBody>
                      {filesLoading ? (
                        <TableRow>
                          <TableCell colSpan={5} align="center" sx={{ py: 4 }}>
                            <Typography sx={{ color: designPalette.text.secondary }}>
                              加载中...
                            </Typography>
                          </TableCell>
                        </TableRow>
                      ) : files.length === 0 ? (
                        <TableRow>
                          <TableCell colSpan={5} align="center" sx={{ py: 4 }}>
                            <Typography sx={{ color: designPalette.text.secondary }}>
                              该知识库暂无文档
                            </Typography>
                          </TableCell>
                        </TableRow>
                      ) : (
                        files.map((file) => (
                          <TableRow
                            key={file.id}
                            hover
                            sx={{
                              '&:last-child td': {
                                borderBottom: 0,
                              },
                            }}
                          >
                            <TableCell>
                              <Box sx={{ display: 'flex', alignItems: 'center', gap: 1.5 }}>
                                {getFileTypeIcon(file.file_name || file.filename)}
                                <Typography variant="body2" sx={{ fontWeight: 500 }}>
                                  {file.file_name || file.filename}
                                </Typography>
                              </Box>
                            </TableCell>
                            <TableCell>
                              <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                                {formatFileSize(file.file_size)}
                              </Typography>
                            </TableCell>
                            <TableCell>
                              <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                                {formatDate(file.upload_time)}
                              </Typography>
                            </TableCell>
                            <TableCell>
                              <Chip
                                label={file.status || '已处理'}
                                size="small"
                                color={file.status === 'error' ? 'error' : 'success'}
                                variant="outlined"
                              />
                            </TableCell>
                            <TableCell align="right">
                              <Tooltip title="删除文件">
                                <IconButton
                                  size="small"
                                  onClick={() => handleDeleteClick(file)}
                                  sx={{
                                    color: designPalette.text.tertiary,
                                    '&:hover': {
                                      color: designPalette.error.main,
                                      backgroundColor: `${designPalette.error.main}10`,
                                    },
                                  }}
                                >
                                  <DeleteIcon fontSize="small" />
                                </IconButton>
                              </Tooltip>
                            </TableCell>
                          </TableRow>
                        ))
                      )}
                    </TableBody>
                  </Table>
                </TableContainer>
              </CardContent>
            </Card>
          )}

          {/* 使用说明 */}
          {selectedKB && (
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
                backgroundColor: `${designPalette.primary.main}05`,
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Typography
                  variant="h6"
                  sx={{
                    mb: 2,
                    color: designPalette.text.primary,
                  }}
                >
                  文档管理说明
                </Typography>
                <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                  <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                    • 查看知识库中的所有文档及其状态
                  </Typography>
                  <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                    • 删除不需要的文档以释放存储空间
                  </Typography>
                  <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                    • 文档删除后会同时删除其向量索引
                  </Typography>
                  <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                    • 删除操作不可撤销，请谨慎操作
                  </Typography>
                </Box>
              </CardContent>
            </Card>
          )}
        </Stack>
      </Container>

      {/* 删除确认对话框 */}
      <Dialog
        open={deleteDialog.open}
        onClose={handleDeleteCancel}
        PaperProps={{
          sx: {
            borderRadius: 3,
          },
        }}
      >
        <DialogTitle>确认删除</DialogTitle>
        <DialogContent>
          <Typography variant="body2">
            确定要删除文件 "{deleteDialog.file?.file_name || deleteDialog.file?.filename}" 吗？
            <br />
            此操作不可撤销，且会同时删除相关的向量索引。
          </Typography>
        </DialogContent>
        <DialogActions sx={{ p: 3, pt: 0 }}>
          <Button onClick={handleDeleteCancel}>取消</Button>
          <Button
            onClick={handleDeleteConfirm}
            color="error"
            variant="contained"
            sx={{
              backgroundColor: designPalette.error.main,
              '&:hover': {
                backgroundColor: designPalette.error.dark,
              },
            }}
          >
            删除
          </Button>
        </DialogActions>
      </Dialog>

      {/* 通知 */}
      <Snackbar
        open={notification.open}
        autoHideDuration={4000}
        onClose={handleCloseNotification}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          severity={notification.severity}
          onClose={handleCloseNotification}
          sx={{
            borderRadius: 2,
          }}
        >
          {notification.message}
        </Alert>
      </Snackbar>
    </Box>
  );
}
