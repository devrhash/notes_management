import { useCallback, useEffect, useRef } from 'react'
import { useBlocker } from 'react-router'

/**
 * While `dirty` is true, ask before the user leaves the page (Back, a link, closing the tab), so a long note
 * is not lost. Call allowNextNavigation() just before you navigate away after a save.
 */
export function useUnsavedChangesGuard(dirty: boolean) {
  const allowed = useRef(false)
  const blocker = useBlocker(
    ({ currentLocation, nextLocation }) =>
      dirty && !allowed.current && currentLocation.pathname !== nextLocation.pathname,
  )

  useEffect(() => {
    if (blocker.state !== 'blocked') return
    if (window.confirm('Leave without saving? Your text will be lost.')) blocker.proceed()
    else blocker.reset()
  }, [blocker])

  useEffect(() => {
    if (!dirty) return
    const onBeforeUnload = (event: BeforeUnloadEvent) => event.preventDefault()
    window.addEventListener('beforeunload', onBeforeUnload)
    return () => window.removeEventListener('beforeunload', onBeforeUnload)
  }, [dirty])

  const allowNextNavigation = useCallback(() => {
    allowed.current = true
  }, [])

  return { allowNextNavigation }
}
