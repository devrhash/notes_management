import { type FormEvent, useState } from 'react'
import { Button, EmptyState, ErrorAlert, Spinner } from '@/components/ui'
import { formatWhen } from '@/lib/format'
import { useAddComment, useComments, useDeleteComment } from '../hooks'
import styles from './CommentThread.module.css'

/** Comments on a note. The owner and everyone it is shared with can read and write them. */
export function CommentThread({ noteId, myUserId }: { noteId: number; myUserId: string | undefined }) {
  const [text, setText] = useState('')
  const { data: comments, isLoading, error } = useComments(noteId)
  const add = useAddComment(noteId)
  const remove = useDeleteComment(noteId)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    await add.mutateAsync(text)
    setText('')
  }

  return (
    <div className={styles.thread}>
      {isLoading && <Spinner />}
      <ErrorAlert error={error ?? remove.error} />
      {comments?.length === 0 && <EmptyState title="No comments yet" />}
      {comments && comments.length > 0 && (
        <ul className={styles.list}>
          {comments.map((c) => (
            <li key={c.id} className={[styles.comment, c.author.id === myUserId && styles.mine].filter(Boolean).join(' ')}>
              <div className={styles.head}>
                <span className={styles.author}>{c.author.id === myUserId ? 'You' : c.author.name}</span>
                <span>{formatWhen(c.created_at)}</span>
                {c.can_delete && (
                  <button
                    type="button"
                    className={styles.delete}
                    onClick={() => window.confirm('Delete this comment?') && remove.mutate(c.id)}
                    disabled={remove.isPending}
                  >
                    Delete
                  </button>
                )}
              </div>
              <p className={styles.text}>{c.text}</p>
            </li>
          ))}
        </ul>
      )}
      <form className={styles.form} onSubmit={onSubmit}>
        <label htmlFor={`comment-${noteId}`} className="visually-hidden">
          Write a comment
        </label>
        <textarea
          id={`comment-${noteId}`}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Write a comment…"
          maxLength={4000}
        />
        <ErrorAlert error={add.error} />
        <div>
          <Button type="submit" loading={add.isPending} disabled={!text.trim()}>
            Send
          </Button>
        </div>
      </form>
    </div>
  )
}
