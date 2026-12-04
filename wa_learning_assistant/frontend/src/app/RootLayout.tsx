import { useEffect } from 'react'
import { Outlet } from 'react-router'
import { AppLayout } from '@/components/layout'
import { useNotes } from '@/features/notes'
import { syncSubscription, useServiceWorkerMessages } from '@/features/notifications'

/** The signed-in shell: the navigation bar, the inbox count, and the link to the service worker. */
export function RootLayout() {
  useServiceWorkerMessages()
  const { data: pending } = useNotes({ pending: true, limit: 200 })

  useEffect(() => {
    syncSubscription().catch((e) => console.warn('Could not refresh the push subscription', e))
  }, [])

  return (
    <AppLayout
      nav={[
        { to: '/', label: 'Record', icon: '🎙' },
        { to: '/inbox', label: 'Inbox', icon: '📥', count: pending?.length },
        { to: '/topics', label: 'Topics', icon: '🗂' },
        { to: '/settings', label: 'Settings', icon: '⚙️' },
      ]}
    >
      <Outlet />
    </AppLayout>
  )
}
