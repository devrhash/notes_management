import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { notesApi } from './api'
import type { NewNote, Note, NoteFilter, NoteUpdate } from './types'

export const noteKeys = {
  all: ['notes'] as const,
  list: (filter: NoteFilter) => ['notes', 'list', filter] as const,
  detail: (id: number) => ['notes', 'detail', id] as const,
  audio: (id: number) => ['note-audio', id] as const,
}

const POLL_MS = 2000
const anyProcessing = (notes: Note[] | undefined) => notes?.some((n) => n.status === 'processing') ?? false

export function useNotes(filter: NoteFilter = {}) {
  return useQuery({
    queryKey: noteKeys.list(filter),
    queryFn: () => notesApi.list(filter),
    // Ask again while a voice note is still in transcription.
    refetchInterval: (q) => (anyProcessing(q.state.data) ? POLL_MS : false),
  })
}

export function useNote(id: number) {
  return useQuery({
    queryKey: noteKeys.detail(id),
    queryFn: () => notesApi.get(id),
    enabled: Number.isFinite(id),
    refetchInterval: (q) => (q.state.data?.status === 'processing' ? POLL_MS : false),
  })
}

/** Audio needs the token header, so it is fetched as a Blob and given to <audio> as an object URL. */
export function useNoteAudio(id: number, enabled = true) {
  return useQuery({
    queryKey: noteKeys.audio(id),
    queryFn: () => notesApi.audio(id),
    enabled,
    staleTime: Infinity,
    gcTime: 5 * 60_000,
  })
}

function useInvalidateAll() {
  const queryClient = useQueryClient()
  return () =>
    Promise.all([
      queryClient.invalidateQueries({ queryKey: noteKeys.all }),
      queryClient.invalidateQueries({ queryKey: ['topics'] }),
    ])
}

export function useCreateNote() {
  const invalidate = useInvalidateAll()
  return useMutation({ mutationFn: (note: NewNote) => notesApi.create(note), onSuccess: invalidate })
}

export function useUpdateNote() {
  const queryClient = useQueryClient()
  const invalidate = useInvalidateAll()
  return useMutation({
    mutationFn: ({ id, update }: { id: number; update: NoteUpdate }) => notesApi.update(id, update),
    onSuccess: (note) => {
      queryClient.setQueryData(noteKeys.detail(note.id), note)
      return invalidate()
    },
  })
}

/** Ask the AI for a first mind map; it replaces the current one. */
export function useGenerateMindMap() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (id: number) => notesApi.generateMindMap(id),
    onSuccess: (note) => queryClient.setQueryData(noteKeys.detail(note.id), note),
  })
}

export function useDeleteNote() {
  const queryClient = useQueryClient()
  const invalidate = useInvalidateAll()
  return useMutation({
    mutationFn: (id: number) => notesApi.remove(id),
    onSuccess: (_void, id) => {
      queryClient.removeQueries({ queryKey: noteKeys.detail(id) })
      queryClient.removeQueries({ queryKey: noteKeys.audio(id) })
      return invalidate()
    },
  })
}
