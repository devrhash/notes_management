import { type FormEvent, useState } from 'react'
import { Button } from '@/components/ui'
import styles from './Capture.module.css'

interface TextNoteFormProps {
  onSave: (text: string) => Promise<unknown>
  busy: boolean
}

export function TextNoteForm({ onSave, busy }: TextNoteFormProps) {
  const [text, setText] = useState('')

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    await onSave(text)
    setText('')
  }

  return (
    <form className={styles.section} onSubmit={onSubmit}>
      <label htmlFor="text-note" className="visually-hidden">
        Note text
      </label>
      <textarea
        id="text-note"
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Type a note…"
        maxLength={20000}
      />
      <Button type="submit" variant="secondary" loading={busy} disabled={!text.trim()}>
        Save text note
      </Button>
    </form>
  )
}
