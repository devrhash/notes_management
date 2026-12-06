import { keepPreviousData, useQuery } from '@tanstack/react-query'
import { searchApi } from './api'

/** The shortest query that goes to the server. One letter matches almost every note. */
export const MIN_QUERY = 2

/** Search your notes. The key starts with 'notes', so a new, changed or deleted note makes the results fresh. */
export function useNoteSearch(query: string, topicId?: number) {
  const q = query.trim()
  return useQuery({
    queryKey: ['notes', 'search', q, topicId ?? null] as const,
    queryFn: () => searchApi.notes(q, topicId),
    enabled: q.length >= MIN_QUERY,
    // Keep the old results on the screen while the new ones load, so the list does not jump while you type.
    placeholderData: keepPreviousData,
    staleTime: 30_000,
  })
}
