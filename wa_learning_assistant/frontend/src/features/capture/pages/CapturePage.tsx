import { useState } from 'react'
import { Link } from 'react-router'
import { Alert, Card, ErrorAlert, PageHeader, buttonClassName } from '@/components/ui'
// Not the notes index: it also exports NoteCard and the Markdown renderer, which this start page does not need.
import { useCreateNote } from '@/features/notes/hooks'
import type { NewNote, Note } from '@/features/notes/types'
import { TopicInput } from '@/features/topics'
import { AudioFileUpload } from '../components/AudioFileUpload'
import styles from '../components/Capture.module.css'
import { VoiceRecorder } from '../components/VoiceRecorder'

function savedMessage(note: Note) {
  if (note.topic_path) return <>Saved to {note.topic_path}.</>
  if (note.source === 'voice') {
    return (
      <>
        Saved. A notification will ask you for the topic when the transcript is ready.{' '}
        <Link to={`/inbox/${note.id}`}>Answer now</Link>
      </>
    )
  }
  return (
    <>
      Saved. <Link to={`/inbox/${note.id}`}>Choose its topic</Link>
    </>
  )
}

export function CapturePage() {
  const [topic, setTopic] = useState('')
  const [saved, setSaved] = useState<Note | null>(null)
  const createNote = useCreateNote()

  async function save(note: NewNote) {
    setSaved(null)
    const created = await createNote.mutateAsync({ ...note, topic })
    setSaved(created)
    return created
  }

  return (
    <>
      <PageHeader title="New note" subtitle="Record, upload or write a note. You can file it under a topic afterwards." />
      <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
        {saved && <Alert tone="success">{savedMessage(saved)}</Alert>}
        <ErrorAlert error={createNote.error} />
        <Card className={styles.section}>
          <TopicInput
            value={topic}
            onChange={setTopic}
            label="Topic (optional)"
            placeholder="Leave empty to answer on your phone later"
          />
        </Card>

        <Card>
          <VoiceRecorder busy={createNote.isPending} onSave={(audio, filename) => save({ audio, filename })} />
        </Card>

        <Card className={styles.section}>
          <h2 className={styles.sectionTitle}>Upload audio files</h2>
          <AudioFileUpload busy={createNote.isPending} onSave={(audio, filename) => save({ audio, filename })} />
        </Card>

        <Card className={styles.section}>
          <h2 className={styles.sectionTitle}>Or write a note</h2>
          <p style={{ color: 'var(--color-text-muted)' }}>
            Opens a full-screen editor with bold, italic, capitals, headings, lists and checklists.
          </p>
          <Link className={buttonClassName({ variant: 'secondary', block: true })} to="/write" state={{ topic }}>
            ✍️ Write a note
          </Link>
        </Card>
      </div>
    </>
  )
}
