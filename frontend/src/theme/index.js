/**
 * RAG Knowledge Management System - Design Theme
 * 精致的学术研究美学 - 干净、专注、有层次感
 */

import { createContext, useContext, useState, useMemo } from 'react';
import { createTheme } from '@mui/material/styles';

// ==================== 设计色彩系统 ====================
// 采用温暖的纸色调为主，搭配深色文字和微妙强调色
const designPalette = {
  // 主色 - 深靛蓝（代表知识与深度）
  primary: {
    main: '#2D3748',
    light: '#4A5568',
    dark: '#1A202C',
  },

  // 强调色 - 琥珀金（代表洞察与发现）
  accent: {
    main: '#D69E2E',
    light: '#ECC94B',
    dark: '#B7791F',
  },

  // 成功色 - 青绿（代表确认与完成）
  success: {
    main: '#38B2AC',
    light: '#4FD1C5',
    dark: '#319795',
  },

  // 背景色系统 - 温暖的纸色调
  background: {
    // 主背景 - 米白色
    primary: '#FDFBF7',
    // 卡片背景 - 纯白带微暖
    card: '#FFFFFF',
    // 悬浮层 - 半透明白
    overlay: 'rgba(255, 255, 255, 0.95)',
  },

  // 文字色系统 - 高对比度
  text: {
    // 主文字 - 深灰蓝
    primary: '#1A202C',
    // 次要文字 - 中灰
    secondary: '#4A5568',
    // 辅助文字 - 浅灰
    tertiary: '#718096',
  },

  // 分割线 - 极浅灰
  divider: '#E2E8F0',

  // 阴影 - 柔和多层
  shadow: {
    light: '0 1px 3px rgba(0, 0, 0, 0.04), 0 1px 2px rgba(0, 0, 0, 0.02)',
    medium: '0 4px 6px rgba(0, 0, 0, 0.05), 0 2px 4px rgba(0, 0, 0, 0.03)',
    heavy: '0 10px 25px rgba(0, 0, 0, 0.08), 0 6px 10px rgba(0, 0, 0, 0.04)',
  },
};

// ==================== 字体系统 ====================
// 使用精心挑选的字体组合
const typography = {
  // 标题字体 - 优雅的衬线体
  heading: {
    fontFamily: '"Crimson Pro", "Noto Serif SC", "Georgia", serif',
    fontWeight: 600,
  },

  // 正文字体 - 清晰的无衬线体
  body: {
    fontFamily: '"Source Sans Pro", "Noto Sans SC", system-ui, sans-serif',
    fontWeight: 400,
  },

  // 代码字体 - 等宽字体
  mono: {
    fontFamily: '"JetBrains Mono", "Fira Code", monospace',
  },
};

// ==================== 主题配置 ====================
const createRAGTheme = (mode = 'light') => createTheme({
  palette: {
    mode,
    primary: designPalette.primary,
    secondary: designPalette.accent,
    success: designPalette.success,
    background: {
      default: designPalette.background.primary,
      paper: designPalette.background.card,
    },
    text: {
      primary: designPalette.text.primary,
      secondary: designPalette.text.secondary,
    },
    divider: designPalette.divider,
  },

  typography: {
    fontFamily: typography.body.fontFamily,
    h1: {
      ...typography.heading,
      fontSize: '2.5rem',
      fontWeight: 700,
      letterSpacing: '-0.02em',
    },
    h2: {
      ...typography.heading,
      fontSize: '2rem',
      fontWeight: 600,
      letterSpacing: '-0.015em',
    },
    h3: {
      ...typography.heading,
      fontSize: '1.5rem',
      fontWeight: 600,
    },
    h4: {
      ...typography.heading,
      fontSize: '1.25rem',
      fontWeight: 600,
    },
    h5: {
      ...typography.body,
      fontSize: '1.125rem',
      fontWeight: 600,
    },
    h6: {
      ...typography.body,
      fontSize: '1rem',
      fontWeight: 600,
    },
    body1: {
      ...typography.body,
      fontSize: '1rem',
      lineHeight: 1.7,
    },
    body2: {
      ...typography.body,
      fontSize: '0.875rem',
      lineHeight: 1.6,
    },
    button: {
      ...typography.body,
      fontWeight: 600,
      textTransform: 'none',
      letterSpacing: '0.01em',
    },
    caption: {
      ...typography.body,
      fontSize: '0.75rem',
    },
    mono: {
      ...typography.mono,
    },
  },

  shape: {
    borderRadius: 8,
  },

  shadows: [
    'none',
    designPalette.shadow.light,
    designPalette.shadow.medium,
    designPalette.shadow.heavy,
    designPalette.shadow.heavy,
  ],

  transitions: {
    duration: {
      shortest: 150,
      shorter: 200,
      short: 250,
      standard: 300,
      complex: 350,
    },
    easing: {
      sharp: 'cubic-bezier(0.4, 0, 0.2, 1)',
      smooth: 'cubic-bezier(0.25, 0.1, 0.25, 1)',
    },
  },

  components: {
    // ==================== 按钮组件 ====================
    MuiButton: {
      styleOverrides: {
        root: {
          borderRadius: 8,
          fontWeight: 600,
          letterSpacing: '0.01em',
          transition: 'all 0.2s cubic-bezier(0.25, 0.1, 0.25, 1)',
          '&:hover': {
            transform: 'translateY(-1px)',
          },
          '&:active': {
            transform: 'translateY(0)',
          },
        },
        contained: {
          boxShadow: designPalette.shadow.light,
          '&:hover': {
            boxShadow: designPalette.shadow.medium,
          },
        },
        outlined: {
          borderWidth: 1.5,
          '&:hover': {
            borderWidth: 1.5,
            backgroundColor: 'rgba(45, 55, 72, 0.04)',
          },
        },
        text: {
          '&:hover': {
            backgroundColor: 'rgba(45, 55, 72, 0.04)',
          },
        },
      },
    },

    // ==================== 卡片组件 ====================
    MuiCard: {
      styleOverrides: {
        root: {
          borderRadius: 12,
          boxShadow: designPalette.shadow.light,
          transition: 'all 0.3s cubic-bezier(0.25, 0.1, 0.25, 1)',
          '&:hover': {
            boxShadow: designPalette.shadow.medium,
            transform: 'translateY(-2px)',
          },
        },
      },
    },

    // ==================== 输入框组件 ====================
    MuiTextField: {
      styleOverrides: {
        root: {
          '& .MuiOutlinedInput-root': {
            borderRadius: 8,
            transition: 'all 0.2s ease',
            '&:hover': {
              '& .MuiOutlinedInput-notchedOutline': {
                borderColor: designPalette.text.tertiary,
              },
            },
            '&.Mui-focused': {
              '& .MuiOutlinedInput-notchedOutline': {
                borderWidth: 1.5,
              },
            },
          },
        },
      },
    },

    // ==================== 对话框组件 ====================
    MuiDialog: {
      styleOverrides: {
        paper: {
          borderRadius: 16,
          boxShadow: designPalette.shadow.heavy,
        },
      },
    },

    // ==================== 纸张组件 ====================
    MuiPaper: {
      styleOverrides: {
        root: {
          backgroundImage: 'none',
        },
        elevation1: {
          boxShadow: designPalette.shadow.light,
        },
        elevation2: {
          boxShadow: designPalette.shadow.medium,
        },
      },
    },

    // ==================== 芯片组件 ====================
    MuiChip: {
      styleOverrides: {
        root: {
          borderRadius: 6,
          fontWeight: 500,
        },
      },
    },
  },
});

// ==================== 主题上下文 ====================
const ThemeContext = createContext(undefined);

export function RAGThemeProvider({ children }) {
  const [mode, setMode] = useState('light');

  const theme = useMemo(() => createRAGTheme(mode), [mode]);

  const toggleTheme = () => {
    setMode((prev) => (prev === 'light' ? 'dark' : 'light'));
  };

  const value = useMemo(() => ({
    theme,
    mode,
    toggleTheme,
  }), [theme, mode]);

  return (
    <ThemeContext.Provider value={value}>
      {children}
    </ThemeContext.Provider>
  );
}

export function useRAGTheme() {
  const context = useContext(ThemeContext);
  if (!context) {
    throw new Error('useRAGTheme must be used within RAGThemeProvider');
  }
  return context;
}

export { designPalette, typography, createRAGTheme };
export default createRAGTheme;
