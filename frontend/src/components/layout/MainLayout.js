/**
 * 主布局组件
 * 整合侧边栏、顶部栏和内容区
 */

import { useState } from 'react';
import { Box, CssBaseline } from '@mui/material';
import { useCustomTheme } from '../../theme';
import Sidebar from './Sidebar';
import AppHeader from './AppHeader';

function MainLayout({ children, defaultView = 'dashboard' }) {
  const { mode, toggleTheme } = useCustomTheme();
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [currentView, setCurrentView] = useState(defaultView);
  const [currentKB, setCurrentKB] = useState(null);

  const handleSidebarToggle = () => {
    setSidebarOpen(!sidebarOpen);
  };

  const handleKBChange = (kb) => {
    setCurrentKB(kb);
  };

  return (
    <Box sx={{ display: 'flex', minHeight: '100vh' }}>
      <CssBaseline />

      {/* 侧边栏 */}
      <Sidebar
        open={sidebarOpen}
        onClose={() => setSidebarOpen(false)}
        currentView={currentView}
        currentKB={currentKB}
        onKBChange={handleKBChange}
      />

      {/* 主内容区 */}
      <Box
        component="main"
        sx={{
          flexGrow: 1,
          display: 'flex',
          flexDirection: 'column',
          minHeight: '100vh',
        }}
      >
        {/* 顶部栏 */}
        <AppHeader
          sidebarOpen={sidebarOpen}
          onSidebarToggle={handleSidebarToggle}
          title={getViewTitle(currentView)}
          mode={mode}
          onThemeToggle={toggleTheme}
          currentKB={currentKB?.name}
        />

        {/* 内容区域 */}
        <Box
          sx={{
            flexGrow: 1,
            p: 3,
            overflow: 'auto',
            mt: '64px', // AppBar高度
          }}
        >
          {typeof children === 'function'
            ? children({
                currentView,
                setCurrentView,
                currentKB,
                setCurrentKB,
              })
            : children}
        </Box>
      </Box>
    </Box>
  );
}

function getViewTitle(view) {
  const titles = {
    dashboard: '仪表盘',
    upload: '文件上传',
    query: '智能查询',
    documents: '文档管理',
    settings: '设置',
  };
  return titles[view] || 'RAG 知识管理系统';
}

export default MainLayout;
