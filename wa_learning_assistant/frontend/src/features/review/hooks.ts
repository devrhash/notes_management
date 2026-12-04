import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { type Rating, reviewApi } from './api'

export const reviewKeys = {
  all: ['reviews'] as const,
  due: ['reviews', 'due'] as const,
  stats: ['reviews', 'stats'] as const,
  note: (noteId: number) => ['reviews', 'note', noteId] as const,
}

export function useReviewStats() {
  // The count on the Review tab; refresh it now and then (questions become due during the day).
  return useQuery({ queryKey: reviewKeys.stats, queryFn: reviewApi.stats, refetchInterval: 5 * 60_000 })
}

/** The list is read once when the page opens; it does not change under you while you answer. */
export function useDueQuestions() {
  return useQuery({ queryKey: reviewKeys.due, queryFn: reviewApi.due, staleTime: Infinity, refetchOnWindowFocus: false })
}

export function useAnswer() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ id, rating, durationMs }: { id: number; rating: Rating; durationMs: number }) =>
      reviewApi.answer(id, rating, durationMs),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: reviewKeys.stats }),
  })
}

export function useRetireQuestion() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => reviewApi.retire(id),
    onSuccess: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: reviewKeys.stats }),
        queryClient.invalidateQueries({ queryKey: ['reviews', 'note'] }),
      ]),
  })
}

export function useNoteQuestions(noteId: number) {
  return useQuery({ queryKey: reviewKeys.note(noteId), queryFn: () => reviewApi.forNote(noteId) })
}

export function useGenerateQuestions(noteId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => reviewApi.generate(noteId),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: reviewKeys.all }),
  })
}
