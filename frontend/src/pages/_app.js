/**
 * RAG Knowledge Management System - App Entry Point
 * Next.js 14 Pages Router 标准实践
 * @vercel-react-best-practices: client-swr-dedup
 */

import React from 'react';
import '../styles/globals.css';
import { ThemeProvider } from '@mui/material/styles';
import CssBaseline from '@mui/material/CssBaseline';
import { createRAGTheme } from '../theme';
import { QueryProvider } from '../hooks/QueryProvider';

// 使用 Material-UI ThemeProvider 包裹整个应用
function MyApp({ Component, pageProps }) {
  const theme = React.useMemo(() => createRAGTheme('light'), []);

  return (
    <QueryProvider>
      <ThemeProvider theme={theme}>
        <CssBaseline />
        <Component {...pageProps} />
      </ThemeProvider>
    </QueryProvider>
  );
}

export default MyApp;
