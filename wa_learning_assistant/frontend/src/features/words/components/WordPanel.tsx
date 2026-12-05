import { useEffect, useRef } from 'react'
import { Link } from 'react-router'
import { Button, ErrorAlert, Loading } from '@/components/ui'
import { formatWhen, plural } from '@/lib/format'
import { useDeleteWord, useWord } from '../hooks'
import { useWordPanel } from '../wordPanel'
import styles from '../Words.module.css'

/** The side panel with the details of the open word. Escape or ✕ closes it. */
export function WordPanel() {
  const { wordId, close, visiting, visitError } = useWordPanel()
  // Wait for the visit: its reply has the new count, so a second request is not necessary.
  const { data: word, isLoading, error } = useWord(wordId, !visiting)
  const deleteWord = useDeleteWord()
  const closeRef = useRef<HTMLButtonElement>(null)

  useEffect(() => {
    if (wordId === null) return
    closeRef.current?.focus()
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && close()
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [wordId, close])

  if (wordId === null) return null

  async function remove() {
    if (!word || !window.confirm(`Remove “${word.term}” from your words?`)) return
    await deleteWord.mutateAsync(word.id)
    close()
  }

  return (
    <aside className={styles.panel} aria-label="Word details">
      <div className={styles.panelHead}>
        <h2 className={styles.panelTitle}>{word?.term ?? 'Word'}</h2>
        <button ref={closeRef} type="button" className={styles.close} onClick={close} aria-label="Close the word panel">
          ✕
        </button>
      </div>

      {(isLoading || (visiting && !word)) && <Loading />}
      <ErrorAlert error={error ?? visitError ?? deleteWord.error} />

      {word && (
        <div className={styles.panelBody}>
          <p className={styles.panelMeta}>
            <Link to={`/topics/${word.topic_id}`} className={styles.topicChip}>
              {word.topic_path.split('/').join(' › ')}
            </Link>
            <span>👁 Visited {plural(word.visit_count, 'time')}</span>
          </p>

          {word.summary && <p className={styles.summary}>{word.summary}</p>}
          {word.explanation && <p>{word.explanation}</p>}

          {word.examples.length > 0 && (
            <section>
              <h3 className={styles.subhead}>Examples</h3>
              <ul className={styles.bullets}>
                {word.examples.map((x) => (
                  <li key={x}>{x}</li>
                ))}
              </ul>
            </section>
          )}

          {word.related.length > 0 && (
            <section>
              <h3 className={styles.subhead}>Related</h3>
              <p className={styles.chips}>
                {word.related.map((x) => (
                  <span key={x} className={styles.chip}>
                    {x}
                  </span>
                ))}
              </p>
            </section>
          )}

          <p className={styles.source}>
            ✨ From the AI, from general knowledge (not from your notes). Looked up {formatWhen(word.created_at)}.
          </p>
          <div>
            <Button variant="ghost" size="small" onClick={remove} loading={deleteWord.isPending}>
              Remove word
            </Button>
          </div>
        </div>
      )}
    </aside>
  )
}
