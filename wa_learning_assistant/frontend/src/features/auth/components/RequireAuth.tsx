import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import { useAuth } from '../hooks/useAuth'

export function RequireAuth({ children }: { children: ReactNode }) {
  const { isSignedIn } = useAuth()
  const location = useLocation()
  if (!isSignedIn) {
    // Keep the page from the notification, so sign-in returns to it.
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  return children
}
