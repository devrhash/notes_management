import { ReadingControls } from '@/components/layout'
import { Button, Card, PageHeader } from '@/components/ui'
import { useAuth } from '@/features/auth'
import { NotificationSettings } from '@/features/notifications'
import { WhatsAppSettings } from '@/features/whatsapp'

export function SettingsPage() {
  const { signOut, email, name } = useAuth()

  return (
    <>
      <PageHeader title="Settings" />
      <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>Reading comfort</h2>
          <p style={{ color: 'var(--color-text-muted)' }}>
            Choose soft colours and a text size that is easy on your eyes. Night is dark grey, not black, for evening
            reading. This device keeps your choice.
          </p>
          <ReadingControls />
        </Card>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>Notifications</h2>
          <NotificationSettings />
        </Card>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>WhatsApp</h2>
          <WhatsAppSettings />
        </Card>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>Account</h2>
          <p>
            Signed in as <strong>{name || email}</strong>
            {name && <span style={{ color: 'var(--color-text-muted)' }}> · {email}</span>}
          </p>
          <p style={{ color: 'var(--color-text-muted)' }}>
            Sign out works on this device only. This device then stops getting your notifications.
          </p>
          <Button variant="secondary" onClick={signOut}>
            Sign out
          </Button>
        </Card>
      </div>
    </>
  )
}
