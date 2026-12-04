import { useEffect } from 'react'
import { Outlet } from 'react-router'
import { AppLayout } from '@/components/layout'
import { useNotes } from '@/features/notes'
import { syncSubscription, useServiceWorkerMessages } from '@/features/notifications'
import { reviewApi, useReviewStats } from '@/features/review'

/** The signed-in shell: the navigation bar, the inbox count, and the link to the service worker. */
export function RootLayout() {
  useServiceWorkerMessages()
  const { data: pending } = useNotes({ pending: true, limit: 200 })
  const { data: reviews } = useReviewStats()

  useEffect(() => {
    syncSubscription().catch((e) => console.warn('Could not refresh the push subscription', e))
    // The daily review reminder comes at 08:00 in this time zone.
    reviewApi.setTimezone(Intl.DateTimeFormat().resolvedOptions().timeZone).catch(() => undefined)
  }, [])

  return (
    <AppLayout
      nav={[
        { to: '/', label: 'Record', icon: '🎙' },
        { to: '/inbox', label: 'Inbox', icon: '📥', count: pending?.length },
        { to: '/review', label: 'Review', icon: '🧠', count: reviews?.due_today },
        { to: '/topics', label: 'Topics', icon: '🗂' },
        { to: '/shared', label: 'Shared', icon: '👥' },
        { to: '/settings', label: 'Settings', icon: '⚙️' },
      ]}
    >
      <Outlet />
    </AppLayout>
  )
}
