import { ApiError, apiRequest } from './http'
import { tokenStore } from './tokenStore'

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
    tokenStore.set('secret')
  })

  afterEach(() => vi.unstubAllGlobals())

  it('sends the stored token and JSON body', async () => {
    fetchMock.mockResolvedValue(reply(200, { id: 1 }))
    await expect(apiRequest('/notes/1', { method: 'PATCH', json: { topic: 'x' } })).resolves.toEqual({ id: 1 })
    const [url, init] = fetchMock.mock.calls[0]!
    const headers = new Headers(init?.headers)
    expect(url).toBe('/api/notes/1')
    expect(headers.get('Authorization')).toBe('Bearer secret')
    expect(headers.get('Content-Type')).toBe('application/json')
    expect(init?.body).toBe('{"topic":"x"}')
  })

  it('turns a FastAPI error into an ApiError with its detail', async () => {
    fetchMock.mockResolvedValue(reply(404, { detail: 'Note not found' }))
    await expect(apiRequest('/notes/9')).rejects.toEqual(new ApiError(404, 'Note not found'))
  })

  it('signs out when the stored token is refused', async () => {
    fetchMock.mockResolvedValue(reply(401, { detail: 'Missing or wrong token' }))
    await expect(apiRequest('/notes')).rejects.toBeInstanceOf(ApiError)
    expect(tokenStore.get()).toBeNull()
  })

  it('keeps the stored token when a candidate token is refused', async () => {
    fetchMock.mockResolvedValue(reply(401, { detail: 'Missing or wrong token' }))
    await expect(apiRequest('/auth/check', { token: 'guess' })).rejects.toBeInstanceOf(ApiError)
    expect(tokenStore.get()).toBe('secret')
  })

  it('returns undefined for 204', async () => {
    fetchMock.mockResolvedValue(new Response(null, { status: 204 }))
    await expect(apiRequest('/notes/1', { method: 'DELETE' })).resolves.toBeUndefined()
  })
})
