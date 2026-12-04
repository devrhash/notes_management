import { Button, Card, PageHeader } from '@/components/ui'
import { useAuth } from '@/features/auth'
import { NotificationSettings } from '@/features/notifications'

export function SettingsPage() {
  const { signOut } = useAuth()

  return (
    <>
      <PageHeader title="Settings" />
      <div style={{ display: 'grid', gap: 'var(--space-4)' }}>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>Notifications</h2>
          <NotificationSettings />
        </Card>
        <Card style={{ display: 'grid', gap: 'var(--space-3)' }}>
          <h2 style={{ fontSize: '1rem' }}>Account</h2>
          <p style={{ color: 'var(--color-text-muted)' }}>Sign out removes the token from this device only.</p>
          <Button variant="secondary" onClick={signOut}>
            Sign out
          </Button>
        </Card>
      </div>
    </>
  )
}
