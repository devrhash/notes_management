import { lazy, type ReactNode, Suspense } from 'react'
import { Loading } from '@/components/ui'
import { RequireAuth } from '@/features/auth'

// The editor (Tiptap) is large, so it loads only when you open a writing page.
export const WritePage = lazy(() => import('@/features/editor').then((m) => ({ default: m.WritePage })))
export const EditNotePage = lazy(() => import('@/features/editor').then((m) => ({ default: m.EditNotePage })))

/** A signed-in page without the navigation bar. */
export function FullScreen({ children }: { children: ReactNode }) {
  return (
    <RequireAuth>
      <Suspense fallback={<Loading />}>{children}</Suspense>
    </RequireAuth>
  )
}
