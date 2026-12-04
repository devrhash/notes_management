import type { ReactNode } from 'react'
import { Button } from '@/components/ui'
import styles from './Editor.module.css'

interface FullScreenEditorProps {
  title: string
  onCancel: () => void
  onSave: () => void
  saving: boolean
  canSave: boolean
  children: ReactNode
  /** Under the text: for example the topic field and errors. */
  footer?: ReactNode
}

/** A page with no navigation bar: only the text, the toolbar, Cancel and Save. */
export function FullScreenEditor({ title, onCancel, onSave, saving, canSave, children, footer }: FullScreenEditorProps) {
  return (
    <div className={styles.screen}>
      <header className={styles.header}>
        <Button variant="ghost" size="small" onClick={onCancel} disabled={saving}>
          Cancel
        </Button>
        <h1 className={styles.title}>{title}</h1>
        <Button size="small" onClick={onSave} loading={saving} disabled={!canSave}>
          Save
        </Button>
      </header>
      <div className={styles.body}>{children}</div>
      {footer && <div className={styles.footer}>{footer}</div>}
    </div>
  )
}
