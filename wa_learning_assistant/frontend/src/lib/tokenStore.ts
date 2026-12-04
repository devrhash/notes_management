/** Keeps the API token in localStorage and tells subscribers when it changes (for useSyncExternalStore). */
const KEY = 'learning-assistant.token'

type Listener = () => void
const listeners = new Set<Listener>()

function read(): string | null {
  try {
    return localStorage.getItem(KEY)
  } catch {
    return null
  }
}

let current = read()

function emit() {
  for (const listener of listeners) listener()
}

export const tokenStore = {
  get: (): string | null => current,
  set(token: string) {
    current = token
    localStorage.setItem(KEY, token)
    emit()
  },
  clear() {
    if (current === null) return
    current = null
    localStorage.removeItem(KEY)
    emit()
  },
  subscribe(listener: Listener): () => void {
    listeners.add(listener)
    return () => listeners.delete(listener)
  },
}
