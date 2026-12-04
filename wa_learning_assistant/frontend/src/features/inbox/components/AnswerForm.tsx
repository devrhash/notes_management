import { Link } from 'react-router'
import { Button, Card, ErrorAlert, buttonClassName } from '@/components/ui'
import { type Note, NoteAudio, NoteStatusBadge, NoteText, useUpdateNote } from '@/features/notes'
import { TopicPicker } from '@/features/topics'
import { formatWhen } from '@/lib/format'
import styles from './AnswerForm.module.css'

interface AnswerFormProps {
  note: Note
  /** Called after the note is filed, with its topic path. */
  onAnswered: (topicPath: string) => void
  onDelete: () => void
  deleting: boolean
}

/** "Which topic?": check the transcript (change it in the full-screen editor), then pick the topic. */
export function AnswerForm({ note, onAnswered, onDelete, deleting }: AnswerFormProps) {
  const update = useUpdateNote()

  async function pick(topic: string) {
    const saved = await update.mutateAsync({ id: note.id, update: { topic } })
    onAnswered(saved.topic_path ?? topic)
  }

  return (
    <div className={styles.form}>
      <Card className={styles.section}>
        <div className={styles.meta}>
          <NoteStatusBadge note={note} />
          <span>{formatWhen(note.created_at)}</span>
          {note.topic_path && <span>Now in {note.topic_path}</span>}
        </div>
        {note.has_audio && <NoteAudio noteId={note.id} autoLoad />}
        {note.text ? (
          <NoteText markdown={note.text} />
        ) : (
          <p style={{ color: 'var(--color-text-muted)', fontStyle: 'italic' }}>
            {note.status === 'processing' ? 'Transcript on its way…' : 'No text. You can type it.'}
          </p>
        )}
        {note.status !== 'processing' && (
          <div>
            <Link
              className={buttonClassName({ variant: 'secondary', size: 'small' })}
              to={`/notes/${note.id}/edit`}
              state={{ from: `/inbox/${note.id}` }}
            >
              ✍️ {note.text ? 'Edit text' : 'Type the text'}
            </Link>
          </div>
        )}
      </Card>

      <Card className={styles.section}>
        <h2 className={styles.question}>Which topic is it for?</h2>
        <TopicPicker onPick={pick} busy={update.isPending} />
        <ErrorAlert error={update.error} />
      </Card>

      <Button variant="danger" onClick={onDelete} loading={deleting}>
        Delete this note
      </Button>
    </div>
  )
}
