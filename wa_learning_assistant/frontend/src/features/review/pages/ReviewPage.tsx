import { useCallback, useEffect, useRef, useState } from 'react'
import { Link } from 'react-router'
import { Button, Card, EmptyState, ErrorAlert, Loading, PageHeader, buttonClassName } from '@/components/ui'
import { plural } from '@/lib/format'
import type { Rating, ReviewItem } from '../api'
import styles from '../components/Review.module.css'
import { QuestionPrompt } from '../components/QuestionPrompt'
import { useAnswer, useDueQuestions, useRetireQuestion } from '../hooks'
import { formatInterval } from '../lib/format'

const RATINGS: { rating: Rating; label: string; key: string; className?: string }[] = [
  { rating: 1, label: 'Again', key: '1', className: styles.again },
  { rating: 2, label: 'Hard', key: '2' },
  { rating: 3, label: 'Good', key: '3' },
  { rating: 4, label: 'Easy', key: '4', className: styles.easy },
]

/** Today's questions, one at a time. Think of the answer, show it, then say how well you knew it. */
export function ReviewPage() {
  const { data, isLoading, error, refetch, isFetching } = useDueQuestions()
  // The session: the list from the server, plus the questions you rated "Again" (they come back at the end).
  const [queue, setQueue] = useState<ReviewItem[] | null>(null)
  const [done, setDone] = useState(0)
  const [revealed, setRevealed] = useState(false)
  const shownAt = useRef(0)
  const answer = useAnswer()
  const retire = useRetireQuestion()

  const items = queue ?? data ?? []
  const current = items[0]
  const total = done + items.length

  useEffect(() => {
    shownAt.current = performance.now()
  }, [current?.id])

  const next = useCallback(
    (again: boolean) => {
      setQueue((q) => {
        const [first, ...rest] = q ?? data ?? []
        return again && first ? [...rest, first] : rest
      })
      if (!again) setDone((n) => n + 1)
      setRevealed(false)
    },
    [data],
  )

  const rate = useCallback(
    async (rating: Rating) => {
      if (!current || answer.isPending) return
      await answer.mutateAsync({ id: current.id, rating, durationMs: Math.round(performance.now() - shownAt.current) })
      next(rating === 1)
    },
    [answer, current, next],
  )

  async function markWrong() {
    if (!current || !window.confirm('This question is wrong or not useful. Remove it?')) return
    await retire.mutateAsync(current.id)
    next(false)
  }

  // Keyboard: Space shows the answer; 1-4 rate it.
  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (event.target instanceof HTMLElement && event.target.closest('input, textarea, [contenteditable]')) return
      if (!revealed && (event.key === ' ' || event.key === 'Enter')) {
        event.preventDefault()
        setRevealed(true)
      } else if (revealed && ['1', '2', '3', '4'].includes(event.key)) {
        void rate(Number(event.key) as Rating)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [revealed, rate])

  async function checkAgain() {
    setQueue(null)
    setDone(0)
    await refetch()
  }

  return (
    <>
      <PageHeader
        title="Review"
        subtitle={current ? `${done + 1} of ${total}` : 'Questions from your notes, at the right time.'}
      />
      {isLoading && <Loading />}
      <ErrorAlert error={error ?? answer.error ?? retire.error} />

      {data && !current && (
        <EmptyState
          title={done ? `Done for now: ${plural(done, 'question')} reviewed` : 'Nothing to review'}
          action={
            <Button variant="secondary" onClick={checkAgain} loading={isFetching}>
              Check again
            </Button>
          }
        >
          {done
            ? 'Come back tomorrow. You get a notification in the morning when questions are due.'
            : 'New questions come each night from notes that you filed under a topic. Or open a note and tap “Make questions now”.'}
        </EmptyState>
      )}

      {current && (
        <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <div className={styles.progress} aria-hidden="true">
            <div className={styles.progressBar} style={{ width: `${(done / Math.max(total, 1)) * 100}%` }} />
          </div>
          <Card className={styles.card}>
            <div className={styles.meta}>
              <span>{current.kind === 'cloze' ? 'Fill in the blank' : 'Question'}</span>
              {current.note_topic && <span>· {current.note_topic}</span>}
            </div>
            <QuestionPrompt question={current} revealed={revealed} />

            {!revealed ? (
              <Button block onClick={() => setRevealed(true)}>
                Show answer
              </Button>
            ) : (
              <>
                {current.kind === 'qa' && <p className={styles.answer}>{current.answer}</p>}
                <p className={styles.evidence}>From your note: “{current.evidence}”</p>
                <div className={styles.ratings} role="group" aria-label="How well did you know it?">
                  {RATINGS.map(({ rating, label, key, className }) => (
                    <button
                      key={rating}
                      type="button"
                      className={[styles.rating, className].filter(Boolean).join(' ')}
                      onClick={() => rate(rating)}
                      disabled={answer.isPending}
                      title={`${label} (key ${key})`}
                    >
                      {label}
                      <small>{formatInterval(current.intervals[`${rating}`])}</small>
                    </button>
                  ))}
                </div>
              </>
            )}
          </Card>
          <div className={styles.links}>
            <Link to={`/notes/${current.note_id}`}>Open the note</Link>
            <button type="button" className={styles.linkButton} onClick={markWrong} disabled={retire.isPending}>
              This question is wrong
            </button>
          </div>
        </div>
      )}

      {data && data.length === 0 && done === 0 && (
        <p style={{ marginTop: 'var(--space-4)', textAlign: 'center' }}>
          <Link className={buttonClassName({ variant: 'ghost' })} to="/topics">
            Go to your topics
          </Link>
        </p>
      )}
    </>
  )
}
