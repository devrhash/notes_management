import { useState } from 'react'
import { Spinner } from '@/components/ui'
import { plural } from '@/lib/format'
import { useTopicWords } from '../hooks'
import { useWordPanel } from '../wordPanel'
import styles from '../Words.module.css'

interface Props {
  topicId: number
  /** Also the words of the topics below this one. */
  subtopics: boolean
  /** sidebar: a small header in the topic tree, hidden when the topic has no words. pane: a section on the topic page. */
  variant: 'sidebar' | 'pane'
}

/** The "Words" header of a topic. Open it to see every word with the number of visits; click a word to open it. */
export function TopicWords({ topicId, subtopics, variant }: Props) {
  const [open, setOpen] = useState(false)
  const { data: words, isLoading } = useTopicWords(topicId, { subtopics })
  const { wordId, openWord } = useWordPanel()
  const count = words?.length ?? 0
  const sidebar = variant === 'sidebar'

  if (sidebar && count === 0) return null
  const listId = `topic-words-${variant}-${topicId}`

  return (
    <div className={sidebar ? styles.sidebarWords : styles.paneWords}>
      <button
        type="button"
        className={sidebar ? styles.wordsHeaderSmall : styles.wordsHeader}
        aria-expanded={open}
        aria-controls={listId}
        onClick={() => setOpen((v) => !v)}
      >
        <span className={open ? styles.chevronOpen : styles.chevron} aria-hidden="true">
          ▸
        </span>
        <span className={styles.wordsTitle}>🔤 Words{sidebar ? '' : ' in this topic'}</span>
        {isLoading ? <Spinner /> : <span className={styles.pill} aria-label={plural(count, 'word')}>{count}</span>}
      </button>

      {open && (
        <div id={listId}>
          {count === 0 ? (
            <p className={styles.empty}>No words yet. Select a word in a note of this topic and tap “Look up”.</p>
          ) : (
            <ul className={styles.wordList}>
              {words?.map((w) => (
                <li key={w.id}>
                  <button
                    type="button"
                    className={[styles.wordRow, w.id === wordId && styles.wordActive].filter(Boolean).join(' ')}
                    onClick={() => openWord(w.id)}
                    title={w.summary}
                  >
                    <span className={styles.wordTerm}>
                      {w.term}
                      {!sidebar && w.topic_id !== topicId && (
                        <span className={styles.wordTopic}> · {w.topic_path.split('/').pop()}</span>
                      )}
                    </span>
                    {!sidebar && w.summary && <span className={styles.wordSummary}>{w.summary}</span>}
                    <span className={styles.visits} aria-label={`Visited ${plural(w.visit_count, 'time')}`}>
                      👁 {w.visit_count}
                    </span>
                  </button>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  )
}
