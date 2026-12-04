import { useState } from 'react'
import { Button, Card, ErrorAlert } from '@/components/ui'
import { type Note, NoteAudio, NoteStatusBadge, useUpdateNote } from '@/features/notes'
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

/** "Which topic?": check or correct the transcript, then pick the topic. */
export function AnswerForm({ note, onAnswered, onDelete, deleting }: AnswerFormProps) {
  const [text, setText] = useState(note.text)
  const update = useUpdateNote()
  const textChanged = text.trim() !== note.text.trim()

  async function pick(topic: string) {
    const saved = await update.mutateAsync({ id: note.id, update: { topic, ...(textChanged ? { text } : {}) } })
    onAnswered(saved.topic_path ?? topic)
  }

  async function saveText() {
    await update.mutateAsync({ id: note.id, update: { text } })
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
        <label htmlFor="transcript">{note.source === 'voice' ? 'Transcript' : 'Text'}</label>
        <textarea
          id="transcript"
          value={text}
          onChange={(e) => setText(e.target.value)}
          disabled={note.status === 'processing'}
          placeholder={note.status === 'processing' ? 'Transcript on its way…' : 'Type what the note says'}
        />
        {textChanged && (
          <Button variant="secondary" size="small" onClick={saveText} loading={update.isPending}>
            Save correction only
          </Button>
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
