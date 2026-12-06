import { NavLink } from 'react-router'
import { ErrorAlert, Spinner } from '@/components/ui'
import { formatWhen } from '@/lib/format'
import { MIN_QUERY, useNoteSearch } from '../hooks'
import styles from '../Search.module.css'
import { Highlighted } from './Highlighted'

interface Props {
  query: string
  activeNoteId?: number
}

/** The notes that hold every word of the query, the best first, each with the text around its first match. */
export function SearchResults({ query, activeNoteId }: Props) {
  const { data: hits, isFetching, error } = useNoteSearch(query)
  const short = query.trim().length < MIN_QUERY

  return (
    <section className={styles.results} aria-label="Notes found" aria-busy={isFetching || undefined}>
      <h3 className={styles.heading}>
        Notes {isFetching && <Spinner />}
        {!short && hits && <span className={styles.count}>{hits.length}</span>}
      </h3>
      <ErrorAlert error={error} />
      {short ? (
        <p className={styles.hint}>Type at least {MIN_QUERY} letters to search in your notes.</p>
      ) : hits && hits.length === 0 ? (
        <p className={styles.hint}>No note has all these words. Try fewer words, or the start of a word.</p>
      ) : (
        <ul className={styles.list}>
          {hits?.map((hit) => (
            <li key={hit.note_id}>
              <NavLink
                to={hit.topic_id ? `/topics/${hit.topic_id}/notes/${hit.note_id}` : `/notes/${hit.note_id}`}
                className={[styles.hit, hit.note_id === activeNoteId && styles.active].filter(Boolean).join(' ')}
                aria-current={hit.note_id === activeNoteId ? 'page' : undefined}
              >
                <span className={styles.title}>
                  <span aria-hidden="true">{hit.has_audio ? '🎙' : '📝'}</span> {hit.title || 'Untitled note'}
                </span>
                <span className={styles.snippet}>
                  <Highlighted text={hit.snippet} ranges={hit.highlights} className={styles.mark} />
                </span>
                <span className={styles.meta}>
                  {hit.topic_path ? hit.topic_path.split('/').join(' › ') : 'Inbox'} · {formatWhen(hit.created_at)}
                </span>
              </NavLink>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}
