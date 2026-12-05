import { useState } from 'react'
import { Link } from 'react-router'
import { ReadingControls } from '@/components/layout'
import { AudioList, useNotes } from '@/features/notes'
import type { Topic } from '@/features/topics'
import styles from '../Library.module.css'

/**
 * The upper part of the reading pane: where you are, the button that shows every recording of the open topic
 * (or of all your notes on the start page), and the reading comfort controls.
 */
export function PaneToolbar({ topic }: { topic?: Topic }) {
  const [showAudio, setShowAudio] = useState(false)
  const { data: notes } = useNotes(topic ? { topicId: topic.id, limit: 200 } : { limit: 200 })
  const recordings = notes?.filter((n) => n.has_audio).length ?? 0

  return (
    <div className={styles.toolbar}>
      <div className={styles.toolbarRow}>
        <div className={styles.crumbs}>
          {topic && (
            <Link to="/topics" className={styles.backLink}>
              ← Library
            </Link>
          )}
          <span className={styles.crumbText}>{topic ? topic.path.split('/').join(' › ') : 'Start'}</span>
        </div>
        <div className={styles.toolbarActions}>
          <button
            type="button"
            className={[styles.audioToggle, showAudio && styles.audioToggleOn].filter(Boolean).join(' ')}
            aria-expanded={showAudio}
            aria-controls="pane-audio"
            onClick={() => setShowAudio((v) => !v)}
          >
            🎧 {topic ? 'Audio in this topic' : 'All audio'}
            <span className={styles.pill}>{recordings}</span>
          </button>
          <ReadingControls />
        </div>
      </div>
      {showAudio && (
        <section id="pane-audio" className={styles.audioPanel} aria-label="Recordings">
          <h2 className={styles.audioHeading}>
            {topic ? `Recordings in ${topic.title}` : 'All your recordings'}
            <span className={styles.audioHint}> · newest first, sub-topics included</span>
          </h2>
          <AudioList
            notes={notes ?? []}
            linkTo={(note) => (note.topic_id ? `/topics/${note.topic_id}/notes/${note.id}` : `/notes/${note.id}`)}
          />
        </section>
      )}
    </div>
  )
}
