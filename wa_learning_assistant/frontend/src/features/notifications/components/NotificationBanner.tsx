import { Link } from 'react-router'
import { Alert } from '@/components/ui'
import { usePushNotifications } from '../hooks/usePushNotifications'

/** A reminder on the inbox when this device does not get notifications yet. */
export function NotificationBanner() {
  const { state } = usePushNotifications()
  if (state === 'on' || state === 'unsupported') return null
  return (
    <Alert tone="info">
      This device does not get notifications for new voice notes. <Link to="/settings">Turn them on</Link>.
    </Alert>
  )
}
