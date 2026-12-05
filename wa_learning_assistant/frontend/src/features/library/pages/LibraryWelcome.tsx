import { Link } from 'react-router'
import { buttonClassName } from '@/components/ui'
import { useAuth } from '@/features/auth'
import { useReviewStats } from '@/features/review'
import { useTopics } from '@/features/topics'
import { encouragement, greeting, quoteOfTheDay } from '@/lib/motivation'
import styles from '../Library.module.css'

/** The right pane before you open a topic: a greeting, the quote of the day, and your progress. */
export function LibraryWelcome() {
  const { name, email } = useAuth()
  const { data: topics } = useTopics()
  const { data: reviews } = useReviewStats()
  const quote = quoteOfTheDay()
  const notes = topics?.filter((t) => t.parent_id === null).reduce((sum, t) => sum + t.note_count, 0) ?? 0
  const due = reviews?.due_today ?? 0
  const firstName = (name || email || '').split(/[\s@]/)[0]

  return (
    <div className={styles.welcome}>
      <header>
        <h1 className={styles.welcomeTitle}>
          {greeting()}
          {firstName && `, ${firstName}`} 👋
        </h1>
        <p className={styles.welcomeLead}>{encouragement(notes, due)}</p>
      </header>

      <figure className={styles.quote}>
        <blockquote>“{quote.text}”</blockquote>
        <figcaption>— {quote.by}</figcaption>
      </figure>

      <div className={styles.stats}>
        <div className={styles.stat}>
          <span className={styles.statValue}>{topics?.length ?? 0}</span>
          <span className={styles.statLabel}>topics</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{notes}</span>
          <span className={styles.statLabel}>notes</span>
        </div>
        <div className={styles.stat}>
          <span className={styles.statValue}>{reviews?.total ?? 0}</span>
          <span className={styles.statLabel}>study questions</span>
        </div>
        <div className={[styles.stat, due > 0 && styles.statHighlight].filter(Boolean).join(' ')}>
          <span className={styles.statValue}>{due}</span>
          <span className={styles.statLabel}>due today</span>
        </div>
      </div>

      <div className={styles.welcomeActions}>
        {due > 0 && (
          <Link className={buttonClassName()} to="/review">
            🧠 Start today’s review
          </Link>
        )}
        <Link className={buttonClassName({ variant: due > 0 ? 'secondary' : 'primary' })} to="/">
          🎙 Record a note
        </Link>
      </div>

      <p className={styles.hintLine}>Pick a topic on the left to start reading. Take it one note at a time. 🌱</p>
    </div>
  )
}
