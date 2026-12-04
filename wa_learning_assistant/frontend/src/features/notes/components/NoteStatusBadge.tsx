import { Badge, Spinner } from '@/components/ui'
import type { Note } from '../types'

export function NoteStatusBadge({ note }: { note: Note }) {
  if (note.status === 'processing') {
    return (
      <Badge tone="info">
        <Spinner /> Transcribing
      </Badge>
    )
  }
  if (note.status === 'failed') return <Badge tone="error">No transcript</Badge>
  return <Badge>{note.source === 'voice' ? '🎙 Voice' : '✎ Text'}</Badge>
}
