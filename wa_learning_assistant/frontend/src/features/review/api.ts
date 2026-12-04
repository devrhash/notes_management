import { http } from '@/lib/http'

export type QuestionKind = 'qa' | 'cloze'
export type Rating = 1 | 2 | 3 | 4

export interface Question {
  id: number
  note_id: number
  kind: QuestionKind
  prompt: string
  answer: string
  /** The sentence of the note that gives the answer. */
  evidence: string
  due: string
}

export interface ReviewItem extends Question {
  /** Seconds until the question comes back, for each rating. */
  intervals: Record<`${Rating}`, number>
  note_topic: string | null
}

export const reviewApi = {
  due: () => http.get<ReviewItem[]>('/reviews/due?limit=200'),
  stats: () => http.get<{ due_today: number; total: number }>('/reviews/stats'),
  answer: (id: number, rating: Rating, durationMs: number) =>
    http.post<Question>(`/reviews/${id}`, { rating, duration_ms: durationMs }),
  retire: (id: number) => http.post<void>(`/reviews/${id}/retire`),
  forNote: (noteId: number) => http.get<Question[]>(`/notes/${noteId}/questions`),
  generate: (noteId: number) =>
    http.post<{ added: number; retired: number; total: number }>(`/notes/${noteId}/questions/generate`),
  setTimezone: (timezone: string) => http.patch<unknown>('/me', { timezone }),
}
