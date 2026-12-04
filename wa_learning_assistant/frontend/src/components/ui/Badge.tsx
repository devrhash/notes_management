import type { ReactNode } from 'react'
import styles from './ui.module.css'

const TONES = { neutral: '', info: styles.badgeInfo, warning: styles.badgeWarning, error: styles.badgeError }

export function Badge({ tone = 'neutral', children }: { tone?: keyof typeof TONES; children: ReactNode }) {
  return <span className={[styles.badge, TONES[tone]].filter(Boolean).join(' ')}>{children}</span>
}
