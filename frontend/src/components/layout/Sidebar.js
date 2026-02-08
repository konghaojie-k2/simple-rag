/**
 * 侧边栏导航组件
 * 提供主菜单导航和知识库列表
 */

import { useState, useEffect } from 'react';
import {
  Box,
  Drawer,
  List,
  ListItem,
  ListItemButton,
  ListItemIcon,
  ListItemText,
  Typography,
  Divider,
  IconButton,
  Tooltip,
  Collapse,
  Badge,
} from '@mui/material';
import {
  Dashboard as DashboardIcon,
  Upload as UploadIcon,
  Chat as ChatIcon,
  Folder as FolderIcon,
  ExpandLess,
  ExpandMore,
  Add as AddIcon,
} from '@mui/icons-material';
import { useRouter } from 'next/router';
import { getKnowledgeBases } from '../../services/api';
import { useTheme } from '@mui/material/styles';
import { DatabaseIcon, SettingsGearsIcon } from '../icons/CustomIcons';

const DRAWER_WIDTH = 280;

const navigationItems = [
  {
    id: 'dashboard',
    label: '仪表盘',
    icon: <DashboardIcon />,
    path: '/dashboard',
  },
  {
    id: 'upload',
    label: '文件上传',
    icon: <UploadIcon />,
    path: '/upload',
  },
  {
    id: 'query',
    label: '智能查询',
    icon: <ChatIcon />,
    path: '/query',
  },
  {
    id: 'documents',
    label: '文档管理',
    icon: <FolderIcon />,
    path: '/documents',
  },
];

function Sidebar({
  open = true,
  onClose,
  currentView = 'dashboard',
  currentKB = null,
  onKBChange,
  onViewChange,
}) {
  const theme = useTheme();
  const router = useRouter();
  const [kbList, setKbList] = useState([]);
  const [kbExpanded, setKbExpanded] = useState(true);
  const [loading, setLoading] = useState(false);

  // 加载知识库列表
  useEffect(() => {
    loadKnowledgeBases();
  }, []);

  const loadKnowledgeBases = async () => {
    setLoading(true);
    try {
      const data = await getKnowledgeBases();
      setKbList(data.knowledge_bases || []);
    } catch (error) {
      console.error('Failed to load knowledge bases:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleNavigation = (item) => {
    // 使用Next.js路由进行导航
    router.push(item.path);
    if (onViewChange) {
      onViewChange(item.id);
    }
    if (onClose) onClose();
  };

  const handleKBSelect = (kb) => {
    if (onKBChange) {
      onKBChange(kb);
    }
  };

  const drawerContent = (
    <Box
      sx={{
        width: DRAWER_WIDTH,
        height: '100%',
        display: 'flex',
        flexDirection: 'column',
        background: `linear-gradient(180deg, ${theme.palette.background.paper} 0%, ${theme.palette.background.elevated} 100%)`,
      }}
    >
      {/* Logo区域 */}
      <Box
        sx={{
          p: 3,
          display: 'flex',
          alignItems: 'center',
          gap: 2,
          borderBottom: `1px solid ${theme.palette.divider}`,
        }}
      >
        <Box
          sx={{
            width: 48,
            height: 48,
            borderRadius: 2,
            background: `linear-gradient(135deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            boxShadow: `0 0 30px ${theme.palette.primary.main}40`,
          }}
        >
          <DatabaseIcon sx={{ fontSize: 28, color: '#fff' }} />
        </Box>
        <Box>
          <Typography
            variant="h6"
            sx={{
              fontWeight: 700,
              background: `linear-gradient(135deg, ${theme.palette.primary.light}, ${theme.palette.secondary.light})`,
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text',
            }}
          >
            RAG Lab
          </Typography>
          <Typography
            variant="caption"
            sx={{ color: 'text.secondary' }}
          >
            知识管理系统
          </Typography>
        </Box>
      </Box>

      {/* 主导航 */}
      <Box sx={{ flex: 0, overflow: 'auto' }}>
        <List sx={{ px: 2, py: 1 }}>
          <Typography
            variant="caption"
            sx={{
              px: 2,
              py: 1,
              color: 'text.secondary',
              textTransform: 'uppercase',
              letterSpacing: 1,
              fontWeight: 500,
            }}
          >
            主菜单
          </Typography>
          {navigationItems.map((item) => (
            <ListItem
              key={item.id}
              disablePadding
              sx={{ mb: 0.5 }}
            >
              <ListItemButton
                onClick={() => handleNavigation(item)}
                selected={currentView === item.id}
                sx={{
                  borderRadius: 2,
                  '&.Mui-selected': {
                    background: `${theme.palette.primary.main}15`,
                    '&:hover': {
                      background: `${theme.palette.primary.main}25`,
                    },
                  },
                  '&:hover': {
                    background: 'action.hover',
                  },
                }}
              >
                <ListItemIcon
                  sx={{
                    color: currentView === item.id ? 'primary.light' : 'text.secondary',
                  }}
                >
                  {item.icon}
                </ListItemIcon>
                <ListItemText
                  primary={item.label}
                  sx={{
                    '& .MuiTypography-root': {
                      fontWeight: currentView === item.id ? 600 : 400,
                      color: currentView === item.id ? 'text.primary' : 'text.secondary',
                    },
                  }}
                />
              </ListItemButton>
            </ListItem>
          ))}
        </List>

        <Divider sx={{ mx: 2, my: 2 }} />

        {/* 知识库列表 */}
        <List sx={{ px: 2, py: 1 }}>
          <Box
            sx={{
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
              px: 2,
              py: 1,
            }}
          >
            <Typography
              variant="caption"
              sx={{
                color: 'text.secondary',
                textTransform: 'uppercase',
                letterSpacing: 1,
                fontWeight: 500,
              }}
            >
              知识库
            </Typography>
            <Tooltip title="新建知识库">
              <IconButton
                size="small"
                sx={{
                  color: 'primary.light',
                  '&:hover': {
                    background: `${theme.palette.primary.main}20`,
                  },
                }}
              >
                <AddIcon fontSize="small" />
              </IconButton>
            </Tooltip>
          </Box>

          {kbList.length > 0 && (
            <Collapse in={kbExpanded} timeout="auto" unmountOnExit>
              {kbList.map((kb) => (
                <ListItem
                  key={kb.name}
                  disablePadding
                  sx={{ mb: 0.5 }}
                >
                  <ListItemButton
                    onClick={() => handleKBSelect(kb)}
                    selected={currentKB?.name === kb.name}
                    sx={{
                      borderRadius: 2,
                      pl: 3,
                      '&.Mui-selected': {
                        background: `${theme.palette.secondary.main}15`,
                        '&:hover': {
                          background: `${theme.palette.secondary.main}25`,
                        },
                      },
                      '&:hover': {
                        background: 'action.hover',
                      },
                    }}
                  >
                    <ListItemIcon
                      sx={{
                        color: currentKB?.name === kb.name ? 'secondary.light' : 'text.secondary',
                      }}
                    >
                      <FolderIcon fontSize="small" />
                    </ListItemIcon>
                    <ListItemText
                      primary={
                        <Typography
                          variant="body2"
                          sx={{
                            fontFamily: 'monospace',
                            fontWeight: currentKB?.name === kb.name ? 600 : 400,
                            color: currentKB?.name === kb.name ? 'text.primary' : 'text.secondary',
                          }}
                        >
                          {kb.name}
                        </Typography>
                      }
                    />
                    <Badge
                      badgeContent={kb.document_count || 0}
                      color="primary"
                      sx={{
                        '& .MuiBadge-badge': {
                          fontSize: '0.65rem',
                          height: 16,
                          minWidth: 16,
                        },
                      }}
                    />
                  </ListItemButton>
                </ListItem>
              ))}
            </Collapse>
          )}

          {loading && (
            <Box sx={{ px: 2, py: 1 }}>
              <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                加载中...
              </Typography>
            </Box>
          )}

          {!loading && kbList.length === 0 && (
            <Box sx={{ px: 2, py: 1 }}>
              <Typography variant="body2" sx={{ color: 'text.secondary' }}>
                暂无知识库
              </Typography>
            </Box>
          )}
        </List>
      </Box>

      {/* 底部信息 */}
      <Box
        sx={{
          p: 2,
          borderTop: `1px solid ${theme.palette.divider}`,
          background: `${theme.palette.background.elevated}`,
        }}
      >
        <Box
          sx={{
            display: 'flex',
            alignItems: 'center',
            gap: 1,
            px: 1,
            py: 0.5,
            borderRadius: 1,
          }}
        >
          <Box
            sx={{
              width: 8,
              height: 8,
              borderRadius: '50%',
              background: theme.palette.success.main,
              animation: 'pulse 2s infinite',
              '@keyframes pulse': {
                '0%, 100%': { opacity: 1 },
                '50%': { opacity: 0.5 },
              },
            }}
          />
          <Typography variant="caption" sx={{ color: 'text.secondary' }}>
            API 已连接
          </Typography>
        </Box>
      </Box>
    </Box>
  );

  return (
    <>
      {/* 移动端覆盖式抽屉 */}
      <Drawer
        variant="temporary"
        open={open}
        onClose={onClose}
        ModalProps={{ keepMounted: true }}
        sx={{
          display: { xs: 'block', lg: 'none' },
          '& .MuiDrawer-paper': {
            boxSizing: 'border-box',
            width: DRAWER_WIDTH,
          },
        }}
      >
        {drawerContent}
      </Drawer>

      {/* 桌面端固定式抽屉 */}
      <Drawer
        variant="persistent"
        open={open}
        sx={{
          display: { xs: 'none', lg: 'block' },
          '& .MuiDrawer-paper': {
            boxSizing: 'border-box',
            width: DRAWER_WIDTH,
            borderRight: `1px solid ${theme.palette.divider}`,
          },
        }}
      >
        {drawerContent}
      </Drawer>
    </>
  );
}

export default Sidebar;
