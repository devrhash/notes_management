import { Link, useNavigate, useParams } from 'react-router'
import { ErrorAlert, Loading, PageHeader } from '@/components/ui'
import { useDeleteNote, useNote, useNotes } from '@/features/notes'
import { AnswerForm } from '../components/AnswerForm'

/** The page a notification opens. After an answer it goes to the next waiting note. */
export function AnswerPage() {
  const noteId = Number(useParams().noteId)
  const navigate = useNavigate()
  const { data: note, isLoading, error } = useNote(noteId)
  const { data: pending = [] } = useNotes({ pending: true, limit: 200 })
  const deleteNote = useDeleteNote()

  const others = pending.filter((n) => n.id !== noteId)
  const position = pending.findIndex((n) => n.id === noteId)

  function goNext(filedTo?: string) {
    const next = others[0]
    if (next) navigate(`/inbox/${next.id}`, { replace: true })
    else navigate('/inbox', { replace: true, state: filedTo ? { filedTo } : undefined })
  }

  async function remove() {
    if (!window.confirm('Delete this note and its audio?')) return
    await deleteNote.mutateAsync(noteId)
    goNext()
  }

  return (
    <>
      <p>
        <Link to="/inbox">← Inbox</Link>
      </p>
      <PageHeader
        title={note?.topic_id ? 'Change topic' : 'File this note'}
        subtitle={position >= 0 && pending.length > 1 ? `${position + 1} of ${pending.length} waiting` : undefined}
      />
      {isLoading && <Loading />}
      <ErrorAlert error={error ?? deleteNote.error} />
      {note && (
        // A new key when transcription ends, so the text field shows the new transcript.
        <AnswerForm
          key={`${note.id}-${note.status}`}
          note={note}
          onAnswered={goNext}
          onDelete={remove}
          deleting={deleteNote.isPending}
        />
      )}
    </>
  )
}
