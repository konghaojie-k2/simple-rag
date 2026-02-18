/**
 * RAG Knowledge Management System - Upload Page
 * 文件上传页面
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Container,
  Typography,
  Button,
  Card,
  CardContent,
  Stack,
  Breadcrumbs,
  Link as MuiLink,
  Alert,
  Snackbar,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
} from '@mui/material';
import {
  ArrowBack as ArrowBackIcon,
} from '@mui/icons-material';
import { useRouter } from 'next/router';
import Link from 'next/link';
import { designPalette } from '../theme';
import DropzoneUpload from '../components/upload/DropzoneUpload';
import { getKnowledgeBases } from '../services/api';

export default function UploadPage() {
  const router = useRouter();
  
  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [selectedKB, setSelectedKB] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [notification, setNotification] = useState({
    open: false,
    message: '',
    severity: 'success',
  });

  // 等待路由准备好并加载数据
  useEffect(() => {
    if (!router.isReady) return;
    
    const loadData = async () => {
      setIsLoading(true);
      try {
        const data = await getKnowledgeBases();
        const kbList = data.knowledge_bases || data || [];
        setKnowledgeBases(kbList);
        
        // 优先使用 URL 参数中的知识库
        const urlKB = router.query.kb;
        if (urlKB && kbList.some(kb => kb.name === urlKB)) {
          setSelectedKB(urlKB);
        } else if (kbList.length > 0) {
          // 否则默认选择第一个
          setSelectedKB(kbList[0].name);
        }
      } catch (error) {
        console.error('Failed to load knowledge bases:', error);
      } finally {
        setIsLoading(false);
      }
    };
    
    loadData();
  }, [router.isReady, router.query.kb]);

  const handleKBChange = (event) => {
    const newKB = event.target.value;
    setSelectedKB(newKB);
    router.replace(`/upload?kb=${newKB}`, undefined, { shallow: true });
  };

  const handleUploadComplete = (file) => {
    setNotification({
      open: true,
      message: `${file.name} 上传成功`,
      severity: 'success',
    });
  };

  const handleUploadError = (file, error) => {
    setNotification({
      open: true,
      message: `${file.name} 上传失败: ${error.message}`,
      severity: 'error',
    });
  };

  const handleCloseNotification = () => {
    setNotification({ ...notification, open: false });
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
                上传文档
              </Typography>
            </Breadcrumbs>

            {/* 知识库选择器 */}
            {!isLoading && knowledgeBases.length > 0 && (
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
              上传文档
            </Typography>
            <Typography
              variant="body1"
              sx={{
                color: designPalette.text.tertiary,
              }}
            >
              将文档上传到知识库，系统将自动提取内容并进行向量化处理
            </Typography>
          </Box>

          {/* 上传区域 */}
          <Card
            sx={{
              borderRadius: 3,
              border: `1px solid ${designPalette.divider}`,
            }}
          >
            <CardContent sx={{ p: 4 }}>
              {isLoading ? (
                <Box sx={{ textAlign: 'center', py: 8 }}>
                  <Typography sx={{ color: designPalette.text.secondary }}>
                    加载中...
                  </Typography>
                </Box>
              ) : selectedKB ? (
                <DropzoneUpload
                  knowledgeBase={selectedKB}
                  onUploadComplete={handleUploadComplete}
                  onUploadError={handleUploadError}
                />
              ) : (
                <Box sx={{ textAlign: 'center', py: 8 }}>
                  <Typography
                    variant="h6"
                    sx={{
                      mb: 2,
                      color: designPalette.text.secondary,
                    }}
                  >
                    请先创建知识库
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
                    返回仪表盘
                  </Button>
                </Box>
              )}
            </CardContent>
          </Card>

          {/* 使用说明 */}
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
                上传说明
              </Typography>
              <Stack spacing={1}>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 支持 PDF、DOCX、DOC、TXT、MD 格式
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 单个文件最大 50MB
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 上传后系统将自动进行分块和向量化处理
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 处理时间取决于文件大小，请耐心等待
                </Typography>
              </Stack>
            </CardContent>
          </Card>
        </Stack>
      </Container>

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
