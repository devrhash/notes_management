import { useMatch } from 'react-router'

/** The open topic and note. The library layout is a parent route, so it reads them from the URL itself. */
export function useLibraryRoute(): { topicId?: number; noteId?: number } {
  const topic = useMatch('/topics/:topicId/*')
  const note = useMatch('/topics/:topicId/notes/:noteId')
  const num = (v: string | undefined) => (v !== undefined && /^\d+$/.test(v) ? Number(v) : undefined)
  return { topicId: num(topic?.params.topicId), noteId: num(note?.params.noteId) }
}
