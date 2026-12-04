import type { Note, UserRef } from '@/features/notes'
import { http } from '@/lib/http'

export interface Share {
  user: UserRef
  created_at: string
}

export const sharingApi = {
  /** Notes other users shared with me (the Shared folder). */
  sharedWithMe: () => http.get<Note[]>('/shared'),
  list: (noteId: number) => http.get<Share[]>(`/notes/${noteId}/shares`),
  add: (noteId: number, email: string) => http.post<Share>(`/notes/${noteId}/shares`, { email }),
  remove: (noteId: number, userId: string) => http.delete(`/notes/${noteId}/shares/${encodeURIComponent(userId)}`),
}
