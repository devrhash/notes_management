import { Link, useParams } from 'react-router'
import { EmptyState, ErrorAlert, Loading, PageHeader } from '@/components/ui'
import { NoteCard, useNotes } from '@/features/notes'
import { plural } from '@/lib/format'
import { useTopics } from '../hooks'

export function TopicNotesPage() {
  const topicId = Number(useParams().topicId)
  const { data: topics } = useTopics()
  const topic = topics?.find((t) => t.id === topicId)
  const { data: notes, isLoading, error } = useNotes({ topicId, limit: 200 })

  return (
    <>
      <p>
        <Link to="/topics">← All topics</Link>
      </p>
      <PageHeader
        title={topic?.path ?? 'Topic'}
        subtitle={topic ? `${plural(topic.note_count, 'note')}, newest first. Includes sub-topics.` : undefined}
      />
      {isLoading && <Loading />}
      <ErrorAlert error={error} />
      {notes && notes.length === 0 && <EmptyState title="No notes in this topic yet" />}
      <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
        {notes?.map((note) => <NoteCard key={note.id} note={note} to={`/notes/${note.id}`} />)}
      </div>
    </>
  )
}
