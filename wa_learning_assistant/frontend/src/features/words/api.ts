import { http } from '@/lib/http'
import type { Word } from './types'

export const wordsApi = {
  /** Highlight a word in your note. A new word gets its details from the AI; a known word gets a visit. */
  lookUp: (noteId: number, term: string) => http.post<Word>('/words', { note_id: noteId, term }),
  get: (id: number) => http.get<Word>(`/words/${id}`),
  /** You opened the word: one more visit. */
  visit: (id: number) => http.post<Word>(`/words/${id}/visits`),
  remove: (id: number) => http.delete(`/words/${id}`),
  forTopic: (topicId: number, subtopics: boolean) =>
    http.get<Word[]>(`/topics/${topicId}/words${subtopics ? '' : '?subtopics=false'}`),
}
