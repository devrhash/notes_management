import { useEffect, useRef } from 'react'
import { Link } from 'react-router'
import { formatWhen } from '@/lib/format'
import { noteTitle } from '@/lib/noteText'
import type { Note } from '../types'
import styles from './AudioList.module.css'
import { NoteAudio } from './NoteAudio'

/**
 * Every recording among these notes, newest first. Each one loads only when you tap Play.
 * When one recording starts, the others pause, so two voices never play at the same time.
 */
export function AudioList({ notes, linkTo }: { notes: Note[]; linkTo: (note: Note) => string }) {
  const listRef = useRef<HTMLUListElement>(null)
  const withAudio = notes.filter((n) => n.has_audio)

  useEffect(() => {
    const list = listRef.current
    if (!list) return
    // "play" does not bubble, so listen in the capture phase.
    const onPlay = (event: Event) => {
      list.querySelectorAll('audio').forEach((audio) => {
        if (audio !== event.target) audio.pause()
      })
    }
    list.addEventListener('play', onPlay, true)
    return () => list.removeEventListener('play', onPlay, true)
  }, [])

  if (withAudio.length === 0) {
    return <p className={styles.empty}>No recordings here yet. Your voice notes will show here. 🎙</p>
  }
  return (
    <ul ref={listRef} className={styles.list}>
      {withAudio.map((note) => (
        <li key={note.id} className={styles.item}>
          <div className={styles.info}>
            <Link to={linkTo(note)} className={styles.title}>
              {noteTitle(note.text) || 'Voice note'}
            </Link>
            <span className={styles.when}>{formatWhen(note.created_at)}</span>
          </div>
          <NoteAudio noteId={note.id} />
        </li>
      ))}
    </ul>
  )
}
