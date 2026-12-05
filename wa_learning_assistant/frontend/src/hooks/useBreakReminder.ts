import { useCallback, useEffect, useState } from 'react'

/**
 * The 20-20-20 rule for tired eyes: after every 20 minutes of screen time, look at something about 6 metres
 * (20 feet) away for 20 seconds. Only time while the page is visible counts.
 */
export function useBreakReminder(minutes = 20) {
  const [due, setDue] = useState(false)
  const [startedAt, setStartedAt] = useState(() => Date.now())

  useEffect(() => {
    if (due) return
    let visibleMs = 0
    let last = Date.now()
    const id = window.setInterval(() => {
      const now = Date.now()
      if (document.visibilityState === 'visible') visibleMs += now - last
      last = now
      if (visibleMs >= minutes * 60_000) setDue(true)
    }, 15_000)
    return () => window.clearInterval(id)
  }, [due, minutes, startedAt])

  const dismiss = useCallback(() => {
    setDue(false)
    setStartedAt(Date.now())
  }, [])

  return { due, dismiss }
}
