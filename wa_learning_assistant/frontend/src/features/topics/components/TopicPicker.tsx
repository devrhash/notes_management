import { type FormEvent, useState } from 'react'
import { Button } from '@/components/ui'
import { useRecentTopics } from '../hooks'
import { TopicInput } from './TopicInput'
import styles from './TopicPicker.module.css'

interface TopicPickerProps {
  /** Called with the chosen topic path. */
  onPick: (path: string) => void
  busy?: boolean
}

/** The answer to "Which topic?": one tap on a recent topic, or type a new path. */
export function TopicPicker({ onPick, busy = false }: TopicPickerProps) {
  const { data: recent = [] } = useRecentTopics()
  const [typed, setTyped] = useState('')

  function onSubmit(event: FormEvent) {
    event.preventDefault()
    if (typed.trim()) onPick(typed.trim())
  }

  return (
    <div className={styles.picker}>
      {recent.length > 0 && (
        <>
          <p className={styles.heading}>Recent topics</p>
          <div className={styles.chips}>
            {recent.map((t) => (
              <button key={t.id} type="button" className={styles.chip} disabled={busy} onClick={() => onPick(t.path)}>
                {t.path}
              </button>
            ))}
          </div>
        </>
      )}
      <form className={styles.newRow} onSubmit={onSubmit}>
        <TopicInput value={typed} onChange={setTyped} label={recent.length ? 'Or another topic' : 'Topic'} />
        <Button type="submit" loading={busy} disabled={!typed.trim()}>
          Save
        </Button>
      </form>
    </div>
  )
}
