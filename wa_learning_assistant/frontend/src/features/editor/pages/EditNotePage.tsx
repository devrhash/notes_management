import { useState } from 'react'
import { useLocation, useNavigate, useParams } from 'react-router'
import { Alert, ErrorAlert, Loading } from '@/components/ui'
import { type Note, useNote, useUpdateNote } from '@/features/notes'
import { FullScreenEditor } from '../components/FullScreenEditor'
import { RichTextEditor } from '../components/RichTextEditor'
import { useUnsavedChangesGuard } from '../hooks/useUnsavedChangesGuard'

/** Change the text of a note (also a voice transcript) on the full screen. Owner only. */
export function EditNotePage() {
  const noteId = Number(useParams().noteId)
  const navigate = useNavigate()
  const { data: note, isLoading, error } = useNote(noteId)
  const back = (useLocation().state as { from?: string } | null)?.from ?? `/notes/${noteId}`

  if (isLoading) return <Loading />
  if (error || !note) return <ErrorAlert error={error ?? new Error('Note not found')} />
  if (!note.is_owner) return <Alert tone="warning">Only the owner can change this note.</Alert>
  if (note.status === 'processing') {
    return <Alert>The transcript is not ready yet. Try again in a few seconds.</Alert>
  }
  return <Editing key={note.id} note={note} onDone={() => navigate(back, { replace: true })} />
}

function Editing({ note, onDone }: { note: Note; onDone: () => void }) {
  const [markdown, setMarkdown] = useState(note.text)
  const update = useUpdateNote()
  const changed = markdown.trim() !== note.text.trim()
  const { allowNextNavigation } = useUnsavedChangesGuard(changed)

  async function save() {
    await update.mutateAsync({ id: note.id, update: { text: markdown } })
    allowNextNavigation()
    onDone()
  }

  return (
    <FullScreenEditor
      title={note.source === 'voice' ? 'Edit transcript' : 'Edit note'}
      onCancel={onDone}
      onSave={save}
      saving={update.isPending}
      canSave={changed}
      footer={update.error ? <ErrorAlert error={update.error} /> : undefined}
    >
      <RichTextEditor initialMarkdown={note.text} onChange={setMarkdown} />
    </FullScreenEditor>
  )
}
