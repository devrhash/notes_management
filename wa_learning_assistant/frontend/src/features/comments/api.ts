import type { UserRef } from '@/features/notes'
import { http } from '@/lib/http'

export interface Comment {
  id: number
  note_id: number
  author: UserRef
  text: string
  created_at: string
  /** You wrote it, or you own the note. */
  can_delete: boolean
}

export const commentsApi = {
  list: (noteId: number) => http.get<Comment[]>(`/notes/${noteId}/comments`),
  add: (noteId: number, text: string) => http.post<Comment>(`/notes/${noteId}/comments`, { text }),
  remove: (noteId: number, commentId: number) => http.delete(`/notes/${noteId}/comments/${commentId}`),
}
