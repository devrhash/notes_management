import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { createMemoryRouter, RouterProvider } from 'react-router'
import { vi } from 'vitest'
import { WordPanel, WordPanelProvider } from '@/features/words'
import { LibraryNote, LibraryPage, LibraryTopic, LibraryWelcome } from '.'

const topics = [
  { id: 1, title: 'physics', path: 'physics', parent_id: null, note_count: 3, last_used_at: null },
  { id: 2, title: 'optics', path: 'physics/optics', parent_id: 1, note_count: 1, last_used_at: null },
]
const note = (id: number, topic_id: number, text: string, has_audio: boolean) => ({
  id, text, topic_id, has_audio, source: has_audio ? 'voice' : 'typed', status: 'ready',
  topic_path: topic_id === 1 ? 'physics' : 'physics/optics', audio_mime: has_audio ? 'audio/webm' : null,
  created_at: '2026-12-01T10:00:00Z', is_owner: true, owner: { id: 'u', email: 'a@b.c', name: 'Asha' },
  mind_map: { text: '', nodes: [], edges: [] },
})
const physicsNotes = [
  note(10, 1, '# Newton laws\nForce is mass times acceleration.', true),
  note(11, 2, 'Lens power is one over focal length.', true),
  note(12, 1, 'Energy is conserved.', false),
]

const word = (id: number, term: string, topic_id: number, visit_count: number) => ({
  id, term, topic_id, topic_path: topic_id === 1 ? 'physics' : 'physics/optics', visit_count,
  created_at: '2026-12-01T10:00:00Z', last_visited_at: null, summary: `${term} is a physics idea.`,
  explanation: 'More facts.', examples: ['an example'], related: ['energy'],
})
const words = [word(5, 'force', 1, 2), word(6, 'lens', 2, 0)]

vi.mock('@/lib/http', () => ({
  http: {
    get: vi.fn(async (path: string) => {
      if (path === '/topics') return topics
      if (path === '/reviews/stats') return { due_today: 2, total: 9 }
      if (path.startsWith('/notes?topic_id=2')) return physicsNotes.filter((n) => n.topic_id === 2)
      if (path.startsWith('/notes?')) return physicsNotes
      if (path === '/notes/10') return physicsNotes[0]
      if (path === '/topics/1/words?subtopics=false') return words.filter((w) => w.topic_id === 1)
      if (path === '/topics/2/words?subtopics=false') return words.filter((w) => w.topic_id === 2)
      if (path === '/topics/1/words') return words
      throw new Error(`unexpected ${path}`)
    }),
    post: vi.fn(async (path: string) => {
      const visited = /^\/words\/(\d+)\/visits$/.exec(path)
      const found = visited && words.find((w) => w.id === Number(visited[1]))
      if (found) return { ...found, visit_count: found.visit_count + 1 }
      throw new Error(`unexpected ${path}`)
    }),
  },
  apiRequest: vi.fn(),
}))
vi.mock('@/features/auth', () => ({ useAuth: () => ({ name: 'Asha Rao', email: 'a@b.c', userId: 'u' }) }))
// The full note view (mind map, comments) has its own tests; here only its place in the pane matters.
vi.mock('@/features/note-detail', () => ({
  NoteDetail: ({ noteId }: { noteId: number }) => <div>note detail {noteId}</div>,
}))

function renderAt(path: string) {
  const router = createMemoryRouter(
    [
      {
        path: '/topics',
        // As in RootLayout: the word panel is inside the router (it has a link to the topic).
        element: (
          <>
            <LibraryPage />
            <WordPanel />
          </>
        ),
        children: [
          { index: true, element: <LibraryWelcome /> },
          { path: ':topicId', element: <LibraryTopic /> },
          { path: ':topicId/notes/:noteId', element: <LibraryNote /> },
        ],
      },
    ],
    { initialEntries: [path] },
  )
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  render(
    <QueryClientProvider client={client}>
      <WordPanelProvider>
        <RouterProvider router={router} />
      </WordPanelProvider>
    </QueryClientProvider>,
  )
}

describe('Library', () => {
  it('greets the user and shows the progress on the start page', async () => {
    renderAt('/topics')
    expect(await screen.findByText(/, Asha 👋/)).toBeInTheDocument()
    expect(await screen.findByText('2 questions wait for you. A short review keeps it all fresh.')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Start today’s review/ })).toBeInTheDocument()
  })

  it('shows the topic tree on the left with the notes of the open topic', async () => {
    renderAt('/topics/1/notes/10')
    const sidebar = await screen.findByRole('navigation', { name: 'Topics and notes' })
    // The path to the open note is unfolded: physics shows its own notes; the sub-topic note stays under optics.
    expect(await within(sidebar).findByRole('link', { name: /Newton laws/ })).toHaveAttribute('aria-current', 'page')
    expect(within(sidebar).getByRole('link', { name: /Energy is conserved/ })).toBeInTheDocument()
    expect(within(sidebar).queryByRole('link', { name: /Lens power/ })).not.toBeInTheDocument()

    await userEvent.click(within(sidebar).getByRole('button', { name: 'Open optics' }))
    expect(await within(sidebar).findByRole('link', { name: /Lens power/ })).toBeInTheDocument()

    expect(screen.getByText('note detail 10')).toBeInTheDocument()
    expect(screen.getByRole('link', { name: /Older/ })).toHaveAttribute('href', '/topics/1/notes/11')
  })

  it('shows every recording of the topic from the upper toolbar', async () => {
    renderAt('/topics/1')
    const toggle = await screen.findByRole('button', { name: /Audio in this topic/ })
    await screen.findByText('3 notes · 2 recordings · about 3 min of reading')
    expect(toggle).toHaveAttribute('aria-expanded', 'false')

    await userEvent.click(toggle)
    const panel = screen.getByRole('region', { name: 'Recordings' })
    expect(within(panel).getByRole('link', { name: 'Newton laws' })).toHaveAttribute('href', '/topics/1/notes/10')
    expect(within(panel).getByRole('link', { name: /Lens power/ })).toHaveAttribute('href', '/topics/2/notes/11')
    expect(within(panel).queryByText(/Energy is conserved/)).not.toBeInTheDocument()
    expect(within(panel).getAllByRole('button', { name: /Play/ })).toHaveLength(2)
  })

  it('shows the words of a topic under a header, and opens a word in the side panel', async () => {
    renderAt('/topics/1')
    // The sidebar header has only the words of the topic itself; the topic page has the sub-topics too.
    const sidebar = await screen.findByRole('navigation', { name: 'Topics and notes' })
    const small = await within(sidebar).findByRole('button', { name: /Words/ })
    expect(small).toHaveTextContent('1')
    const header = await screen.findByRole('button', { name: /Words in this topic/ })
    await within(header).findByText('2')
    expect(screen.queryByRole('button', { name: /lens/ })).not.toBeInTheDocument()

    await userEvent.click(header)
    expect(screen.getByRole('button', { name: /lens/ })).toHaveTextContent('👁 0')
    await userEvent.click(screen.getByRole('button', { name: /force/ }))

    const panel = await screen.findByRole('complementary', { name: 'Word details' })
    expect(await within(panel).findByText('force is a physics idea.')).toBeInTheDocument()
    expect(within(panel).getByText('👁 Visited 3 times')).toBeInTheDocument()
    expect(within(panel).getByText('energy')).toBeInTheDocument()

    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('complementary', { name: 'Word details' })).not.toBeInTheDocument()
  })

  it('finds a topic by name', async () => {
    renderAt('/topics')
    await userEvent.type(await screen.findByRole('searchbox', { name: 'Find a topic' }), 'opt')
    expect(screen.getByRole('link', { name: /physics\/optics/ })).toHaveAttribute('href', '/topics/2')
  })
})
