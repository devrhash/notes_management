import { createBrowserRouter } from 'react-router'
import { Loading } from '@/components/ui'
import { LoginPage, RequireAuth } from '@/features/auth'
import { CapturePage } from '@/features/capture'
import { NotFoundPage } from './NotFoundPage'
import { EditNotePage, FullScreen, WritePage } from './lazyPages'
import { RootLayout } from './RootLayout'

// Each page below loads only when you open it first, so the first download stays small.
// Import the page file, not the feature index: RootLayout imports some feature indexes at start, and a lazy import
// of such an index puts the page back into the main bundle.
// The Record page (CapturePage) is the start page, so it stays in the main bundle.

export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
  // Full-screen writing: no navigation bar.
  { path: '/write', element: <FullScreen><WritePage /></FullScreen> },
  { path: '/notes/:noteId/edit', element: <FullScreen><EditNotePage /></FullScreen> },
  {
    path: '/',
    element: (
      <RequireAuth>
        <RootLayout />
      </RequireAuth>
    ),
    // Shown while the page code of the first URL loads.
    hydrateFallbackElement: <Loading />,
    children: [
      { index: true, element: <CapturePage /> },
      {
        path: 'inbox',
        lazy: () => import('@/features/inbox/pages/InboxPage').then((m) => ({ Component: m.InboxPage })),
      },
      {
        path: 'inbox/:noteId',
        lazy: () => import('@/features/inbox/pages/AnswerPage').then((m) => ({ Component: m.AnswerPage })),
      },
      {
        // The library: topics and their notes on the left, the open topic or note on the right.
        path: 'topics',
        lazy: () => import('@/features/library/pages/LibraryPage').then((m) => ({ Component: m.LibraryPage })),
        children: [
          {
            index: true,
            lazy: () => import('@/features/library/pages/LibraryWelcome').then((m) => ({ Component: m.LibraryWelcome })),
          },
          {
            path: ':topicId',
            lazy: () => import('@/features/library/pages/LibraryTopic').then((m) => ({ Component: m.LibraryTopic })),
          },
          {
            path: ':topicId/notes/:noteId',
            lazy: () => import('@/features/library/pages/LibraryNote').then((m) => ({ Component: m.LibraryNote })),
          },
        ],
      },
      {
        path: 'notes/:noteId',
        lazy: () => import('@/features/note-detail/pages/NoteDetailPage').then((m) => ({ Component: m.NoteDetailPage })),
      },
      {
        path: 'shared',
        lazy: () => import('@/features/sharing/pages/SharedPage').then((m) => ({ Component: m.SharedPage })),
      },
      {
        path: 'review',
        lazy: () => import('@/features/review/pages/ReviewPage').then((m) => ({ Component: m.ReviewPage })),
      },
      {
        path: 'settings',
        lazy: () => import('@/features/settings/pages/SettingsPage').then((m) => ({ Component: m.SettingsPage })),
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
