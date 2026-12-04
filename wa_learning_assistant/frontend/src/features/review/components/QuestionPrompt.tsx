import type { Question } from '../api'
import { clozeParts } from '../lib/format'
import styles from './Review.module.css'

/** The question. A fill-in-the-blank question shows boxes; after "Show answer" the answer is in the box. */
export function QuestionPrompt({ question, revealed }: { question: Question; revealed: boolean }) {
  if (question.kind !== 'cloze') return <p className={styles.prompt}>{question.prompt}</p>
  const parts = clozeParts(question.prompt)
  return (
    <p className={styles.prompt}>
      {parts.map((part, i) => (
        <span key={i}>
          {part}
          {i < parts.length - 1 && (
            <span className={[styles.blank, revealed && styles.filled].filter(Boolean).join(' ')}>
              {revealed ? question.answer : ' '}
            </span>
          )}
        </span>
      ))}
    </p>
  )
}
