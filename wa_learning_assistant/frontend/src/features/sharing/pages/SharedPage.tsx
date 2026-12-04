import { EmptyState, ErrorAlert, Loading, PageHeader } from '@/components/ui'
import { NoteCard } from '@/features/notes'
import { plural } from '@/lib/format'
import { useSharedNotes } from '../hooks'

/** The Shared folder: notes that other users shared with you. You can read them and comment on them. */
export function SharedPage() {
  const { data: notes, isLoading, error } = useSharedNotes()

  return (
    <>
      <PageHeader
        title="Shared with me"
        subtitle={notes?.length ? `${plural(notes.length, 'note')}, newest first.` : 'Notes that other people shared with you.'}
      />
      {isLoading && <Loading />}
      <ErrorAlert error={error} />
      {notes?.length === 0 && (
        <EmptyState title="Nothing shared with you yet">
          When someone shares a note with you, it shows here and you get a notification.
        </EmptyState>
      )}
      <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
        {notes?.map((note) => <NoteCard key={note.id} note={note} to={`/notes/${note.id}`} showAudio={false} />)}
      </div>
    </>
  )
}
