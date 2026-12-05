import { Link, useParams } from 'react-router'
import { NoteDetail } from '@/features/note-detail'
import { useNote, useNotes } from '@/features/notes'
import { noteTitle, readingMinutes } from '@/lib/noteText'
import styles from '../Library.module.css'

/** The right pane for one note, with the previous and next note of the same topic. */
export function LibraryNote() {
  const params = useParams()
  const topicId = Number(params.topicId)
  const noteId = Number(params.noteId)
  const { data: note } = useNote(noteId)
  const { data: siblings } = useNotes({ topicId, limit: 200 })

  const index = siblings?.findIndex((n) => n.id === noteId) ?? -1
  const newer = index > 0 ? siblings?.[index - 1] : undefined
  const older = index >= 0 ? siblings?.[index + 1] : undefined
  const minutes = note ? readingMinutes(note.text) : 0
  const link = (id: number) => `/topics/${topicId}/notes/${id}`

  return (
    <article className={styles.noteView}>
      {note && note.text && (
        <p className={styles.noteMeta}>
          📖 About {minutes} min read{index >= 0 && siblings ? ` · note ${index + 1} of ${siblings.length}` : ''}
        </p>
      )}
      <NoteDetail noteId={noteId} afterDelete={() => `/topics/${topicId}`} />
      {(newer || older) && (
        <nav className={styles.pager} aria-label="Other notes in this topic">
          {newer ? (
            <Link to={link(newer.id)} className={styles.pagerLink}>
              <span className={styles.pagerLabel}>← Newer</span>
              <span className={styles.pagerTitle}>{noteTitle(newer.text, 40) || 'Note'}</span>
            </Link>
          ) : (
            <span />
          )}
          {older && (
            <Link to={link(older.id)} className={[styles.pagerLink, styles.pagerNext].join(' ')}>
              <span className={styles.pagerLabel}>Older →</span>
              <span className={styles.pagerTitle}>{noteTitle(older.text, 40) || 'Note'}</span>
            </Link>
          )}
        </nav>
      )}
      {!older && siblings && siblings.length > 1 && index === siblings.length - 1 && (
        <p className={styles.hintLine}>🎉 You reached the first note of this topic. Well done!</p>
      )}
    </article>
  )
}
