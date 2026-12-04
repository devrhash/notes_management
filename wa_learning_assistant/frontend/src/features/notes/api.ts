import { apiRequest, http } from '@/lib/http'
import type { NewNote, Note, NoteFilter, NoteUpdate } from './types'

function query(filter: NoteFilter): string {
  const params = new URLSearchParams()
  if (filter.pending) params.set('pending', 'true')
  if (filter.topicId !== undefined) params.set('topic_id', String(filter.topicId))
  if (filter.limit !== undefined) params.set('limit', String(filter.limit))
  const text = params.toString()
  return text ? `?${text}` : ''
}

export const notesApi = {
  list: (filter: NoteFilter = {}) => http.get<Note[]>(`/notes${query(filter)}`),
  get: (id: number) => http.get<Note>(`/notes/${id}`),
  create(note: NewNote) {
    const form = new FormData()
    if (note.audio) form.append('audio', note.audio, note.filename ?? 'voice-note')
    if (note.text) form.append('text', note.text)
    if (note.topic?.trim()) form.append('topic', note.topic.trim())
    return apiRequest<Note>('/notes', { method: 'POST', body: form })
  },
  update: (id: number, update: NoteUpdate) => http.patch<Note>(`/notes/${id}`, update),
  remove: (id: number) => http.delete(`/notes/${id}`),
  audio: (id: number) => apiRequest<Blob>(`/notes/${id}/audio`, { blob: true }),
  generateMindMap: (id: number) => http.post<Note>(`/notes/${id}/mind-map/generate`),
}
