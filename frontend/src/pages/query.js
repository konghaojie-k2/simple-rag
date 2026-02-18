/**
 * RAG Knowledge Management System - Query Page
 * 智能查询页面 - 对话式知识问答
 */

import React, { useState, useEffect } from 'react';
import {
  Box,
  Container,
  Typography,
  Card,
  CardContent,
  Select,
  MenuItem,
  FormControl,
  InputLabel,
  Breadcrumbs,
  Link as MuiLink,
  Alert,
  Snackbar,
} from '@mui/material';
import { useRouter } from 'next/router';
import Link from 'next/link';
import { designPalette } from '../theme';
import ChatInterface from '../components/query/ChatInterface';
import { getKnowledgeBases } from '../services/api';

export default function QueryPage() {
  const router = useRouter();
  
  const [knowledgeBases, setKnowledgeBases] = useState([]);
  const [selectedKB, setSelectedKB] = useState('');
  const [messages, setMessages] = useState([]);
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
        showNotification('加载知识库列表失败', 'error');
      } finally {
        setIsLoading(false);
      }
    };
    
    loadData();
  }, [router.isReady, router.query.kb]);

  const handleKBChange = (event) => {
    const newKB = event.target.value;
    setSelectedKB(newKB);
    // 切换知识库时清空对话历史
    setMessages([]);
    // 更新URL参数
    router.replace(`/query?kb=${newKB}`, undefined, { shallow: true });
  };

  const handleMessagesChange = (newMessages) => {
    setMessages(newMessages);
  };

  const showNotification = (message, severity = 'success') => {
    setNotification({ open: true, message, severity });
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
                智能查询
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
        {isLoading ? (
          <Box sx={{ textAlign: 'center', py: 8 }}>
            <Typography sx={{ color: designPalette.text.secondary }}>
              加载中...
            </Typography>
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
              <Typography
                component={Link}
                href="/dashboard"
                sx={{
                  color: designPalette.primary.main,
                  textDecoration: 'none',
                  fontWeight: 500,
                  '&:hover': {
                    textDecoration: 'underline',
                  },
                }}
              >
                前往仪表盘 →
              </Typography>
            </CardContent>
          </Card>
        ) : selectedKB ? (
          <Card
            sx={{
              borderRadius: 3,
              border: `1px solid ${designPalette.divider}`,
              height: 'calc(100vh - 200px)',
              display: 'flex',
              flexDirection: 'column',
              overflow: 'hidden',
            }}
          >
            <CardContent sx={{ p: 0, height: '100%', display: 'flex', flexDirection: 'column' }}>
              {/* 对话界面 */}
              <ChatInterface
                knowledgeBase={selectedKB}
                messages={messages}
                onMessagesChange={handleMessagesChange}
              />
            </CardContent>
          </Card>
        ) : (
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
                请选择知识库
              </Typography>
              <Typography
                variant="body2"
                sx={{
                  color: designPalette.text.tertiary,
                }}
              >
                选择一个知识库开始查询
              </Typography>
            </CardContent>
          </Card>
        )}

        {/* 使用说明 */}
        {selectedKB && (
          <Card
            sx={{
              mt: 3,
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
                查询说明
              </Typography>
              <Box sx={{ display: 'flex', flexDirection: 'column', gap: 0.5 }}>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 输入问题，系统将基于知识库中的文档内容生成答案
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 答案会显示来源文档，方便验证和深入了解
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 支持中英文问答，建议使用具体明确的问题
                </Typography>
                <Typography variant="body2" sx={{ color: designPalette.text.secondary }}>
                  • 按 Shift + Enter 可以换行，按 Enter 发送消息
                </Typography>
              </Box>
            </CardContent>
          </Card>
        )}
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
