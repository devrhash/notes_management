import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { useNavigate } from 'react-router'
import { noteKeys } from '@/features/notes'
import { topicKeys } from '@/features/topics'

type WorkerMessage = { type: 'navigate'; url: string } | { type: 'push-received'; payload: unknown }

/** Messages from sw.js: open the page of a tapped notification; refresh lists when a push arrives. */
export function useServiceWorkerMessages() {
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  useEffect(() => {
    if (!('serviceWorker' in navigator)) return
    const onMessage = (event: MessageEvent<WorkerMessage>) => {
      const message = event.data
      if (message?.type === 'navigate' && message.url.startsWith('/')) {
        navigate(message.url)
      } else if (message?.type === 'push-received') {
        void queryClient.invalidateQueries({ queryKey: noteKeys.all })
        void queryClient.invalidateQueries({ queryKey: topicKeys.all })
      }
    }
    navigator.serviceWorker.addEventListener('message', onMessage)
    return () => navigator.serviceWorker.removeEventListener('message', onMessage)
  }, [navigate, queryClient])
}
