import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { wordsApi } from './api'
import type { Word } from './types'

export const wordKeys = {
  all: ['words'] as const,
  lists: () => ['words', 'topic'] as const,
  topic: (topicId: number, subtopics: boolean) => ['words', 'topic', topicId, subtopics] as const,
  detail: (id: number) => ['words', 'detail', id] as const,
}

export function useTopicWords(topicId: number | null, { subtopics = true, enabled = true } = {}) {
  return useQuery({
    queryKey: wordKeys.topic(topicId ?? -1, subtopics),
    queryFn: () => wordsApi.forTopic(topicId!, subtopics),
    enabled: enabled && topicId !== null && Number.isFinite(topicId),
  })
}

export function useWord(id: number | null, enabled = true) {
  return useQuery({
    queryKey: wordKeys.detail(id ?? -1),
    queryFn: () => wordsApi.get(id!),
    enabled: enabled && id !== null,
    staleTime: 30_000,
  })
}

/** Put a fresh word in the cache, and ask the word lists again (new word, new visit count). */
function useStoreWord() {
  const queryClient = useQueryClient()
  return (word: Word) => {
    queryClient.setQueryData(wordKeys.detail(word.id), word)
    return queryClient.invalidateQueries({ queryKey: wordKeys.lists() })
  }
}

export function useLookUpWord() {
  const store = useStoreWord()
  return useMutation({
    mutationFn: ({ noteId, term }: { noteId: number; term: string }) => wordsApi.lookUp(noteId, term),
    onSuccess: (word) => store(word),
  })
}

export function useVisitWord() {
  const store = useStoreWord()
  return useMutation({ mutationFn: (id: number) => wordsApi.visit(id), onSuccess: (word) => store(word) })
}

export function useDeleteWord() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => wordsApi.remove(id),
    onSuccess: (_void, id) => {
      queryClient.removeQueries({ queryKey: wordKeys.detail(id) })
      return queryClient.invalidateQueries({ queryKey: wordKeys.lists() })
    },
  })
}
