import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import type { ReactNode } from 'react'
import { MemoryRouter } from 'react-router'
import { beforeEach, vi } from 'vitest'
import { http } from '@/lib/http'
import { NoteWhatsAppPanel, WhatsAppSettings } from '.'

const NUMBER = '+14155238886'
let linked: { phone: string; opted_out: boolean } | null = null
let available = true
let subscribers: unknown[] = []

vi.mock('@/lib/http', () => ({
  http: {
    get: vi.fn(async (path: string) => {
      if (path === '/whatsapp') return { available, number: NUMBER, linked }
      if (path === '/notes/7/whatsapp') return subscribers
      throw new Error(`unexpected ${path}`)
    }),
    post: vi.fn(async (path: string, body?: { phone: string; name: string }) => {
      const code = { code: '123456', message: 'LINK 123456', number: NUMBER, expires_at: '2026-12-10T10:00:00Z' }
      if (path === '/whatsapp/link') return code
      if (path === '/notes/7/whatsapp') {
        const subscriber = { contact_id: 3, name: body?.name ?? '', phone: '+919800000003', confirmed: false,
          stopped: false, is_me: false, created_at: '2026-12-10T09:00:00Z' }
        subscribers = [subscriber]
        return { subscriber, code }
      }
      if (path === '/notes/7/whatsapp/me') return {}
      throw new Error(`unexpected ${path}`)
    }),
    delete: vi.fn(async () => undefined),
  },
  apiRequest: vi.fn(),
}))

function wrap(children: ReactNode) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{children}</MemoryRouter>
    </QueryClientProvider>,
  )
}

beforeEach(() => {
  linked = null
  available = true
  subscribers = []
  vi.clearAllMocks()
})

test('Settings: link a number with a code that opens WhatsApp with the message typed', async () => {
  wrap(<WhatsAppSettings />)
  await userEvent.click(await screen.findByRole('button', { name: /link my whatsapp number/i }))
  expect(await screen.findByText('LINK 123456')).toBeInTheDocument()
  expect(screen.getByRole('link', { name: /open whatsapp/i })).toHaveAttribute(
    'href', 'https://wa.me/14155238886?text=LINK%20123456',
  )
  expect(screen.getByText(/waiting for your message/i)).toBeInTheDocument()
})

test('Settings: a linked number can be unlinked', async () => {
  linked = { phone: '+919800000001', opted_out: false }
  vi.spyOn(window, 'confirm').mockReturnValue(true)
  wrap(<WhatsAppSettings />)
  expect(await screen.findByText('+919800000001')).toBeInTheDocument()
  await userEvent.click(screen.getByRole('button', { name: 'Unlink' }))
  expect(http.delete).toHaveBeenCalledWith('/whatsapp/link')
})

test('Settings: says so when the server has no WhatsApp', async () => {
  available = false
  wrap(<WhatsAppSettings />)
  expect(await screen.findByText(/not set up on this server/i)).toBeInTheDocument()
})

test('Owner: adds a number, sees the code to pass on, and the number waits for it', async () => {
  wrap(<NoteWhatsAppPanel noteId={7} isOwner />)
  await userEvent.type(await screen.findByLabelText(/whatsapp number/i), '+91 98000 00003')
  await userEvent.type(screen.getByLabelText(/name/i), 'Guest')
  await userEvent.click(screen.getByRole('button', { name: 'Add' }))
  expect(http.post).toHaveBeenCalledWith('/notes/7/whatsapp', { phone: '+91 98000 00003', name: 'Guest' })
  expect(await screen.findByText(/ask guest to send/i)).toBeInTheDocument()
  expect(await screen.findByText(/waiting for the code/i)).toBeInTheDocument()
})

test('Recipient: must link a number first, then can get the questions', async () => {
  const { unmount } = wrap(<NoteWhatsAppPanel noteId={7} isOwner={false} />)
  expect(await screen.findByText(/link your whatsapp number in/i)).toBeInTheDocument()
  unmount()

  linked = { phone: '+919800000002', opted_out: false }
  wrap(<NoteWhatsAppPanel noteId={7} isOwner={false} />)
  await userEvent.click(await screen.findByRole('button', { name: /get questions on whatsapp/i }))
  expect(http.post).toHaveBeenCalledWith('/notes/7/whatsapp/me')
})
