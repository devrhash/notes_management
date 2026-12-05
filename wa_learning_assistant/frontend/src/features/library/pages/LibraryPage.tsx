import { Link, Outlet } from 'react-router'
import { buttonClassName, EmptyState, ErrorAlert, Loading } from '@/components/ui'
import { useTopics } from '@/features/topics'
import { BreakReminder } from '../components/BreakReminder'
import { PaneToolbar } from '../components/PaneToolbar'
import { TopicSidebar } from '../components/TopicSidebar'
import styles from '../Library.module.css'
import { useLibraryRoute } from '../useLibraryRoute'

/**
 * The library: all topics and their notes on the left, the open topic or note on the right.
 * On a phone only one side shows: the list, or the open topic or note (with a link back).
 */
export function LibraryPage() {
  const { data: topics, isLoading, error } = useTopics()
  const { topicId, noteId } = useLibraryRoute()
  const topic = topics?.find((t) => t.id === topicId)

  if (isLoading) return <Loading />
  if (error) return <ErrorAlert error={error} />
  if (topics && topics.length === 0) {
    return (
      <EmptyState
        title="Your library is waiting for its first note 🌱"
        action={
          <Link className={buttonClassName()} to="/">
            🎙 Record a note
          </Link>
        }
      >
        A topic is made when you file your first note. Every big library started with one page.
      </EmptyState>
    )
  }

  return (
    <div className={[styles.library, topicId !== undefined && styles.hasSelection].filter(Boolean).join(' ')}>
      <aside className={styles.sidebarPane}>
        <TopicSidebar topics={topics ?? []} activeTopicId={topicId} activeNoteId={noteId} />
      </aside>
      <section className={styles.readingPane}>
        <PaneToolbar topic={topic} />
        <BreakReminder />
        <div className={styles.paneBody}>
          <Outlet />
        </div>
      </section>
    </div>
  )
}
