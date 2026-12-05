import { Link, useParams } from 'react-router'
import { PageHeader } from '@/components/ui'
import { useNote } from '@/features/notes'
import { NoteDetail } from '../components/NoteDetail'

/** A note on its own page. Notifications for shares and comments open this page. */
export function NoteDetailPage() {
  const noteId = Number(useParams().noteId)
  const { data: note } = useNote(noteId)

  const back = note && !note.is_owner ? { to: '/shared', label: '← Shared with me' } : note?.topic_id
    ? { to: `/topics/${note.topic_id}/notes/${note.id}`, label: `← ${note.topic_path} in the library` }
    : { to: '/inbox', label: '← Inbox' }

  return (
    <>
      <p>
        <Link to={back.to}>{back.label}</Link>
      </p>
      <PageHeader title={note && !note.is_owner ? `Note from ${note.owner.name}` : 'Note'} />
      <NoteDetail noteId={noteId} />
    </>
  )
}
