import type { ReactNode } from 'react'
import { Link } from 'react-router'
import { Card } from '@/components/ui'
import { formatWhen } from '@/lib/format'
import type { Note } from '../types'
import { NoteAudio } from './NoteAudio'
import styles from './NoteCard.module.css'
import { NoteStatusBadge } from './NoteStatusBadge'

interface NoteCardProps {
  note: Note
  /** Make the card body a link (the inbox opens the answer screen). */
  to?: string
  showAudio?: boolean
  actions?: ReactNode
}

export function NoteCard({ note, to, showAudio = true, actions }: NoteCardProps) {
  const meta = (
    <div className={styles.meta}>
      <NoteStatusBadge note={note} />
      <span>{formatWhen(note.created_at)}</span>
      {/* A link cannot hold another link, so the topic is plain text inside a linked card. */}
      {note.topic_path &&
        (to ? (
          <span className={styles.topic}>{note.topic_path}</span>
        ) : (
          <Link className={styles.topic} to={`/topics/${note.topic_id}`}>
            {note.topic_path}
          </Link>
        ))}
    </div>
  )
  const text = note.text ? (
    <p className={styles.text}>{note.text}</p>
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
