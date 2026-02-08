/**
 * RAG Knowledge Management System - Home Page
 * 精致的学术研究美学 - 干净、专注、有层次感
 * @vercel-react-best-practices: rerender-hoist-static, bundle-dynamic-imports
 */

import React, { useMemo } from 'react';
import dynamic from 'next/dynamic';
import { Box, Container, Typography, Button, Stack } from '@mui/material';
import { useRouter } from 'next/router';
import { designPalette } from '../theme';

// @vercel-react-best-practices: rerender-hoist-static
// Hoist static components to module level to avoid recreation on each render

// 微妙的背景纹理
function SubtleBackgroundPattern() {
  return (
    <Box
      sx={{
        position: 'fixed',
        top: 0,
        left: 0,
        right: 0,
        bottom: 0,
        pointerEvents: 'none',
        opacity: 0.03,
        zIndex: 0,
        backgroundImage: `
          radial-gradient(circle at 20% 30%, ${designPalette.primary.main} 1px, transparent 1px),
          radial-gradient(circle at 80% 70%, ${designPalette.primary.main} 1px, transparent 1px)
        `,
        backgroundSize: '60px 60px',
      }}
    />
  );
}

// 呼吸动画的装饰圆点
function BreathingDots() {
  return (
    <Box
      sx={{
        position: 'fixed',
        top: '10%',
        right: '15%',
        width: 300,
        height: 300,
        pointerEvents: 'none',
        zIndex: 0,
        opacity: 0.4,
      }}
    >
      <Box
        sx={{
          position: 'absolute',
          width: '100%',
          height: '100%',
          borderRadius: '50%',
          background: `radial-gradient(circle, ${designPalette.accent.light}40, transparent 70%)`,
          animation: 'breathe 8s ease-in-out infinite',
          '@keyframes breathe': {
            '0%, 100%': {
              transform: 'scale(1)',
              opacity: 0.3,
            },
            '50%': {
              transform: 'scale(1.2)',
              opacity: 0.5,
            },
          },
        }}
      />
      <Box
        sx={{
          position: 'absolute',
          top: '20%',
          left: '20%',
          width: '60%',
          height: '60%',
          borderRadius: '50%',
          background: `radial-gradient(circle, ${designPalette.success.light}30, transparent 70%)`,
          animation: 'breathe 10s ease-in-out infinite 2s',
        }}
      />
    </Box>
  );
}

// Feature cards data - defined outside component to avoid recreation
const FEATURE_CARDS = [
  { number: '01', title: '多知识库', description: '独立管理多个知识领域', delay: '0.3s' },
  { number: '02', title: '智能处理', description: '自动分块与向量化', delay: '0.4s' },
  { number: '03', title: '语义检索', description: '基于向量相似度搜索', delay: '0.5s' },
  { number: '04', title: '智能问答', description: 'RAG 增强的对话系统', delay: '0.6s' },
];

const TECH_STACK = ['Next.js 14', 'React 18', 'Material-UI', 'SQLite-Vec', 'LangChain', 'FastAPI'];

// @vercel-react-best-practices: rerender-memo
// Memoize feature cards rendering
function FeatureCards() {
  return (
    <Box
      sx={{
        display: 'grid',
        gridTemplateColumns: {
          xs: '1fr',
          sm: 'repeat(2, 1fr)',
          md: 'repeat(4, 1fr)',
        },
        gap: 3,
        maxWidth: 1200,
        mx: 'auto',
      }}
    >
      {FEATURE_CARDS.map((feature) => (
        <Box
          key={feature.number}
          sx={{
            p: 3,
            borderRadius: 3,
            backgroundColor: designPalette.background.card,
            border: `1px solid ${designPalette.divider}`,
            transition: 'all 0.3s cubic-bezier(0.25, 0.1, 0.25, 1)',
            animation: `slideInUp 0.8s ease-out ${feature.delay} both`,
            '&:hover': {
              borderColor: designPalette.primary.main,
              transform: 'translateY(-4px)',
              boxShadow: designPalette.shadow.medium,
            },
          }}
        >
          <Typography
            variant="caption"
            sx={{
              display: 'block',
              mb: 2,
              color: designPalette.accent.dark,
              fontFamily: 'monospace',
              letterSpacing: '0.1em',
            }}
          >
            {feature.number}
          </Typography>
          <Typography
            variant="h6"
            sx={{
              mb: 1,
              color: designPalette.text.primary,
            }}
          >
            {feature.title}
          </Typography>
          <Typography
            variant="body2"
            sx={{
              color: designPalette.text.tertiary,
            }}
          >
            {feature.description}
          </Typography>
        </Box>
      ))}
    </Box>
  );
}

// @vercel-react-best-practices: rerender-memo
// Memoize tech stack rendering
function TechStack() {
  return (
    <Stack
      direction="row"
      spacing={2}
      justifyContent="center"
      flexWrap="wrap"
    >
      {TECH_STACK.map((tech) => (
        <Box
          key={tech}
          sx={{
            px: 2.5,
            py: 1,
            borderRadius: '100px',
            backgroundColor: designPalette.background.card,
            border: `1px solid ${designPalette.divider}`,
            transition: 'all 0.2s ease',
            '&:hover': {
              borderColor: designPalette.primary.main,
              backgroundColor: `${designPalette.primary.main}08`,
            },
          }}
        >
          <Typography
            variant="body2"
            sx={{
              color: designPalette.text.secondary,
              fontWeight: 500,
            }}
          >
            {tech}
          </Typography>
        </Box>
      ))}
    </Stack>
  );
}

// ==================== 主要页面内容 ====================

export default function HomePage() {
  const router = useRouter();

  return (
    <Box
      sx={{
        position: 'relative',
        minHeight: '100vh',
        display: 'flex',
        flexDirection: 'column',
        background: designPalette.background.primary,
      }}
    >
      <SubtleBackgroundPattern />
      <BreathingDots />

      {/* 主要内容区 */}
      <Container
        maxWidth="lg"
        sx={{
          position: 'relative',
          zIndex: 1,
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          py: 8,
        }}
      >
        {/* Hero 区域 */}
        <Box
          sx={{
            textAlign: 'center',
            maxWidth: 800,
            mx: 'auto',
            mb: 12,
          }}
        >
          {/* 装饰性标签 */}
          <Box
            sx={{
              display: 'inline-block',
              px: 2,
              py: 0.75,
              mb: 4,
              borderRadius: '100px',
              backgroundColor: `${designPalette.accent.main}10`,
              border: `1px solid ${designPalette.accent.main}30`,
              animation: 'fadeIn 1s ease-out',
            }}
          >
            <Typography
              variant="caption"
              sx={{
                textTransform: 'uppercase',
                letterSpacing: '0.15em',
                fontWeight: 600,
                color: designPalette.accent.dark,
              }}
            >
              Knowledge Management
            </Typography>
          </Box>

          {/* 主标题 */}
          <Typography
            variant="h1"
            sx={{
              mb: 3,
              background: `linear-gradient(135deg, ${designPalette.text.primary} 0%, ${designPalette.primary.main} 100%)`,
              WebkitBackgroundClip: 'text',
              WebkitTextFillColor: 'transparent',
              backgroundClip: 'text',
              animation: 'slideInUp 0.8s ease-out',
            }}
          >
            RAG 知识管理系统
          </Typography>

          {/* 副标题 */}
          <Typography
            variant="h5"
            sx={{
              mb: 6,
              color: designPalette.text.secondary,
              fontWeight: 400,
              maxWidth: 600,
              mx: 'auto',
              lineHeight: 1.8,
              animation: 'slideInUp 0.8s ease-out 0.1s both',
            }}
          >
            基于 SQLite + LangChain 的智能知识管理和问答系统
            <br />
            优雅地组织文档，快速地发现洞察
          </Typography>

          {/* 行动按钮 */}
          <Stack
            direction="row"
            spacing={2}
            justifyContent="center"
            sx={{
              animation: 'slideInUp 0.8s ease-out 0.2s both',
            }}
          >
            <Button
              variant="contained"
              size="large"
              onClick={() => router.push('/dashboard')}
              sx={{
                px: 4,
                py: 1.5,
                backgroundColor: designPalette.primary.main,
                '&:hover': {
                  backgroundColor: designPalette.primary.dark,
                },
              }}
            >
              进入仪表盘
            </Button>
            <Button
              variant="outlined"
              size="large"
              onClick={() => router.push('/upload')}
              sx={{
                px: 4,
                py: 1.5,
                borderColor: designPalette.text.tertiary,
                color: designPalette.text.primary,
                '&:hover': {
                  borderColor: designPalette.primary.main,
                  backgroundColor: `${designPalette.primary.main}08`,
                },
              }}
            >
              上传文档
            </Button>
          </Stack>
        </Box>

        {/* 功能卡片 */}
        <FeatureCards />

        {/* 技术栈展示 */}
        <Box
          sx={{
            mt: 12,
            textAlign: 'center',
            animation: 'fadeIn 1s ease-out 0.8s both',
          }}
        >
          <Typography
            variant="caption"
            sx={{
              display: 'block',
              mb: 4,
              textTransform: 'uppercase',
              letterSpacing: '0.15em',
              color: designPalette.text.tertiary,
            }}
          >
            Powered by
          </Typography>
          <TechStack />
        </Box>
      </Container>

      {/* 页脚 */}
      <Box
        component="footer"
        sx={{
          py: 3,
          textAlign: 'center',
          borderTop: `1px solid ${designPalette.divider}`,
        }}
      >
        <Typography
          variant="caption"
          sx={{
            color: designPalette.text.tertiary,
          }}
        >
          © 2025 RAG Knowledge Management System
        </Typography>
      </Box>
    </Box>
  );
}
