import { API_BASE_URL } from '@/config/env'
import { tokenStore } from '@/lib/tokenStore'

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'DELETE'
  /** Sent as a JSON body. */
  json?: unknown
  /** Sent as is, for example FormData. */
  body?: BodyInit
  /** Use this token instead of the stored one (the sign-in screen tests a token before it keeps it). */
  token?: string
  /** Read the reply as a Blob (audio). */
  blob?: boolean
  signal?: AbortSignal
}

async function errorMessage(res: Response): Promise<string> {
  try {
    const body = (await res.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') return body.detail
    if (Array.isArray(body.detail)) {
      return body.detail.map((d: { msg?: string }) => d.msg ?? '').filter(Boolean).join('; ')
    }
  } catch {
    // The body is not JSON.
  }
  return `Request failed (${res.status})`
}

export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' })
  const token = options.token ?? tokenStore.get()
  if (token) headers.set('Authorization', `Bearer ${token}`)

  let body = options.body
  if (options.json !== undefined) {
    headers.set('Content-Type', 'application/json')
    body = JSON.stringify(options.json)
  }

  const res = await fetch(`${API_BASE_URL}/api${path}`, {
    method: options.method ?? (body === undefined ? 'GET' : 'POST'),
    headers,
    body,
    signal: options.signal,
  })

  if (res.status === 401 && options.token === undefined) tokenStore.clear() // the stored token is wrong: sign out
  if (!res.ok) throw new ApiError(res.status, await errorMessage(res))
  if (res.status === 204) return undefined as T
  return (options.blob ? res.blob() : res.json()) as Promise<T>
}

export const http = {
  get: <T>(path: string, options?: Omit<RequestOptions, 'method'>) => apiRequest<T>(path, { ...options, method: 'GET' }),
  post: <T>(path: string, json?: unknown, options?: Omit<RequestOptions, 'method' | 'json'>) =>
    apiRequest<T>(path, { ...options, method: 'POST', json }),
  patch: <T>(path: string, json: unknown) => apiRequest<T>(path, { method: 'PATCH', json }),
  delete: (path: string) => apiRequest<void>(path, { method: 'DELETE' }),
}
