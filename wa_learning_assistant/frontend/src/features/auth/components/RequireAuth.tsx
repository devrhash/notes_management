import type { ReactNode } from 'react'
import { Navigate, useLocation } from 'react-router'
import { Loading } from '@/components/ui'
import { useAuth } from '../hooks/useAuth'

export function RequireAuth({ children }: { children: ReactNode }) {
  const { status } = useAuth()
  const location = useLocation()
  if (status === 'loading') return <Loading />
  if (status === 'signed-out') {
    // Keep the page from the notification, so sign-in returns to it.
    return <Navigate to="/login" replace state={{ from: location.pathname + location.search }} />
  }
  return children
}
