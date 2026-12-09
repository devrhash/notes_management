import { useState } from 'react'
import { Button, ErrorAlert, Spinner } from '@/components/ui'
import type { WhatsAppCode } from '../api'
import { useStartLink, useUnlink, useWhatsAppStatus } from '../hooks'
import { CodeInstructions } from './CodeInstructions'

const muted = { color: 'var(--color-text-muted)', fontSize: '0.875rem' } as const

/** Settings → WhatsApp: link your number to get your daily reminder and your study questions on WhatsApp. */
export function WhatsAppSettings() {
  const [code, setCode] = useState<WhatsAppCode | null>(null)
  const { data: status, isLoading, error } = useWhatsAppStatus({ poll: code !== null })
  const startLink = useStartLink()
  const unlink = useUnlink()

  if (isLoading) return <Spinner />
  if (error) return <ErrorAlert error={error} />
  if (!status?.available) return <p style={muted}>WhatsApp is not set up on this server.</p>

  if (status.linked) {
    return (
      <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
        <p>
          ✅ Linked to <strong>{status.linked.phone}</strong>.
          {status.linked.opted_out && ' You sent STOP, so nothing is sent now. Send START on WhatsApp to begin again.'}
        </p>
        <p style={muted}>
          Each day at your review hour you get one reminder when questions are due. Tap <em>Start review</em> (or
          send START), see each question, show the answer, and rate how well you remembered it.
        </p>
        <ErrorAlert error={unlink.error} />
        <div>
          <Button
            variant="secondary"
            loading={unlink.isPending}
            onClick={async () => {
              if (!window.confirm('Unlink this WhatsApp number? It gets no more questions from your account.')) return
              setCode(null)
              await unlink.mutateAsync()
            }}
          >
            Unlink
          </Button>
        </div>
      </div>
    )
  }

  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      <p style={muted}>
        Get your daily reminder and your study questions on WhatsApp, and the questions of notes that others share
        with you. You confirm your number with a one-time code.
      </p>
      {code ? (
        <>
          <CodeInstructions code={code} />
          <p style={muted}>
            <Spinner /> Waiting for your message…
          </p>
        </>
      ) : (
        <div>
          <Button loading={startLink.isPending} onClick={async () => setCode(await startLink.mutateAsync())}>
            💬 Link my WhatsApp number
          </Button>
        </div>
      )}
      <ErrorAlert error={startLink.error} />
    </div>
  )
}
