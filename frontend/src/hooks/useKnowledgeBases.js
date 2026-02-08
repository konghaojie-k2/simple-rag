/**
 * Knowledge Base Custom Hooks
 * @vercel-react-best-practices: client-swr-dedup
 */

import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  getKnowledgeBases,
  createKnowledgeBase,
  deleteKnowledgeBase,
} from '../services/api';

// Query keys for consistent cache management
export const knowledgeBaseKeys = {
  all: ['knowledgeBases'],
  lists: () => [...knowledgeBaseKeys.all, 'list'],
  list: (filters) => [...knowledgeBaseKeys.lists(), filters],
  details: () => [...knowledgeBaseKeys.all, 'detail'],
  detail: (name) => [...knowledgeBaseKeys.details(), name],
};

/**
 * Fetch all knowledge bases with automatic deduplication
 */
export function useKnowledgeBases() {
  return useQuery({
    queryKey: knowledgeBaseKeys.lists(),
    queryFn: getKnowledgeBases,
  });
}

/**
 * Create a new knowledge base
 */
export function useCreateKnowledgeBase() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: createKnowledgeBase,
    onSuccess: () => {
      // Invalidate and refetch knowledge bases list
      queryClient.invalidateQueries({ queryKey: knowledgeBaseKeys.lists() });
    },
  });
}

/**
 * Delete a knowledge base
 */
export function useDeleteKnowledgeBase() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: deleteKnowledgeBase,
    onSuccess: () => {
      // Invalidate and refetch knowledge bases list
      queryClient.invalidateQueries({ queryKey: knowledgeBaseKeys.lists() });
    },
  });
}
