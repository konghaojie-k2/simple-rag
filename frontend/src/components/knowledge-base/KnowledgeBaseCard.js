/**
 * 知识库卡片组件
 * 展示知识库信息和统计
 */

import { useState } from 'react';
import {
  Card,
  CardContent,
  CardActions,
  Typography,
  Box,
  IconButton,
  Chip,
  Menu,
  MenuItem,
  Divider,
  Tooltip,
} from '@mui/material';
import {
  MoreVert as MoreVertIcon,
  Delete as DeleteIcon,
  Edit as EditIcon,
  Folder as FolderIcon,
} from '@mui/icons-material';
import { useTheme } from '@mui/material/styles';
import { formatDistanceToNow } from 'date-fns';
import { zhCN } from 'date-fns/locale';

function KnowledgeBaseCard({
  knowledgeBase,
  onClick,
  onEdit,
  onDelete,
}) {
  const theme = useTheme();
  const [anchorEl, setAnchorEl] = useState(null);
  const [hovered, setHovered] = useState(false);

  const handleMenuOpen = (event) => {
    event.stopPropagation();
    setAnchorEl(event.currentTarget);
  };

  const handleMenuClose = () => {
    setAnchorEl(null);
  };

  const handleDelete = () => {
    handleMenuClose();
    if (window.confirm(`确定要删除知识库 "${knowledgeBase.name}" 吗？`)) {
      onDelete?.(knowledgeBase);
    }
  };

  const handleEdit = () => {
    handleMenuClose();
    onEdit?.(knowledgeBase);
  };

  return (
    <Card
      onClick={onClick}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      sx={{
        height: '100%',
        cursor: 'pointer',
        position: 'relative',
        overflow: 'visible',
        '::before': {
          content: '""',
          position: 'absolute',
          left: 0,
          top: 0,
          bottom: 0,
          width: 4,
          background: `linear-gradient(180deg, ${theme.palette.primary.main}, ${theme.palette.secondary.main})`,
          opacity: hovered ? 1 : 0,
          transition: 'opacity 0.3s ease',
        },
        transform: hovered ? 'translateY(-4px)' : 'translateY(0)',
        transition: 'transform 0.3s ease, box-shadow 0.3s ease',
      }}
    >
      <CardContent>
        {/* 图标和名称 */}
        <Box sx={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', mb: 2 }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
            <Box
              sx={{
                width: 48,
                height: 48,
                borderRadius: 2,
                background: `linear-gradient(135deg, ${theme.palette.primary.main}20, ${theme.palette.secondary.main}20)`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              <FolderIcon
                sx={{
                  fontSize: 28,
                  color: 'primary.light',
                }}
              />
            </Box>
            <Box>
              <Typography
                variant="h6"
                sx={{
                  fontFamily: 'monospace',
                  fontWeight: 600,
                  color: 'text.primary',
                }}
              >
                {knowledgeBase.name}
              </Typography>
              <Typography
                variant="caption"
                sx={{ color: 'text.secondary' }}
              >
                {knowledgeBase.description || '暂无描述'}
              </Typography>
            </Box>
          </Box>

          {/* 更多操作按钮 */}
          <IconButton
            size="small"
            onClick={handleMenuOpen}
            sx={{
              opacity: hovered ? 1 : 0,
              transition: 'opacity 0.2s ease',
            }}
          >
            <MoreVertIcon fontSize="small" />
          </IconButton>
        </Box>

        {/* 描述 */}
        {knowledgeBase.description && (
          <Typography
            variant="body2"
            sx={{
              color: 'text.secondary',
              mb: 2,
              display: '-webkit-box',
              WebkitLineClamp: 2,
              WebkitBoxOrient: 'vertical',
              overflow: 'hidden',
            }}
          >
            {knowledgeBase.description}
          </Typography>
        )}

        {/* 统计信息 */}
        <Box sx={{ display: 'flex', gap: 2, flexWrap: 'wrap' }}>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Box
              sx={{
                width: 32,
                height: 32,
                borderRadius: 1,
                background: `${theme.palette.info.main}15`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              📄
            </Box>
            <Box>
              <Typography variant="caption" sx={{ color: 'text.secondary' }}>
                文档
              </Typography>
              <Typography
                variant="body2"
                sx={{ fontWeight: 600, color: 'info.light' }}
              >
                {knowledgeBase.document_count || 0}
              </Typography>
            </Box>
          </Box>

          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Box
              sx={{
                width: 32,
                height: 32,
                borderRadius: 1,
                background: `${theme.palette.success.main}15`,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
              }}
            >
              🧩
            </Box>
            <Box>
              <Typography variant="caption" sx={{ color: 'text.secondary' }}>
                分块
              </Typography>
              <Typography
                variant="body2"
                sx={{ fontWeight: 600, color: 'success.light' }}
              >
                {knowledgeBase.chunk_count || 0}
              </Typography>
            </Box>
          </Box>
        </Box>

        {/* 创建时间 */}
        {knowledgeBase.created_at && (
          <Typography
            variant="caption"
            sx={{
              mt: 2,
              display: 'block',
              color: 'text.disabled',
            }}
          >
            创建于 {formatDistanceToNow(new Date(knowledgeBase.created_at), { locale: zhCN, addSuffix: true })}
          </Typography>
        )}
      </CardContent>

      {/* 操作菜单 */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleMenuClose}
        anchorOrigin={{
          vertical: 'top',
          horizontal: 'right',
        }}
        transformOrigin={{
          vertical: 'top',
          horizontal: 'right',
        }}
        PaperProps={{
          sx: {
            minWidth: 160,
            borderRadius: 2,
            border: `1px solid ${theme.palette.divider}`,
          },
        }}
      >
        <MenuItem onClick={handleEdit}>
          <EditIcon fontSize="small" sx={{ mr: 1 }} />
          编辑
        </MenuItem>
        <Divider />
        <MenuItem onClick={handleDelete} sx={{ color: 'error.main' }}>
          <DeleteIcon fontSize="small" sx={{ mr: 1 }} />
          删除
        </MenuItem>
      </Menu>
    </Card>
  );
}

export default KnowledgeBaseCard;
