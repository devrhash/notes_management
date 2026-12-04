import { type FormEvent, useState } from 'react'
import { Alert, Button, ErrorAlert, Spinner } from '@/components/ui'
import { useShareNote, useShares, useUnshareNote } from '../hooks'

/** The owner shares one note with other users of the app. They can read it and comment; they cannot change it. */
export function SharePanel({ noteId }: { noteId: number }) {
  const [email, setEmail] = useState('')
  const [done, setDone] = useState<string | null>(null)
  const { data: shares, isLoading } = useShares(noteId)
  const share = useShareNote(noteId)
  const unshare = useUnshareNote(noteId)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setDone(null)
    const added = await share.mutateAsync(email)
    setDone(`Shared with ${added.user.name}. It is in their Shared folder now.`)
    setEmail('')
  }

  async function remove(userId: string, name: string) {
    if (!window.confirm(`Stop sharing this note with ${name}?`)) return
    await unshare.mutateAsync(userId)
  }

  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <form onSubmit={onSubmit} style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'end' }}>
        <div style={{ flex: 1 }}>
          <label htmlFor="share-email">Email of a person who uses this app</label>
          <input
            id="share-email"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="friend@example.com"
            required
          />
        </div>
        <Button type="submit" loading={share.isPending}>
          Share
        </Button>
      </form>
      <p style={{ color: 'var(--color-text-muted)', fontSize: '0.8125rem' }}>
        No email is sent. The note shows in their Shared folder and they get a notification. They can read it and
        comment, but they cannot change it.
      </p>
      {done && <Alert tone="success">{done}</Alert>}
      <ErrorAlert error={share.error ?? unshare.error} />
      {isLoading && <Spinner />}
      {shares && shares.length > 0 && (
        <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: 'var(--space-2)' }}>
          {shares.map((s) => (
            <li key={s.user.id} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)' }}>
              <span style={{ flex: 1 }}>
                <strong>{s.user.name}</strong>
                {s.user.name !== s.user.email && (
                  <span style={{ color: 'var(--color-text-muted)' }}> · {s.user.email}</span>
                )}
              </span>
              <Button variant="ghost" size="small" onClick={() => remove(s.user.id, s.user.name)} disabled={unshare.isPending}>
                Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
