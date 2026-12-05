import { useBreakReminder } from '@/hooks/useBreakReminder'
import styles from '../Library.module.css'

/** A gentle reminder to rest the eyes after 20 minutes of reading. */
export function BreakReminder() {
  const { due, dismiss } = useBreakReminder(20)
  if (!due) return null
  return (
    <div className={styles.breakReminder} role="status">
      <span aria-hidden="true">🌿</span>
      <p>
        <strong>Time for a short eye break.</strong> You have read for 20 minutes. Look at something far away for
        20 seconds, and blink a few times. Your eyes will thank you.
      </p>
      <button type="button" className={styles.breakButton} onClick={dismiss}>
        Done
      </button>
    </div>
  )
}
