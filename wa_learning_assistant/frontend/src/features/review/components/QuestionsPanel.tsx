import { useState } from 'react'
import { Alert, Button, ErrorAlert, Spinner } from '@/components/ui'
import { useGenerateQuestions, useNoteQuestions, useRetireQuestion } from '../hooks'
import styles from './Review.module.css'

/** On the owner's note page: the study questions of this note, and "Make questions now". */
export function QuestionsPanel({ noteId, hasText }: { noteId: number; hasText: boolean }) {
  const { data: questions, isLoading } = useNoteQuestions(noteId)
  const generate = useGenerateQuestions(noteId)
  const retire = useRetireQuestion()
  const [result, setResult] = useState<string | null>(null)

  async function makeNow() {
    setResult(null)
    const r = await generate.mutateAsync()
    setResult(
      r.added || r.retired
        ? `${r.added} new, ${r.retired} removed (their part of the note changed). ${r.total} in total.`
        : 'No change: the note has the same text as when its questions were made.',
    )
  }

  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <p style={{ color: 'var(--color-text-muted)', fontSize: '0.875rem' }}>
        Each night the app makes questions from notes that changed (when the note has a topic). Each question
        quotes the sentence of your note that gives the answer.
      </p>
      <div>
        <Button variant="secondary" onClick={makeNow} loading={generate.isPending} disabled={!hasText}>
          ✨ Make questions now
        </Button>
      </div>
      {result && <Alert tone="success">{result}</Alert>}
      <ErrorAlert error={generate.error ?? retire.error} />
      {isLoading && <Spinner />}
      {questions && questions.length > 0 && (
        <ul className={styles.list}>
          {questions.map((q) => (
            <li key={q.id} className={styles.item}>
              <div className={styles.itemHead}>
                <span className={styles.itemPrompt}>{q.prompt}</span>
                <button
                  type="button"
                  className={styles.linkButton}
                  onClick={() => window.confirm('Remove this question?') && retire.mutate(q.id)}
                  aria-label="Remove this question"
                >
                  ✕
                </button>
              </div>
              <span>{q.answer}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
