import { useEffect } from 'react'
import { Outlet, useMatch } from 'react-router'
import { AppLayout } from '@/components/layout'
// Import the small files directly, not the feature index. An index also exports the large page parts
// (for example NoteCard with the Markdown renderer), and they then stay in the main bundle.
import { useNotes } from '@/features/notes/hooks'
import { syncSubscription, useServiceWorkerMessages } from '@/features/notifications'
import { reviewApi } from '@/features/review/api'
import { useReviewStats } from '@/features/review/hooks'
import { WordPanel } from '@/features/words/components/WordPanel'
import { WordPanelProvider } from '@/features/words/components/WordPanelProvider'

/** The signed-in shell: the navigation bar, the inbox count, and the link to the service worker. */
export function RootLayout() {
  useServiceWorkerMessages()
  const { data: pending } = useNotes({ pending: true, limit: 200 })
  const { data: reviews } = useReviewStats()
  const inLibrary = useMatch('/topics/*') !== null

  useEffect(() => {
    syncSubscription().catch((e) => console.warn('Could not refresh the push subscription', e))
    // The daily review reminder comes at 08:00 in this time zone.
    reviewApi.setTimezone(Intl.DateTimeFormat().resolvedOptions().timeZone).catch(() => undefined)
  }, [])

  return (
    // The word panel opens from any note (library or note page) and from the word lists of a topic.
    <WordPanelProvider>
      <AppLayout
        wide={inLibrary}
        nav={[
          { to: '/', label: 'Record', icon: '🎙' },
          { to: '/inbox', label: 'Inbox', icon: '📥', count: pending?.length },
          { to: '/review', label: 'Review', icon: '🧠', count: reviews?.due_today },
          { to: '/topics', label: 'Library', icon: '📚' },
          { to: '/shared', label: 'Shared', icon: '👥' },
          { to: '/settings', label: 'Settings', icon: '⚙️' },
        ]}
      >
        <Outlet />
      </AppLayout>
      <WordPanel />
    </WordPanelProvider>
  )
}
