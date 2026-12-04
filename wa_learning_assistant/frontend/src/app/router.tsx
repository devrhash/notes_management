import { createBrowserRouter } from 'react-router'
import { LoginPage, RequireAuth } from '@/features/auth'
import { CapturePage } from '@/features/capture'
import { AnswerPage, InboxPage } from '@/features/inbox'
import { NoteDetailPage } from '@/features/note-detail'
import { ReviewPage } from '@/features/review'
import { SettingsPage } from '@/features/settings'
import { SharedPage } from '@/features/sharing'
import { TopicNotesPage, TopicsPage } from '@/features/topics'
import { NotFoundPage } from './NotFoundPage'
import { EditNotePage, FullScreen, WritePage } from './lazyPages'
import { RootLayout } from './RootLayout'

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
    children: [
      { index: true, element: <CapturePage /> },
      { path: 'inbox', element: <InboxPage /> },
      { path: 'inbox/:noteId', element: <AnswerPage /> },
      { path: 'topics', element: <TopicsPage /> },
      { path: 'topics/:topicId', element: <TopicNotesPage /> },
      { path: 'notes/:noteId', element: <NoteDetailPage /> },
      { path: 'shared', element: <SharedPage /> },
      { path: 'review', element: <ReviewPage /> },
      { path: 'settings', element: <SettingsPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
