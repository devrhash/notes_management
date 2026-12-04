import type { ReactNode } from 'react'
import styles from './ui.module.css'

export type AlertTone = 'info' | 'success' | 'warning' | 'error'

export function Alert({ tone = 'info', children }: { tone?: AlertTone; children: ReactNode }) {
  return (
    <div className={`${styles.alert} ${styles[tone]}`} role={tone === 'error' ? 'alert' : 'status'}>
      {children}
    </div>
  )
}

export function ErrorAlert({ error }: { error: unknown }) {
  if (!error) return null
  return <Alert tone="error">{error instanceof Error ? error.message : 'Something went wrong.'}</Alert>
}
