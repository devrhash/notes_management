/**
 * The Supabase session as an external store (for useSyncExternalStore), and the access token for API calls.
 * Supabase keeps the session in localStorage and renews the token itself.
 */
import type { Session } from '@supabase/supabase-js'
import { supabase } from './supabase'

export type AuthState =
  | { status: 'loading' } // reading the stored session at start
  | { status: 'signed-out' }
  | { status: 'signed-in'; session: Session }

type Listener = () => void
const listeners = new Set<Listener>()
let state: AuthState = supabase ? { status: 'loading' } : { status: 'signed-out' }

function set(session: Session | null) {
  state = session ? { status: 'signed-in', session } : { status: 'signed-out' }
  for (const listener of listeners) listener()
}

if (supabase) {
  supabase.auth.getSession().then(({ data }) => set(data.session))
  supabase.auth.onAuthStateChange((_event, session) => set(session))
}

export const sessionStore = {
  get: (): AuthState => state,
  subscribe(listener: Listener): () => void {
    listeners.add(listener)
    return () => listeners.delete(listener)
  },
}

/** The current access token; Supabase renews it first when it is about to expire. */
export async function getAccessToken(): Promise<string | null> {
  if (!supabase) return null
  const { data } = await supabase.auth.getSession()
  return data.session?.access_token ?? null
}

/** Remove the session from this device only (other devices stay signed in). */
export async function clearSession(): Promise<void> {
  await supabase?.auth.signOut({ scope: 'local' })
}
