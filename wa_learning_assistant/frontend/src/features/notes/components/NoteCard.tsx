import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { Card } from '@/components/ui'
import { formatWhen } from '@/lib/format'
import type { Highlight } from '../lib/rehypeHighlight'
import type { Note } from '../types'
import { NoteAudio } from './NoteAudio'
import styles from './NoteCard.module.css'
import { NoteStatusBadge } from './NoteStatusBadge'
import { NoteText } from './NoteText'

interface NoteCardProps {
  note: Note
  /** Make the card body a link (the inbox opens the answer screen). */
  to?: string
  showAudio?: boolean
  actions?: ReactNode
  /** Words to mark in the text. Only for a card that is not a link. */
  highlights?: Highlight[]
  onHighlightClick?: (id: number) => void
}

export function NoteCard({ note, to, showAudio = true, actions, highlights, onHighlightClick }: NoteCardProps) {
  const meta = (
    <div className={styles.meta}>
      <NoteStatusBadge note={note} />
      <span>{formatWhen(note.created_at)}</span>
      {!note.is_owner && <span className={styles.owner}>From {note.owner.name}</span>}
      {/* A link cannot hold another link, so the topic is plain text inside a linked card. */}
      {note.topic_path &&
        (to || note.topic_id === null ? (
          <span className={styles.topic}>{note.topic_path}</span>
        ) : (
          <Link className={styles.topic} to={`/topics/${note.topic_id}`}>
            {note.topic_path}
          </Link>
        ))}
      {note.mind_map.edges.length > 0 && <span title="Has a mind map">🧠</span>}
    </div>
  )
  const text = note.text ? (
    // In a list (a linked card), long notes are cut; the note page shows all of the text.
    <NoteText
      markdown={note.text}
      className={to ? styles.clamped : undefined}
      highlights={to ? undefined : highlights}
      onHighlightClick={to ? undefined : onHighlightClick}
    />
  ) : (
    <p className={styles.empty}>{note.status === 'processing' ? 'Transcript on its way…' : 'No text'}</p>
  )
  const hasFooter = (showAudio && note.has_audio) || actions

  return (
    <Card className={styles.card}>
      {to ? (
        <Link className={styles.link} to={to}>
          {meta}
          {text}
        </Link>
      ) : (
        <>
          {meta}
          {text}
        </>
      )}
      {hasFooter && (
        <div className={styles.actions}>
          {showAudio && note.has_audio && <NoteAudio noteId={note.id} />}
          {actions}
        </div>
      )}
    </Card>
  )
}
