import { type ReactNode, useMemo } from 'react'
import { Link, useNavigate } from 'react-router'
import { Button, Card, ErrorAlert, Loading, buttonClassName } from '@/components/ui'
import { useAuth } from '@/features/auth'
import { CommentThread } from '@/features/comments'
import { MindMapEditor, MindMapView } from '@/features/mindmap'
import { NoteCard, useDeleteNote, useNote } from '@/features/notes'
import { QuestionsPanel } from '@/features/review'
import { SharePanel } from '@/features/sharing'
import { NoteWhatsAppPanel, useWhatsAppStatus } from '@/features/whatsapp'
import { useTopicWords, useWordPanel, WordLookup } from '@/features/words'

function Section({ title, icon, children }: { title: string; icon: string; children: ReactNode }) {
  return (
    <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <h2 style={{ fontSize: '1rem' }}>
        <span aria-hidden="true">{icon}</span> {title}
      </h2>
      {children}
    </Card>
  )
}

type NoteCardProps = Parameters<typeof NoteCard>[0]

/** The note card. For a word look-up, a text selection in it shows the "Look up" button. */
function NoteCardWithWords({ canLookUp, ...props }: NoteCardProps & { canLookUp: boolean }) {
  const card = <NoteCard {...props} />
  return canLookUp ? <WordLookup noteId={props.note.id}>{card}</WordLookup> : card
}

/**
 * One note with its mind map, study questions, shares and comments.
 * The owner also gets: edit, delete, share and the mind map editor. A user it is shared with can only read and comment.
 * afterDelete: where to go when the owner deletes the note.
 */
export function NoteDetail({ noteId, afterDelete }: { noteId: number; afterDelete?: (topicId: number | null) => string }) {
  const navigate = useNavigate()
  const { userId } = useAuth()
  const { data: note, isLoading, error } = useNote(noteId)
  const deleteNote = useDeleteNote()
  const { openWord } = useWordPanel()
  const { data: whatsapp } = useWhatsAppStatus()
  // Words are kept under your topic of the note, so only the owner of a filed note can look up words.
  const canLookUp = !!note?.is_owner && note.topic_id !== null
  const { data: words } = useTopicWords(note?.topic_id ?? null, { subtopics: false, enabled: canLookUp })
  const highlights = useMemo(() => words?.map((w) => ({ id: w.id, term: w.term })), [words])

  async function remove() {
    if (!window.confirm('Delete this note, its audio, its comments and its shares?')) return
    const topicId = note?.topic_id ?? null
    await deleteNote.mutateAsync(noteId)
    const to = afterDelete ? afterDelete(topicId) : topicId ? `/topics/${topicId}` : '/inbox'
    navigate(to, { replace: true })
  }

  if (isLoading) return <Loading />
  if (!note) return <ErrorAlert error={error} />

  return (
    <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
      <ErrorAlert error={deleteNote.error} />
      <NoteCardWithWords
        canLookUp={canLookUp}
        note={note}
        highlights={canLookUp ? highlights : undefined}
        onHighlightClick={openWord}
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
      {note.is_owner && note.text && (
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem' }}>
          {canLookUp
            ? '🔎 Select a word in the note to look it up. Click a marked word to see its details again.'
            : '🔎 Choose a topic for this note to look up its words.'}
        </p>
      )}

      {note.is_owner ? (
        <Section title="Mind map" icon="🧠">
          <MindMapEditor key={`${note.id}-${note.mind_map.text}`} note={note} />
        </Section>
      ) : (
        note.mind_map.nodes.length > 0 && (
          <Section title="Mind map" icon="🧠">
            <MindMapView map={note.mind_map} />
          </Section>
        )
      )}

      {note.is_owner && (
        <Section title="Study questions" icon="✨">
          <QuestionsPanel noteId={note.id} hasText={note.status === 'ready' && note.text.trim() !== ''} />
        </Section>
      )}

      {note.is_owner && (
        <Section title="Share" icon="🤝">
          <SharePanel noteId={note.id} />
        </Section>
      )}

      {whatsapp?.available && note.status === 'ready' && (
        <Section title="Questions on WhatsApp" icon="💬">
          <NoteWhatsAppPanel noteId={note.id} isOwner={note.is_owner} />
        </Section>
      )}

      <Section title="Comments" icon="💬">
        <CommentThread noteId={note.id} myUserId={userId} />
      </Section>
    </div>
  )
}
