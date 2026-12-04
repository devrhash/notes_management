import { createBrowserRouter } from 'react-router'
import { LoginPage, RequireAuth } from '@/features/auth'
import { CapturePage } from '@/features/capture'
import { AnswerPage, InboxPage } from '@/features/inbox'
import { SettingsPage } from '@/features/settings'
import { TopicNotesPage, TopicsPage } from '@/features/topics'
import { NotFoundPage } from './NotFoundPage'
import { RootLayout } from './RootLayout'

export const router = createBrowserRouter([
  { path: '/login', element: <LoginPage /> },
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
      { path: 'settings', element: <SettingsPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])
