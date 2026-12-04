import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { commentsApi } from './api'

export const commentKeys = {
  all: ['comments'] as const,
  list: (noteId: number) => ['comments', noteId] as const,
}

export function useComments(noteId: number) {
  return useQuery({ queryKey: commentKeys.list(noteId), queryFn: () => commentsApi.list(noteId) })
}

export function useAddComment(noteId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (text: string) => commentsApi.add(noteId, text),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: commentKeys.list(noteId) }),
  })
}

export function useDeleteComment(noteId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (commentId: number) => commentsApi.remove(noteId, commentId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: commentKeys.list(noteId) }),
  })
}
