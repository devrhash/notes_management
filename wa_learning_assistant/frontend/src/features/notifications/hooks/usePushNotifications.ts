import { useCallback, useEffect, useState } from 'react'
import { pushApi } from '../api'
import { getSubscription, isIos, isPushSupported, isStandalone, subscribe, unsubscribe } from '../lib/pushManager'

export type PushState =
  | 'unsupported' // the browser has no Web Push
  | 'needs-install' // iPhone/iPad: add the app to the home screen first
  | 'denied' // the user blocked notifications
  | 'off'
  | 'on'

function initialState(): PushState {
  if (isPushSupported()) return Notification.permission === 'denied' ? 'denied' : 'off'
  return isIos() && !isStandalone() ? 'needs-install' : 'unsupported'
}

export function usePushNotifications() {
  const [state, setState] = useState<PushState>(initialState)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<unknown>(null)
  const [testResult, setTestResult] = useState<string | null>(null)

  useEffect(() => {
    if (!isPushSupported()) return
    let cancelled = false
    getSubscription().then((sub) => {
      if (!cancelled && sub && Notification.permission === 'granted') setState('on')
    })
    return () => {
      cancelled = true
    }
  }, [])

  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true)
    setError(null)
    setTestResult(null)
    try {
      await action()
    } catch (e) {
      setError(e)
      if (isPushSupported() && Notification.permission === 'denied') setState('denied')
    } finally {
      setBusy(false)
    }
  }, [])

  const enable = useCallback(
    () =>
      run(async () => {
        await subscribe()
        setState('on')
      }),
    [run],
  )

  const disable = useCallback(
    () =>
      run(async () => {
        await unsubscribe()
        setState('off')
      }),
    [run],
  )

  const sendTest = useCallback(
    () =>
      run(async () => {
        const { sent } = await pushApi.sendTest()
        setTestResult(sent === 0 ? 'No device has notifications turned on.' : `Sent to ${sent} device${sent === 1 ? '' : 's'}.`)
      }),
    [run],
  )

  return { state, busy, error, testResult, enable, disable, sendTest }
}
