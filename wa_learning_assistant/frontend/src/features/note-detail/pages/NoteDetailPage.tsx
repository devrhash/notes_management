import type { ReactNode } from 'react'
import { Link, useNavigate, useParams } from 'react-router'
import { Button, Card, ErrorAlert, Loading, PageHeader, buttonClassName } from '@/components/ui'
import { useAuth } from '@/features/auth'
import { CommentThread } from '@/features/comments'
import { MindMapEditor, MindMapView } from '@/features/mindmap'
import { NoteCard, useDeleteNote, useNote } from '@/features/notes'
import { QuestionsPanel } from '@/features/review'
import { SharePanel } from '@/features/sharing'

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <h2 style={{ fontSize: '1rem' }}>{title}</h2>
      {children}
    </Card>
  )
}

/**
 * One note with its mind map and comments. Notifications for shares and comments open this page.
 * The owner also gets: edit, delete, share and the mind map editor. A user it is shared with can only read and comment.
 */
export function NoteDetailPage() {
  const noteId = Number(useParams().noteId)
  const navigate = useNavigate()
  const { userId } = useAuth()
  const { data: note, isLoading, error } = useNote(noteId)
  const deleteNote = useDeleteNote()

  async function remove() {
    if (!window.confirm('Delete this note, its audio, its comments and its shares?')) return
    await deleteNote.mutateAsync(noteId)
    navigate(note?.topic_id ? `/topics/${note.topic_id}` : '/inbox', { replace: true })
  }

  const back = note && !note.is_owner ? { to: '/shared', label: '← Shared with me' } : note?.topic_id
    ? { to: `/topics/${note.topic_id}`, label: `← ${note.topic_path}` }
    : { to: '/inbox', label: '← Inbox' }

  return (
    <>
      <p>
        <Link to={back.to}>{back.label}</Link>
      </p>
      <PageHeader title={note && !note.is_owner ? `Note from ${note.owner.name}` : 'Note'} />
      {isLoading && <Loading />}
      <ErrorAlert error={error ?? deleteNote.error} />
      {note && (
        <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
          <NoteCard
            note={note}
            actions={
              note.is_owner && (
                <>
                  {note.status !== 'processing' && (
                    <Link className={buttonClassName({ variant: 'secondary', size: 'small' })} to={`/notes/${note.id}/edit`}>
                      ✍️ Edit text
                    </Link>
                  )}
                  <Link className={buttonClassName({ variant: 'secondary', size: 'small' })} to={`/inbox/${note.id}`}>
                    {note.topic_id ? 'Change topic' : 'Choose topic'}
                  </Link>
                  <Button variant="ghost" size="small" onClick={remove} loading={deleteNote.isPending}>
                    Delete
                  </Button>
                </>
              )
            }
          />

          {note.is_owner ? (
            <Section title="Mind map">
              <MindMapEditor key={`${note.id}-${note.mind_map.text}`} note={note} />
            </Section>
          ) : (
            note.mind_map.nodes.length > 0 && (
              <Section title="Mind map">
                <MindMapView map={note.mind_map} />
              </Section>
            )
          )}

          {note.is_owner && (
            <Section title="Study questions">
              <QuestionsPanel noteId={note.id} hasText={note.status === 'ready' && note.text.trim() !== ''} />
            </Section>
          )}

          {note.is_owner && (
            <Section title="Share">
              <SharePanel noteId={note.id} />
            </Section>
          )}

          <Section title="Comments">
            <CommentThread noteId={note.id} myUserId={userId} />
          </Section>
        </div>
      )}
    </>
  )
}
