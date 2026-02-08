/**
 * RAG Knowledge Management System - Dashboard Page
 * 仪表盘 - 知识库管理与系统概览
 * @vercel-react-best-practices: client-swr-dedup, rerender-derived-state-no-effect
 */

import React, { useState, useMemo } from 'react';
import {
  Box,
  Container,
  Typography,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  TextField,
  Alert,
  Snackbar,
  Grid,
  Card,
  CardContent,
  Stack,
  IconButton,
} from '@mui/material';
import {
  Add as AddIcon,
  Delete as DeleteIcon,
} from '@mui/icons-material';
import { designPalette } from '../theme';
import {
  useKnowledgeBases,
  useCreateKnowledgeBase,
  useDeleteKnowledgeBase,
} from '../hooks/useKnowledgeBases';

// ==================== 知识库卡片组件 ====================

function KnowledgeBaseCard({ kb, onDelete, isDeleting }) {
  return (
    <Card
      sx={{
        height: '100%',
        borderRadius: 3,
        border: `1px solid ${designPalette.divider}`,
        transition: 'all 0.3s cubic-bezier(0.25, 0.1, 0.25, 1)',
        '&:hover': {
          borderColor: designPalette.primary.main,
          transform: 'translateY(-4px)',
          boxShadow: designPalette.shadow.medium,
        },
      }}
    >
      <CardContent sx={{ p: 3 }}>
        {/* 知识库名称 */}
        <Typography
          variant="h6"
          sx={{
            mb: 1,
            fontFamily: 'Crimson Pro, serif',
            color: designPalette.text.primary,
          }}
        >
          {kb.name}
        </Typography>

        {/* 描述 */}
        {kb.description && (
          <Typography
            variant="body2"
            sx={{
              mb: 3,
              color: designPalette.text.tertiary,
              lineHeight: 1.6,
            }}
          >
            {kb.description}
          </Typography>
        )}

        {/* 统计信息 */}
        <Stack
          direction="row"
          spacing={3}
          sx={{ mb: 3 }}
        >
          <Box>
            <Typography
              variant="caption"
              sx={{
                display: 'block',
                mb: 0.5,
                color: designPalette.text.tertiary,
                textTransform: 'uppercase',
                letterSpacing: '0.1em',
              }}
            >
              文档
            </Typography>
            <Typography
              variant="h5"
              sx={{
                color: designPalette.primary.main,
                fontFamily: 'monospace',
              }}
            >
              {kb.file_count || 0}
            </Typography>
          </Box>
          <Box>
            <Typography
              variant="caption"
              sx={{
                display: 'block',
                mb: 0.5,
                color: designPalette.text.tertiary,
                textTransform: 'uppercase',
                letterSpacing: '0.1em',
              }}
            >
              分块
            </Typography>
            <Typography
              variant="h5"
              sx={{
                color: designPalette.accent.dark,
                fontFamily: 'monospace',
              }}
            >
              {kb.chunk_count || 0}
            </Typography>
          </Box>
        </Stack>

        {/* 操作按钮 */}
        <Stack
          direction="row"
          spacing={1}
        >
          <Button
            size="small"
            variant="outlined"
            href={`/query?kb=${kb.name}`}
            sx={{
              flex: 1,
              borderColor: designPalette.divider,
              color: designPalette.text.primary,
              '&:hover': {
                borderColor: designPalette.primary.main,
                backgroundColor: `${designPalette.primary.main}08`,
              },
            }}
          >
            查询
          </Button>
          <Button
            size="small"
            variant="outlined"
            href={`/upload?kb=${kb.name}`}
            sx={{
              borderColor: designPalette.divider,
              color: designPalette.text.primary,
              '&:hover': {
                borderColor: designPalette.accent.main,
                backgroundColor: `${designPalette.accent.main}08`,
              },
            }}
          >
            上传
          </Button>
          <IconButton
            size="small"
            onClick={() => onDelete(kb.name)}
            disabled={isDeleting}
            sx={{
              color: designPalette.text.tertiary,
              '&:hover': {
                color: designPalette.text.primary,
                backgroundColor: `${designPalette.text.primary}08`,
              },
              '&.Mui-disabled': {
                color: designPalette.text.disabled,
              },
            }}
          >
            <DeleteIcon fontSize="small" />
          </IconButton>
        </Stack>
      </CardContent>
    </Card>
  );
}

// ==================== 创建知识库对话框 ====================

function CreateKnowledgeDialog({ open, onClose, onCreate }) {
  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    if (!name.trim()) return;

    setLoading(true);
    try {
      await onCreate({ name: name.trim(), description: description.trim() });
      setName('');
      setDescription('');
      onClose();
    } finally {
      setLoading(false);
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      maxWidth="sm"
      fullWidth
      PaperProps={{
        sx: {
          borderRadius: 3,
        },
      }}
    >
      <DialogTitle
        sx={{
          fontFamily: 'Crimson Pro, serif',
          color: designPalette.text.primary,
        }}
      >
        创建知识库
      </DialogTitle>
      <DialogContent>
        <Stack spacing={3} sx={{ mt: 1 }}>
          <TextField
            autoFocus
            label="知识库名称"
            fullWidth
            value={name}
            onChange={(e) => setName(e.target.value)}
            disabled={loading}
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 2,
              },
            }}
          />
          <TextField
            label="描述（可选）"
            fullWidth
            multiline
            rows={3}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            disabled={loading}
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 2,
              },
            }}
          />
        </Stack>
      </DialogContent>
      <DialogActions sx={{ p: 3, pt: 0 }}>
        <Button
          onClick={onClose}
          disabled={loading}
          sx={{
            color: designPalette.text.secondary,
          }}
        >
          取消
        </Button>
        <Button
          onClick={handleSubmit}
          variant="contained"
          disabled={!name.trim() || loading}
          sx={{
            backgroundColor: designPalette.primary.main,
            '&:hover': {
              backgroundColor: designPalette.primary.dark,
            },
          }}
        >
          {loading ? '创建中...' : '创建'}
        </Button>
      </DialogActions>
    </Dialog>
  );
}

// ==================== 主仪表盘页面 ====================

export default function DashboardPage() {
  const [createDialogOpen, setCreateDialogOpen] = useState(false);
  const [notification, setNotification] = useState({
    open: false,
    message: '',
    severity: 'success',
  });

  // @vercel-react-best-practices: client-swr-dedup
  // Use TanStack Query for automatic request deduplication and caching
  const { data: knowledgeBases = [], isLoading, refetch } = useKnowledgeBases();

  // @vercel-react-best-practices: rerender-derived-state-no-effect
  // Memoize computed values instead of using useEffect
  const totalFiles = useMemo(
    () => knowledgeBases.reduce((sum, kb) => sum + (kb.file_count || 0), 0),
    [knowledgeBases]
  );

  const totalChunks = useMemo(
    () => knowledgeBases.reduce((sum, kb) => sum + (kb.chunk_count || 0), 0),
    [knowledgeBases]
  );

  // Mutations with automatic cache invalidation
  const createMutation = useCreateKnowledgeBase();
  const deleteMutation = useDeleteKnowledgeBase();

  // 创建知识库
  const handleCreate = async (kbData) => {
    try {
      await createMutation.mutateAsync(kbData);
      showNotification('知识库创建成功', 'success');
      setCreateDialogOpen(false);
    } catch (error) {
      showNotification('创建失败: ' + error.message, 'error');
    }
  };

  // 删除知识库
  const handleDelete = async (kbName) => {
    if (!confirm(`确定要删除知识库 "${kbName}" 吗？此操作不可撤销。`)) {
      return;
    }

    try {
      await deleteMutation.mutateAsync(kbName);
      showNotification('知识库已删除', 'success');
    } catch (error) {
      showNotification('删除失败: ' + error.message, 'error');
    }
  };

  // 显示通知
  const showNotification = (message, severity = 'success') => {
    setNotification({ open: true, message, severity });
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
        <Container maxWidth="xl" sx={{ py: 4 }}>
          <Stack
            direction="row"
            justifyContent="space-between"
            alignItems="center"
          >
            <Box>
              <Typography
                variant="h4"
                sx={{
                  fontFamily: 'Crimson Pro, serif',
                  color: designPalette.text.primary,
                }}
              >
                仪表盘
              </Typography>
              <Typography
                variant="body2"
                sx={{
                  mt: 0.5,
                  color: designPalette.text.tertiary,
                }}
              >
                管理您的知识库
              </Typography>
            </Box>
            <Button
              variant="contained"
              startIcon={<AddIcon />}
              onClick={() => setCreateDialogOpen(true)}
              sx={{
                backgroundColor: designPalette.primary.main,
                '&:hover': {
                  backgroundColor: designPalette.primary.dark,
                },
              }}
            >
              创建知识库
            </Button>
          </Stack>
        </Container>
      </Box>

      {/* 主内容区 */}
      <Container maxWidth="xl" sx={{ py: 6 }}>
        {/* 统计概览 */}
        <Grid container spacing={3} sx={{ mb: 6 }}>
          <Grid item xs={12} sm={6} md={3}>
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mb: 1,
                    color: designPalette.text.tertiary,
                    textTransform: 'uppercase',
                    letterSpacing: '0.1em',
                  }}
                >
                  知识库总数
                </Typography>
                <Typography
                  variant="h3"
                  sx={{
                    color: designPalette.primary.main,
                    fontFamily: 'monospace',
                  }}
                >
                  {knowledgeBases?.length || 0}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mb: 1,
                    color: designPalette.text.tertiary,
                    textTransform: 'uppercase',
                    letterSpacing: '0.1em',
                  }}
                >
                  文档总数
                </Typography>
                <Typography
                  variant="h3"
                  sx={{
                    color: designPalette.accent.dark,
                    fontFamily: 'monospace',
                  }}
                >
                  {totalFiles}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mb: 1,
                    color: designPalette.text.tertiary,
                    textTransform: 'uppercase',
                    letterSpacing: '0.1em',
                  }}
                >
                  分块总数
                </Typography>
                <Typography
                  variant="h3"
                  sx={{
                    color: designPalette.success.dark,
                    fontFamily: 'monospace',
                  }}
                >
                  {totalChunks}
                </Typography>
              </CardContent>
            </Card>
          </Grid>
          <Grid item xs={12} sm={6} md={3}>
            <Card
              sx={{
                borderRadius: 3,
                border: `1px solid ${designPalette.divider}`,
              }}
            >
              <CardContent sx={{ p: 3 }}>
                <Typography
                  variant="caption"
                  sx={{
                    display: 'block',
                    mb: 1,
                    color: designPalette.text.tertiary,
                    textTransform: 'uppercase',
                    letterSpacing: '0.1em',
                  }}
                >
                  系统状态
                </Typography>
                <Typography
                  variant="h3"
                  sx={{
                    color: designPalette.success.main,
                    fontSize: '1.5rem',
                    fontWeight: 500,
                  }}
                >
                  正常
                </Typography>
              </CardContent>
            </Card>
          </Grid>
        </Grid>

        {/* 知识库列表 */}
        <Box>
          <Typography
            variant="h5"
            sx={{
              mb: 3,
              fontFamily: 'Crimson Pro, serif',
              color: designPalette.text.primary,
            }}
          >
            我的知识库
          </Typography>

          {isLoading ? (
            <Box
              sx={{
                textAlign: 'center',
                py: 8,
                color: designPalette.text.tertiary,
              }}
            >
              加载中...
            </Box>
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
                  还没有知识库
                </Typography>
                <Typography
                  variant="body2"
                  sx={{
                    mb: 4,
                    color: designPalette.text.tertiary,
                  }}
                >
                  创建您的第一个知识库开始使用
                </Typography>
                <Button
                  variant="contained"
                  startIcon={<AddIcon />}
                  onClick={() => setCreateDialogOpen(true)}
                  sx={{
                    backgroundColor: designPalette.primary.main,
                    '&:hover': {
                      backgroundColor: designPalette.primary.dark,
                    },
                  }}
                >
                  创建知识库
                </Button>
              </CardContent>
            </Card>
          ) : (
            <Grid container spacing={3}>
              {knowledgeBases.map((kb) => (
                <Grid item xs={12} sm={6} md={4} key={kb.name}>
                  <KnowledgeBaseCard
                    kb={kb}
                    onDelete={handleDelete}
                    isDeleting={deleteMutation.isPending}
                  />
                </Grid>
              ))}
            </Grid>
          )}
        </Box>
      </Container>

      {/* 创建知识库对话框 */}
      <CreateKnowledgeDialog
        open={createDialogOpen}
        onClose={() => setCreateDialogOpen(false)}
        onCreate={handleCreate}
      />

      {/* 通知 */}
      <Snackbar
        open={notification.open}
        autoHideDuration={4000}
        onClose={() => setNotification({ ...notification, open: false })}
        anchorOrigin={{ vertical: 'bottom', horizontal: 'right' }}
      >
        <Alert
          severity={notification.severity}
          onClose={() => setNotification({ ...notification, open: false })}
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
