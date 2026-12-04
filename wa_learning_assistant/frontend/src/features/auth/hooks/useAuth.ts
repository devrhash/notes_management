import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useSyncExternalStore } from 'react'
import { forgetDeviceOnServer } from '@/features/notifications'
import { http } from '@/lib/http'
import { clearSession, sessionStore } from '@/lib/session'
import { supabase } from '@/lib/supabase'

function client() {
  if (!supabase) throw new Error('Sign-in is not set up: VITE_SUPABASE_URL and VITE_SUPABASE_PUBLISHABLE_KEY are missing.')
  return supabase
}

/** Ask our server once after sign-in: it checks the token and makes the user's row. */
async function checkServer() {
  try {
    await http.get('/me')
  } catch (e) {
    await clearSession()
    throw e
  }
}

export function useAuth() {
  const state = useSyncExternalStore(sessionStore.subscribe, sessionStore.get)
  const queryClient = useQueryClient()
  const user = state.status === 'signed-in' ? state.session.user : null

  const signIn = useCallback(async (email: string, password: string) => {
    const { error } = await client().auth.signInWithPassword({ email: email.trim(), password })
    if (error) throw error
    await checkServer()
  }, [])

  /** Returns true when Supabase sent a confirmation email (the account works after the link is opened). */
  const signUp = useCallback(async (email: string, password: string, name: string) => {
    const { data, error } = await client().auth.signUp({
      email: email.trim(),
      password,
      options: { data: { full_name: name.trim() }, emailRedirectTo: `${window.location.origin}/login` },
    })
    if (error) throw error
    if (!data.session) return true
    await checkServer()
    return false
  }, [])

  const signOut = useCallback(async () => {
    await forgetDeviceOnServer() // needs the token, so before the session goes
    await clearSession()
    queryClient.clear()
  }, [queryClient])

  return {
    status: state.status,
    isSignedIn: state.status === 'signed-in',
    /** The Supabase user id; the server uses the same id. */
    userId: user?.id,
    email: user?.email ?? '',
    name: (user?.user_metadata?.full_name as string | undefined) ?? '',
    signIn,
    signUp,
    signOut,
  }
}
