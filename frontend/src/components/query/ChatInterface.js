/**
 * 聊天查询界面组件
 * 支持流式问答和来源引用展示
 * 使用react-markdown实现流式markdown渲染
 * @author Your Name
 */

import { useState, useRef, useEffect, useCallback } from 'react';
import {
  Box,
  Paper,
  TextField,
  IconButton,
  Typography,
  Chip,
  Avatar,
  Stack,
  Collapse,
  Alert,
} from '@mui/material';
import {
  Send as SendIcon,
  SmartToy as BotIcon,
  Person as PersonIcon,
  ExpandMore as ExpandMoreIcon,
  Source as SourceIcon,
  Stop as StopIcon,
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import rehypeRaw from 'rehype-raw';
import rehypeHighlight from 'rehype-highlight';
import 'highlight.js/styles/github-dark.css';

function ChatInterface({
  knowledgeBase,
  messages: initialMessages = [],
  onMessagesChange,
  enableStreaming = true,
}) {
  const theme = useTheme();
  const [messages, setMessages] = useState(initialMessages);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [streamingMessageId, setStreamingMessageId] = useState(null);
  const [expandedSources, setExpandedSources] = useState({});
  const [abortController, setAbortController] = useState(null);
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    if (onMessagesChange) {
      onMessagesChange(messages);
    }
  }, [messages, onMessagesChange]);

  // 清理Effect
  useEffect(() => {
    return () => {
      if (abortController) {
        abortController.abort();
      }
    };
  }, [abortController]);

  const handleSend = async () => {
    if (!input.trim() || loading) return;

    const userMessage = {
      id: `msg-${Date.now()}`,
      role: 'user',
      content: input.trim(),
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    const question = input.trim();
    setInput('');
    setLoading(true);

    // 确保 knowledgeBase 是字符串
    const kbName = typeof knowledgeBase === 'object' ? knowledgeBase.name : knowledgeBase;

    // 创建助手消息占位符
    const assistantMessageId = `msg-${Date.now() + 1}`;
    const assistantMessage = {
      id: assistantMessageId,
      role: 'assistant',
      content: '',
      sources: [],
      timestamp: new Date(),
      streaming: true,
    };

    setMessages((prev) => [...prev, assistantMessage]);
    setStreamingMessageId(assistantMessageId);

    try {
      if (enableStreaming) {
        await streamQuery(kbName, question, assistantMessageId);
      } else {
        await normalQuery(kbName, question, assistantMessageId);
      }
    } catch (error) {
      console.error('Query error:', error);

      setMessages((prev) =>
        prev.map((msg) =>
          msg.id === assistantMessageId
            ? {
                ...msg,
                content: '抱歉，查询时出现错误。请检查网络连接或稍后重试。',
                error: error.message,
                streaming: false,
              }
            : msg
        )
      );
    } finally {
      setLoading(false);
      setStreamingMessageId(null);
      setAbortController(null);
      inputRef.current?.focus();
    }
  };

  // 流式查询
  const streamQuery = async (kbName, question, messageId) => {
    const controller = new AbortController();
    setAbortController(controller);

    // 环境变量已包含 /api/v1，直接使用
    const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8002/api/v1';
    const url = `${API_BASE}/knowledge-bases/${kbName}/query/stream?question=${encodeURIComponent(question)}&top_k=5`;

    try {
      const response = await fetch(url, {
        signal: controller.signal,
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let fullContent = '';

      while (true) {
        const { done, value } = await reader.read();

        if (done) break;

        const chunk = decoder.decode(value, { stream: true });
        const lines = chunk.split('\n');

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6));

              if (data.type === 'start') {
                continue;
              }

              if (data.type === 'searching') {
                // 可以显示搜索状态
                continue;
              }

              if (data.type === 'chunk') {
                fullContent += data.content;
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === messageId
                      ? { ...msg, content: fullContent }
                      : msg
                  )
                );
              }

              if (data.type === 'sources') {
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === messageId
                      ? {
                          ...msg,
                          sources: data.sources || [],
                          streaming: false,
                        }
                      : msg
                  )
                );
              }

              if (data.type === 'error') {
                throw new Error(data.message);
              }

              if (data.type === 'done') {
                setMessages((prev) =>
                  prev.map((msg) =>
                    msg.id === messageId
                      ? { ...msg, streaming: false }
                      : msg
                  )
                );
              }
            } catch (e) {
              console.error('Parse error:', e);
            }
          }
        }
      }
    } catch (error) {
      if (error.name === 'AbortError') {
        // 用户取消了请求
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === messageId
              ? {
                  ...msg,
                  streaming: false,
                  content: msg.content || '查询已取消',
                }
              : msg
          )
        );
      } else {
        throw error;
      }
    }
  };

  // 普通查询（非流式）
  const normalQuery = async (kbName, question, messageId) => {
    const { queryKnowledge } = await import('../../services/api');
    const response = await queryKnowledge(kbName, question);

    setMessages((prev) =>
      prev.map((msg) =>
        msg.id === messageId
          ? {
              ...msg,
              content: response.answer,
              sources: response.sources || [],
              streaming: false,
            }
          : msg
      )
    );
  };

  // 停止流式输出
  const handleStop = useCallback(() => {
    if (abortController) {
      abortController.abort();
      setAbortController(null);
    }
    setLoading(false);
    setStreamingMessageId(null);
  }, [abortController]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const toggleSources = (messageId) => {
    setExpandedSources((prev) => ({
      ...prev,
      [messageId]: !prev[messageId],
    }));
  };

  return (
    <Box
      sx={{
        display: 'flex',
        flexDirection: 'column',
        height: '100%',
        maxHeight: 'calc(100vh - 200px)',
      }}
    >
      {/* 消息列表 */}
      <Box
        sx={{
          flex: 1,
          overflow: 'auto',
          p: 2,
          display: 'flex',
          flexDirection: 'column',
          gap: 2,
        }}
      >
        {messages.length === 0 && (
          <Box
            sx={{
              flex: 1,
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              textAlign: 'center',
            }}
          >
            <Box
              sx={{
                width: 80,
                height: 80,
                borderRadius: '50%',
                background: `linear-gradient(135deg, ${theme.palette.primary.main}20, ${theme.palette.secondary.main}20)`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                mb: 3,
              }}
            >
              <BotIcon sx={{ fontSize: 40, color: 'primary.light' }} />
            </Box>
            <Typography variant="h6" gutterBottom>
              开始与知识库对话
            </Typography>
            <Typography variant="body2" sx={{ color: 'text.secondary', maxWidth: 400 }}>
              向知识库提问，AI将基于文档内容为你提供准确的答案和相关引用。
            </Typography>
          </Box>
        )}

        {messages.map((message) => (
          <MessageBubble
            key={message.id}
            message={message}
            expanded={expandedSources[message.id]}
            onToggleSources={() => toggleSources(message.id)}
          />
        ))}

        {loading && !streamingMessageId && (
          <Box sx={{ display: 'flex', justifyContent: 'center' }}>
            <ThinkingIndicator />
          </Box>
        )}

        <div ref={messagesEndRef} />
      </Box>

      {/* 输入区域 */}
      <Paper
        elevation={0}
        sx={{
          p: 2,
          borderRadius: 3,
          background: theme.palette.background.elevated || theme.palette.background.paper,
          border: `1px solid ${theme.palette.divider}`,
        }}
      >
        <Box sx={{ display: 'flex', gap: 1, alignItems: 'flex-end' }}>
          <TextField
            ref={inputRef}
            fullWidth
            multiline
            maxRows={4}
            placeholder="输入你的问题... (Shift + Enter 换行)"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            disabled={loading}
            sx={{
              '& .MuiOutlinedInput-root': {
                borderRadius: 2,
                backgroundColor: theme.palette.background.paper,
                '&:hover': {
                  '& .MuiOutlinedInput-notchedOutline': {
                    borderColor: theme.palette.primary.light,
                  },
                },
                '&.Mui-focused': {
                  '& .MuiOutlinedInput-notchedOutline': {
                    borderColor: theme.palette.primary.main,
                    borderWidth: 2,
                  },
                },
              },
            }}
          />
          {loading && streamingMessageId ? (
            <IconButton
              color="error"
              onClick={handleStop}
              sx={{
                width: 48,
                height: 48,
                borderRadius: 2,
                background: theme.palette.error.main,
                '&:hover': {
                  background: theme.palette.error.dark,
                },
              }}
            >
              <StopIcon />
            </IconButton>
          ) : (
            <IconButton
              color="primary"
              onClick={handleSend}
              disabled={!input.trim() || loading}
              sx={{
                width: 48,
                height: 48,
                borderRadius: 2,
                background: loading || !input.trim()
                  ? 'action.disabledBackground'
                  : `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
                '&:hover': {
                  background: loading || !input.trim()
                    ? 'action.disabledBackground'
                    : `linear-gradient(135deg, ${theme.palette.primary.light}, ${theme.palette.secondary.light})`,
                },
              }}
            >
              <SendIcon />
            </IconButton>
          )}
        </Box>
      </Paper>
    </Box>
  );
}

// 消息气泡组件
function MessageBubble({ message, expanded, onToggleSources }) {
  const theme = useTheme();
  const isUser = message.role === 'user';
  const hasSources = message.sources && message.sources.length > 0;
  const isStreaming = message.streaming;

  return (
    <Box
      sx={{
        display: 'flex',
        gap: 1.5,
        flexDirection: isUser ? 'row-reverse' : 'row',
      }}
    >
      {/* 头像 */}
      <Avatar
        sx={{
          width: 36,
          height: 36,
          background: isUser
            ? `linear-gradient(135deg, ${theme.palette.accent?.main || '#D69E2E'}, ${theme.palette.accent?.dark || '#B7791F'})`
            : `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
        }}
      >
        {isUser ? <PersonIcon /> : <BotIcon />}
      </Avatar>

      {/* 消息内容 */}
      <Box sx={{ flex: 1, maxWidth: '70%' }}>
        <Paper
          elevation={0}
          sx={{
            p: 2,
            borderRadius: 3,
            background: isUser
              ? theme.palette.background.elevated || theme.palette.background.paper
              : `linear-gradient(135deg, ${theme.palette.primary.main}10, ${theme.palette.secondary.main}10)`,
            border: isUser
              ? `1px solid ${theme.palette.divider}`
              : `1px solid ${theme.palette.primary.main}30`,
            borderBottomRightRadius: isUser ? 3 : 12,
            borderBottomLeftRadius: isUser ? 12 : 3,
          }}
        >
          {message.error ? (
            <Alert severity="error" sx={{ py: 0 }}>
              {message.content}
            </Alert>
          ) : (
            <Box
              sx={{
                color: 'text.primary',
                lineHeight: 1.6,
                fontSize: '0.95rem',
              }}
            >
              {isUser ? (
                <Typography variant="body1">{message.content}</Typography>
              ) : (
                <StreamingMarkdown content={message.content} />
              )}
              {isStreaming && (
                <Box
                  component="span"
                  sx={{
                    display: 'inline-block',
                    width: 8,
                    height: 16,
                    ml: 0.5,
                    verticalAlign: 'middle',
                    animation: 'cursor-blink 1s infinite',
                    '@keyframes cursor-blink': {
                      '0%, 50%': { opacity: 1 },
                      '51%, 100%': { opacity: 0 },
                    },
                  }}
                >
                  |
                </Box>
              )}
            </Box>
          )}
        </Paper>

        {/* 来源引用 */}
        {hasSources && !isStreaming && (
          <Box sx={{ mt: 1 }}>
            <Box
              onClick={onToggleSources}
              sx={{
                display: 'flex',
                alignItems: 'center',
                gap: 0.5,
                cursor: 'pointer',
                p: 1,
                borderRadius: 1,
                '&:hover': {
                  background: 'action.hover',
                },
              }}
            >
              <SourceIcon sx={{ fontSize: 16, color: 'text.secondary' }} />
              <Typography variant="caption" sx={{ color: 'text.secondary' }}>
                {message.sources.length} 个来源
              </Typography>
              <ExpandMoreIcon
                sx={{
                  fontSize: 16,
                  color: 'text.secondary',
                  transform: expanded ? 'rotate(180deg)' : 'rotate(0deg)',
                  transition: 'transform 0.2s ease',
                }}
              />
            </Box>

            <Collapse in={expanded}>
              <Stack spacing={1} sx={{ mt: 1 }}>
                {message.sources.map((source, index) => (
                  <Paper
                    key={index}
                    elevation={0}
                    sx={{
                      p: 1.5,
                      borderRadius: 2,
                      background: theme.palette.background.paper,
                      border: `1px solid ${theme.palette.divider}`,
                    }}
                  >
                    <Box sx={{ display: 'flex', alignItems: 'center', gap: 1, flexWrap: 'wrap' }}>
                      <Chip
                        label={`#${index + 1}`}
                        size="small"
                        sx={{
                          height: 20,
                          fontSize: '0.7rem',
                          background: `${theme.palette.primary.main}20`,
                          color: 'primary.light',
                        }}
                      />
                      <Typography
                        variant="caption"
                        sx={{
                          fontFamily: 'monospace',
                          color: 'primary.light',
                          fontWeight: 500,
                        }}
                      >
                        {source.file_name || source.metadata?.source}
                      </Typography>
                      {source.similarity && (
                        <Chip
                          label={`相似度: ${(source.similarity * 100).toFixed(0)}%`}
                          size="small"
                          color="info"
                          variant="outlined"
                        />
                      )}
                    </Box>
                    {source.page_content && (
                      <Typography
                        variant="caption"
                        sx={{
                          mt: 1,
                          display: 'block',
                          color: 'text.secondary',
                          overflow: 'hidden',
                          textOverflow: 'ellipsis',
                          display: '-webkit-box',
                          WebkitLineClamp: 2,
                          WebkitBoxOrient: 'vertical',
                        }}
                      >
                        {source.page_content}
                      </Typography>
                    )}
                  </Paper>
                ))}
              </Stack>
            </Collapse>
          </Box>
        )}

        {/* 时间戳 */}
        <Typography
          variant="caption"
          sx={{
            mt: 0.5,
            display: 'block',
            color: 'text.disabled',
            textAlign: isUser ? 'right' : 'left',
          }}
        >
          {new Date(message.timestamp).toLocaleTimeString('zh-CN', {
            hour: '2-digit',
            minute: '2-digit',
          })}
        </Typography>
      </Box>
    </Box>
  );
}

// 流式Markdown渲染组件
function StreamingMarkdown({ content }) {
  return (
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      rehypePlugins={[rehypeRaw, rehypeHighlight]}
      components={{
        // 自定义代码块渲染
        code({ node, inline, className, children, ...props }) {
          const match = /language-(\w+)/.exec(className || '');
          const language = match ? match[1] : '';

          if (!inline && language) {
            return (
              <Box
                component="code"
                className={className}
                sx={{
                  display: 'block',
                  p: 2,
                  borderRadius: 1,
                  backgroundColor: 'grey.900',
                  color: 'grey.100',
                  overflowX: 'auto',
                  fontSize: '0.875rem',
                  fontFamily: 'monospace',
                  my: 1,
                }}
              >
                {children}
              </Box>
            );
          }

          return (
            <code
              className={className}
              style={{
                backgroundColor: 'rgba(0,0,0,0.05)',
                padding: '2px 4px',
                borderRadius: '3px',
                fontFamily: 'monospace',
                fontSize: '0.875em',
              }}
            >
              {children}
            </code>
          );
        },
        // 自定义标题渲染
        h1: ({ children }) => (
          <Typography variant="h4" component="h1" sx={{ mt: 2, mb: 1, fontWeight: 600 }}>
            {children}
          </Typography>
        ),
        h2: ({ children }) => (
          <Typography variant="h5" component="h2" sx={{ mt: 2, mb: 1, fontWeight: 600 }}>
            {children}
          </Typography>
        ),
        h3: ({ children }) => (
          <Typography variant="h6" component="h3" sx={{ mt: 1.5, mb: 1, fontWeight: 600 }}>
            {children}
          </Typography>
        ),
        // 自定义段落渲染
        p: ({ children }) => (
          <Typography variant="body1" component="p" sx={{ mb: 1, lineHeight: 1.7 }}>
            {children}
          </Typography>
        ),
        // 自定义列表渲染
        ul: ({ children }) => (
          <Box component="ul" sx={{ mb: 1, pl: 3 }}>
            {children}
          </Box>
        ),
        ol: ({ children }) => (
          <Box component="ol" sx={{ mb: 1, pl: 3 }}>
            {children}
          </Box>
        ),
        li: ({ children }) => (
          <Typography component="li" variant="body1" sx={{ mb: 0.5 }}>
            {children}
          </Typography>
        ),
        // 自定义链接渲染
        a: ({ href, children }) => (
          <Typography
            component="a"
            href={href}
            sx={{
              color: 'primary.main',
              textDecoration: 'none',
              '&:hover': {
                textDecoration: 'underline',
              },
            }}
          >
            {children}
          </Typography>
        ),
        // 自定义引用块渲染
        blockquote: ({ children }) => (
          <Box
            sx={{
              borderLeft: 4,
              borderColor: 'primary.main',
              pl: 2,
              my: 1,
              fontStyle: 'italic',
              color: 'text.secondary',
            }}
          >
            {children}
          </Box>
        ),
        // 自定义表格渲染
        table: ({ children }) => (
          <Box
            sx={{
              width: '100%',
              overflowX: 'auto',
              my: 2,
              border: `1px solid ${'divider'}`,
              borderRadius: 1,
            }}
          >
            <table style={{ width: '100%', borderCollapse: 'collapse' }}>
              {children}
            </table>
          </Box>
        ),
        th: ({ children }) => (
          <th
            style={{
              padding: '8px 12px',
              textAlign: 'left',
              borderBottom: '2px solid #e0e0e0',
              fontWeight: 600,
              backgroundColor: '#f5f5f5',
            }}
          >
            {children}
          </th>
        ),
        td: ({ children }) => (
          <td
            style={{
              padding: '8px 12px',
              borderBottom: '1px solid #e0e0e0',
            }}
          >
            {children}
          </td>
        ),
      }}
    >
      {content}
    </ReactMarkdown>
  );
}

// 思考指示器
function ThinkingIndicator() {
  const theme = useTheme();

  return (
    <Box
      sx={{
        display: 'flex',
        alignItems: 'center',
        gap: 1,
        p: 2,
        borderRadius: 3,
        background: `linear-gradient(135deg, ${theme.palette.primary.main}10, ${theme.palette.secondary.main}10)`,
        border: `1px solid ${theme.palette.primary.main}30`,
        width: 'fit-content',
      }}
    >
      <Avatar
        sx={{
          width: 28,
          height: 28,
          background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
        }}
      >
        <BotIcon sx={{ fontSize: 16 }} />
      </Avatar>
      <Box sx={{ display: 'flex', gap: 0.5 }}>
        {[0, 1, 2].map((i) => (
          <Box
            key={i}
            sx={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              background: theme.palette.primary.light,
              animation: 'bounce 1.4s infinite ease-in-out',
              animationDelay: `${i * 0.16}s`,
              '@keyframes bounce': {
                '0%, 80%, 100%': { transform: 'scale(0)' },
                '40%': { transform: 'scale(1)' },
              },
            }}
          />
        ))}
      </Box>
    </Box>
  );
}

export default ChatInterface;
