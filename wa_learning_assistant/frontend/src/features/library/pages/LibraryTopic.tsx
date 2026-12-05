import { useParams } from 'react-router'
import { EmptyState, ErrorAlert, Loading } from '@/components/ui'
import { NoteCard, useNotes } from '@/features/notes'
import { useTopics } from '@/features/topics'
import { TopicWords } from '@/features/words'
import { plural } from '@/lib/format'
import { readingMinutes } from '@/lib/noteText'
import styles from '../Library.module.css'

/** The right pane for a topic: its notes (sub-topics included), newest first. */
export function LibraryTopic() {
  const topicId = Number(useParams().topicId)
  const { data: topics } = useTopics()
  const topic = topics?.find((t) => t.id === topicId)
  const { data: notes, isLoading, error } = useNotes({ topicId, limit: 200 })

  if (topics && !topic) return <EmptyState title="This topic is not in your library" />
  const minutes = notes?.reduce((sum, n) => sum + readingMinutes(n.text), 0) ?? 0
  const recordings = notes?.filter((n) => n.has_audio).length ?? 0

  return (
    <div className={styles.topicView}>
      <header>
        <h1 className={styles.topicTitle}>{topic?.title ?? 'Topic'}</h1>
        {notes && (
          <p className={styles.topicMeta}>
            {plural(notes.length, 'note')} · {plural(recordings, 'recording')} · about {minutes} min of reading
          </p>
        )}
      </header>
      <TopicWords topicId={topicId} subtopics variant="pane" />
      {isLoading && <Loading />}
      <ErrorAlert error={error} />
      {notes && notes.length === 0 && (
        <EmptyState title="Nothing here yet">Record or write a note and file it under this topic. 🌱</EmptyState>
      )}
      <div className={styles.noteList}>
        {notes?.map((note) => <NoteCard key={note.id} note={note} to={`/topics/${topicId}/notes/${note.id}`} />)}
      </div>
    </div>
  )
}
