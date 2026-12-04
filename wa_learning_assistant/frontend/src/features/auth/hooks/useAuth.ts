import { useQueryClient } from '@tanstack/react-query'
import { useCallback, useSyncExternalStore } from 'react'
import { http } from '@/lib/http'
import { tokenStore } from '@/lib/tokenStore'

export function useAuth() {
  const token = useSyncExternalStore(tokenStore.subscribe, tokenStore.get)
  const queryClient = useQueryClient()

  /** Test the token against the server; keep it only when the server accepts it. */
  const signIn = useCallback(async (candidate: string) => {
    const value = candidate.trim()
    await http.get('/auth/check', { token: value })
    tokenStore.set(value)
  }, [])

  const signOut = useCallback(() => {
    tokenStore.clear()
    queryClient.clear()
  }, [queryClient])

  return { token, isSignedIn: token !== null, signIn, signOut }
}
