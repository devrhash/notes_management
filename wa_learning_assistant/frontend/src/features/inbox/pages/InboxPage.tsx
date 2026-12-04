import { Link, useLocation } from 'react-router'
import { Alert, buttonClassName, EmptyState, ErrorAlert, Loading, PageHeader } from '@/components/ui'
import { NoteCard, useNotes } from '@/features/notes'
import { NotificationBanner } from '@/features/notifications'
import { plural } from '@/lib/format'

export function InboxPage() {
  const { data: notes, isLoading, error } = useNotes({ pending: true, limit: 200 })
  const filedTo = (useLocation().state as { filedTo?: string } | null)?.filedTo

  return (
    <>
      <PageHeader
        title="Inbox"
        subtitle={notes?.length ? `${plural(notes.length, 'note')} wait for a topic.` : 'Notes that wait for a topic.'}
      />
      <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
        <NotificationBanner />
        {filedTo && <Alert tone="success">Saved to {filedTo}. The inbox is empty.</Alert>}
        {isLoading && <Loading />}
        <ErrorAlert error={error} />
        {notes?.length === 0 && !filedTo && (
          <EmptyState
            title="Nothing to answer"
            action={
              <Link className={buttonClassName()} to="/">
                Record a note
              </Link>
            }
          >
            Each new voice note without a topic shows here, and you get a notification for it.
          </EmptyState>
        )}
        {notes?.map((note) => <NoteCard key={note.id} note={note} to={`/inbox/${note.id}`} showAudio={false} />)}
      </div>
    </>
  )
}
