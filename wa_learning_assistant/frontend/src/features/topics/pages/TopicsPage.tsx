import { Link } from 'react-router'
import { buttonClassName, Card, EmptyState, ErrorAlert, Loading, PageHeader } from '@/components/ui'
import { TopicTree } from '../components/TopicTree'
import { useTopics } from '../hooks'
import { buildTree } from '../lib/buildTree'

export function TopicsPage() {
  const { data: topics, isLoading, error } = useTopics()

  return (
    <>
      <PageHeader title="Topics" subtitle="Tap a topic to see and play its notes." />
      {isLoading && <Loading />}
      <ErrorAlert error={error} />
      {topics && topics.length === 0 && (
        <EmptyState
          title="No topics yet"
          action={
            <Link className={buttonClassName()} to="/">
              Record a note
            </Link>
          }
        >
          A topic is made when you file your first note.
        </EmptyState>
      )}
      {topics && topics.length > 0 && (
        <Card>
          <TopicTree nodes={buildTree(topics)} />
        </Card>
      )}
    </>
  )
}
