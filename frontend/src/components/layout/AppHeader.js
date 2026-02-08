/**
 * 应用顶部栏组件
 * 包含标题、搜索、用户操作等
 */

import { useState } from 'react';
import {
  Box,
  AppBar,
  Toolbar,
  Typography,
  IconButton,
  Badge,
  Menu,
  MenuItem,
  Divider,
  Avatar,
  TextField,
  InputAdornment,
  Tooltip,
  Button,
} from '@mui/material';
import {
  Menu as MenuIcon,
  Search as SearchIcon,
  Notifications as NotificationsIcon,
  AccountCircle,
  Settings as SettingsIcon,
  Brightness4,
  Brightness7,
  Refresh,
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';
import { useRouter } from 'next/navigation';

function AppHeader({
  sidebarOpen = true,
  onSidebarToggle,
  title = 'RAG 知识管理系统',
  mode = 'dark',
  onThemeToggle,
}) {
  const theme = useTheme();
  const router = useRouter();
  const [anchorEl, setAnchorEl] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [searchOpen, setSearchOpen] = useState(false);

  const handleMenuOpen = (event) => {
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleSearch = (e) => {
    if (e.key === 'Enter' && searchQuery.trim()) {
      // 跳转到查询页面
      router.push(`/query?q=${encodeURIComponent(searchQuery)}`);
      setSearchOpen(false);
      setSearchQuery('');
    }
  };

  return (
    <AppBar
      position="fixed"
      elevation={0}
      sx={{
        width: { lg: `calc(100% - ${sidebarOpen ? 280 : 0}px)` },
        ml: { lg: sidebarOpen ? '280px' : 0 },
        background: `rgba(${theme.palette.background.default}, 0.8)`,
        backdropFilter: 'blur(10px)',
        borderBottom: `1px solid ${theme.palette.divider}`,
        zIndex: theme.zIndex.drawer + 1,
        transition: 'width 0.3s ease, margin-left 0.3s ease',
      }}
    >
      <Toolbar>
        {/* 移动端菜单按钮 */}
        <IconButton
          color="inherit"
          aria-label="open drawer"
          edge="start"
          onClick={onSidebarToggle}
          sx={{ mr: 2, display: { lg: 'none' } }}
        >
          <MenuIcon />
        </IconButton>

        {/* 标题 */}
        <Typography
          variant="h6"
          noWrap
          component="div"
          sx={{
            flexGrow: 0,
            mr: 3,
            background: `linear-gradient(135deg, ${theme.palette.primary.light}, ${theme.palette.secondary.light})`,
            WebkitBackgroundClip: 'text',
            WebkitTextFillColor: 'transparent',
            backgroundClip: 'text',
            fontWeight: 700,
          }}
        >
          {title}
        </Typography>

        {/* 当前知识库指示器 */}
        {currentKB && (
          <Box
            sx={{
              display: { xs: 'none', md: 'flex' },
              alignItems: 'center',
              gap: 1,
              px: 2,
              py: 1,
              borderRadius: 2,
              background: `${theme.palette.primary.main}15`,
              border: `1px solid ${theme.palette.primary.main}30`,
            }}
          >
            <Box
              sx={{
                width: 8,
                height: 8,
                borderRadius: '50%',
                background: theme.palette.primary.main,
              }}
            />
            <Typography variant="body2" sx={{ fontFamily: 'monospace' }}>
              {currentKB}
            </Typography>
          </Box>
        )}

        {/* 搜索框 */}
        <Box sx={{ flexGrow: 1, display: { xs: 'none', md: 'block' }, maxWidth: 600 }}>
          {searchOpen ? (
            <TextField
              fullWidth
              size="small"
              placeholder="搜索知识库..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={handleSearch}
              autoFocus
              InputProps={{
                startAdornment: (
                  <InputAdornment position="start">
                    <SearchIcon />
                  </InputAdornment>
                ),
                endAdornment: (
                  <InputAdornment position="end">
                    <IconButton
                      size="small"
                      onClick={() => {
                        setSearchOpen(false);
                        setSearchQuery('');
                      }}
                    >
                      ✕
                    </IconButton>
                  </InputAdornment>
                ),
              }}
              sx={{
                '& .MuiOutlinedInput-root': {
                  borderRadius: 3,
                  background: theme.palette.background.elevated,
                  '&:hover': {
                    '& .MuiOutlinedInput-notchedOutline': {
                      borderColor: theme.palette.primary.light,
                    },
                  },
                },
              }}
            />
          ) : (
            <Button
              variant="outlined"
              startIcon={<SearchIcon />}
              onClick={() => setSearchOpen(true)}
              sx={{
                borderRadius: 3,
                borderColor: theme.palette.divider,
                color: 'text.secondary',
                '&:hover': {
                  borderColor: theme.palette.primary.light,
                  background: `${theme.palette.primary.main}10`,
                },
              }}
            >
              搜索知识库...
            </Button>
          )}
        </Box>

        {/* 右侧操作 */}
        <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
          {/* 刷新按钮 */}
          <Tooltip title="刷新数据">
            <IconButton color="inherit">
              <Refresh />
            </IconButton>
          </Tooltip>

          {/* 主题切换 */}
          <Tooltip title={mode === 'dark' ? '切换到浅色模式' : '切换到深色模式'}>
            <IconButton color="inherit" onClick={onThemeToggle}>
              {mode === 'dark' ? <Brightness7 /> : <Brightness4 />}
            </IconButton>
          </Tooltip>

          {/* 通知 */}
          <Tooltip title="通知">
            <IconButton color="inherit">
              <Badge badgeContent={3} color="error">
                <NotificationsIcon />
              </Badge>
            </IconButton>
          </Tooltip>

          {/* 用户菜单 */}
          <Tooltip title="用户设置">
            <IconButton
              color="inherit"
              onClick={handleMenuOpen}
              sx={{ ml: 1 }}
            >
              <AccountCircle />
            </IconButton>
          </Tooltip>
        </Box>
      </Toolbar>

      {/* 用户下拉菜单 */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
        anchorOrigin={{
          vertical: 'bottom',
          horizontal: 'right',
        }}
        transformOrigin={{
          vertical: 'top',
          horizontal: 'right',
        }}
        PaperProps={{
          sx: {
            width: 200,
            borderRadius: 2,
            border: `1px solid ${theme.palette.divider}`,
          },
        }}
      >
        <MenuItem onClick={handleMenuClose}>
          <AccountCircle sx={{ mr: 2 }} />
          个人资料
        </MenuItem>
        <MenuItem onClick={handleMenuClose}>
          <SettingsIcon sx={{ mr: 2 }} />
          设置
        </MenuItem>
        <Divider />
        <MenuItem onClick={handleMenuClose}>
          退出登录
        </MenuItem>
      </Menu>
    </AppBar>
  );
}

export default AppHeader;
