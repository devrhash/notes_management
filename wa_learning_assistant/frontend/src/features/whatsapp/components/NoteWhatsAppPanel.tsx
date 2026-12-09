import { type FormEvent, useState } from 'react'
import { Link } from 'react-router'
import { Badge, Button, ErrorAlert, Spinner } from '@/components/ui'
import type { WhatsAppAdded, WhatsAppSubscriber } from '../api'
import {
  useAddNumber,
  useRemoveNumber,
  useSubscribeMe,
  useSubscribers,
  useUnsubscribeMe,
  useWhatsAppStatus,
} from '../hooks'
import { CodeInstructions } from './CodeInstructions'

const muted = { color: 'var(--color-text-muted)', fontSize: '0.875rem' } as const

/** On a note page: who gets the questions of this note on WhatsApp. Shows nothing when WhatsApp is off. */
export function NoteWhatsAppPanel({ noteId, isOwner }: { noteId: number; isOwner: boolean }) {
  const { data: status } = useWhatsAppStatus()
  if (!status?.available) return null
  return isOwner ? <OwnerPanel noteId={noteId} /> : <RecipientPanel noteId={noteId} linked={status.linked !== null} />
}

function StatusBadge({ s }: { s: WhatsAppSubscriber }) {
  if (s.stopped) return <Badge tone="error">Stopped</Badge>
  if (!s.confirmed) return <Badge tone="warning">Waiting for the code</Badge>
  return <Badge tone="info">Active</Badge>
}

/** The owner adds any WhatsApp number. The person gets the questions after they send the code from it. */
function OwnerPanel({ noteId }: { noteId: number }) {
  const [phone, setPhone] = useState('')
  const [name, setName] = useState('')
  const [added, setAdded] = useState<WhatsAppAdded | null>(null)
  const { data: subscribers, isLoading } = useSubscribers(noteId)
  const add = useAddNumber(noteId)
  const remove = useRemoveNumber(noteId)

  async function onSubmit(event: FormEvent) {
    event.preventDefault()
    setAdded(await add.mutateAsync({ phone, name }))
    setPhone('')
    setName('')
  }

  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <p style={muted}>
        Add a WhatsApp number to send this note's questions to it: the questions it has now and the ones made later.
        The person needs no account. Nothing is sent before they confirm with a code. Your own questions go to your
        number from <Link to="/settings">Settings</Link>.
      </p>
      <form onSubmit={onSubmit} style={{ display: 'flex', gap: 'var(--space-2)', alignItems: 'end', flexWrap: 'wrap' }}>
        <div style={{ flex: '2 1 12rem' }}>
          <label htmlFor={`wa-phone-${noteId}`}>WhatsApp number with country code</label>
          <input id={`wa-phone-${noteId}`} type="tel" inputMode="tel" value={phone} required
            placeholder="+91 98765 43210" onChange={(e) => setPhone(e.target.value)} />
        </div>
        <div style={{ flex: '1 1 8rem' }}>
          <label htmlFor={`wa-name-${noteId}`}>Name (optional)</label>
          <input id={`wa-name-${noteId}`} value={name} maxLength={120} onChange={(e) => setName(e.target.value)} />
        </div>
        <Button type="submit" loading={add.isPending}>
          Add
        </Button>
      </form>
      {added?.code && <CodeInstructions code={added.code} who={added.subscriber.name || added.subscriber.phone} />}
      {added && !added.code && <p style={muted}>✅ {added.subscriber.phone} is confirmed already and gets the questions now.</p>}
      <ErrorAlert error={add.error ?? remove.error} />
      {isLoading && <Spinner />}
      {subscribers && subscribers.length > 0 && (
        <ul style={{ listStyle: 'none', margin: 0, padding: 0, display: 'grid', gap: 'var(--space-2)' }}>
          {subscribers.map((s) => (
            <li key={s.contact_id} style={{ display: 'flex', alignItems: 'center', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
              <span style={{ flex: 1 }}>
                <strong>{s.name || s.phone}</strong>
                {s.name && <span style={{ color: 'var(--color-text-muted)' }}> · {s.phone}</span>}
              </span>
              <StatusBadge s={s} />
              <Button variant="ghost" size="small" disabled={remove.isPending}
                onClick={async () => {
                  if (!window.confirm(`Stop sending this note's questions to ${s.name || s.phone}?`)) return
                  await remove.mutateAsync(s.contact_id)
                }}>
                Remove
              </Button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

/** A user the note is shared with: get its questions on their own linked number, or stop them. */
function RecipientPanel({ noteId, linked }: { noteId: number; linked: boolean }) {
  const { data: subscribers, isLoading } = useSubscribers(noteId)
  const subscribe = useSubscribeMe(noteId)
  const unsubscribe = useUnsubscribeMe(noteId)
  const mine = subscribers?.find((s) => s.is_me)

  if (!linked) {
    return (
      <p style={muted}>
        Link your WhatsApp number in <Link to="/settings">Settings</Link> to get this note's questions on WhatsApp.
      </p>
    )
  }
  if (isLoading) return <Spinner />
  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <p style={muted}>
        {mine
          ? '✅ You get this note’s questions on WhatsApp, also the new ones. Your answers keep your own schedule.'
          : 'Get this note’s questions on WhatsApp: the ones it has now, and the ones made later.'}
      </p>
      <ErrorAlert error={subscribe.error ?? unsubscribe.error} />
      <div>
        {mine ? (
          <Button variant="secondary" loading={unsubscribe.isPending} onClick={() => unsubscribe.mutate()}>
            Stop the questions
          </Button>
        ) : (
          <Button loading={subscribe.isPending} onClick={() => subscribe.mutate()}>
            💬 Get questions on WhatsApp
          </Button>
        )}
      </div>
    </div>
  )
}
