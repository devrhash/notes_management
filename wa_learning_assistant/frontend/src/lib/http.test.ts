import { ApiError, apiRequest } from './http'

const session = vi.hoisted(() => ({ token: 'secret' as string | null, cleared: 0 }))

vi.mock('@/lib/session', () => ({
  getAccessToken: async () => session.token,
  clearSession: async () => {
    session.cleared += 1
  },
}))

function reply(status: number, body?: unknown) {
  return new Response(body === undefined ? null : JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  })
}

describe('apiRequest', () => {
  const fetchMock = vi.fn<typeof fetch>()

  beforeEach(() => {
    vi.stubGlobal('fetch', fetchMock)
    fetchMock.mockReset()
    session.token = 'secret'
    session.cleared = 0
  })

  afterEach(() => vi.unstubAllGlobals())

  it('sends the access token and JSON body', async () => {
    fetchMock.mockResolvedValue(reply(200, { id: 1 }))
    await expect(apiRequest('/notes/1', { method: 'PATCH', json: { topic: 'x' } })).resolves.toEqual({ id: 1 })
    const [url, init] = fetchMock.mock.calls[0]!
    const headers = new Headers(init?.headers)
    expect(url).toBe('/api/notes/1')
    expect(headers.get('Authorization')).toBe('Bearer secret')
    expect(headers.get('Content-Type')).toBe('application/json')
    expect(init?.body).toBe('{"topic":"x"}')
  })

  it('sends no Authorization header when signed out', async () => {
    session.token = null
    fetchMock.mockResolvedValue(reply(200, { ok: true }))
    await apiRequest('/health')
    expect(new Headers(fetchMock.mock.calls[0]![1]?.headers).has('Authorization')).toBe(false)
  })

  it('turns a FastAPI error into an ApiError with its detail', async () => {
    fetchMock.mockResolvedValue(reply(404, { detail: 'Note not found' }))
    await expect(apiRequest('/notes/9')).rejects.toEqual(new ApiError(404, 'Note not found'))
  })

  it('signs out when the server refuses the sign-in', async () => {
    fetchMock.mockResolvedValue(reply(401, { detail: 'Missing or expired sign-in' }))
    await expect(apiRequest('/notes')).rejects.toBeInstanceOf(ApiError)
    expect(session.cleared).toBe(1)
  })

  it('does not sign out for other errors', async () => {
    fetchMock.mockResolvedValue(reply(403, { detail: 'Only the owner can do this' }))
    await expect(apiRequest('/notes/1', { method: 'DELETE' })).rejects.toEqual(new ApiError(403, 'Only the owner can do this'))
    expect(session.cleared).toBe(0)
  })

  it('returns undefined for 204', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))
    await expect(apiRequest('/notes/1', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})
