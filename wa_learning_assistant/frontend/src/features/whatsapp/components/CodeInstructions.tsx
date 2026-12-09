import { Alert, buttonClassName } from '@/components/ui'
import { type WhatsAppCode, waLink } from '../api'

/** How to send the one-time code: the exact text, the number, and a button that opens WhatsApp with it typed. */
export function CodeInstructions({ code, who = 'you' }: { code: WhatsAppCode; who?: string }) {
  const sender = who === 'you' ? 'From your phone, send' : `Ask ${who} to send, from that number,`
  return (
    <Alert tone="info">
      <div style={{ display: 'grid', gap: 'var(--space-2)' }}>
        <span>
          {sender} <strong style={{ fontFamily: 'monospace', fontSize: '1.05em' }}>{code.message}</strong> on WhatsApp
          to <strong>{code.number}</strong>. The code works until{' '}
          {new Date(code.expires_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}.
        </span>
        <span>
          <a className={buttonClassName({ variant: 'secondary', size: 'small' })} href={waLink(code.number, code.message)}
            target="_blank" rel="noreferrer">
            💬 Open WhatsApp
          </a>
        </span>
      </div>
    </Alert>
  )
}
