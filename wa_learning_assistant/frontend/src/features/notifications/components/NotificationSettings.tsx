import { Alert, Button, ErrorAlert } from '@/components/ui'
import { usePushNotifications } from '../hooks/usePushNotifications'

export function NotificationSettings() {
  const { state, busy, error, testResult, enable, disable, sendTest } = usePushNotifications()

  return (
    <div style={{ display: 'grid', gap: 'var(--space-3)' }}>
      {state === 'unsupported' && (
        <Alert tone="warning">This browser cannot get push notifications. Use Chrome on Android, or Safari on iPhone.</Alert>
      )}
      {state === 'needs-install' && (
        <Alert tone="info">
          On iPhone and iPad, notifications work only in the installed app. Tap <strong>Share</strong>, then{' '}
          <strong>Add to Home Screen</strong>, and open the app from the home screen.
        </Alert>
      )}
      {state === 'denied' && (
        <Alert tone="warning">Notifications are blocked for this site. Allow them in the browser or phone settings.</Alert>
      )}
      {state === 'off' && (
        <>
          <p>Turn on notifications on each device that must ask you “Which topic?” for new voice notes.</p>
          <Button onClick={enable} loading={busy} block>
            Turn on notifications on this device
          </Button>
        </>
      )}
      {state === 'on' && (
        <>
          <Alert tone="success">Notifications are on for this device.</Alert>
          <div style={{ display: 'flex', gap: 'var(--space-2)', flexWrap: 'wrap' }}>
            <Button variant="secondary" onClick={sendTest} loading={busy}>
              Send a test notification
            </Button>
            <Button variant="ghost" onClick={disable} disabled={busy}>
              Turn off
            </Button>
          </div>
        </>
      )}
      {testResult && <Alert>{testResult}</Alert>}
      <ErrorAlert error={error} />
    </div>
  )
}
