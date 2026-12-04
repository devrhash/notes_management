import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { sharingApi } from './api'

export const sharingKeys = {
  all: ['sharing'] as const,
  sharedWithMe: ['sharing', 'with-me'] as const,
  shares: (noteId: number) => ['sharing', 'note', noteId] as const,
}

export function useSharedNotes() {
  return useQuery({ queryKey: sharingKeys.sharedWithMe, queryFn: sharingApi.sharedWithMe })
}

export function useShares(noteId: number, enabled = true) {
  return useQuery({ queryKey: sharingKeys.shares(noteId), queryFn: () => sharingApi.list(noteId), enabled })
}

export function useShareNote(noteId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (email: string) => sharingApi.add(noteId, email),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: sharingKeys.shares(noteId) }),
  })
}

export function useUnshareNote(noteId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (userId: string) => sharingApi.remove(noteId, userId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: sharingKeys.shares(noteId) }),
  })
}
