import { http } from '@/lib/http'

export const pushApi = {
  publicKey: () => http.get<{ public_key: string }>('/push/public-key').then((r) => r.public_key),
  save: (subscription: PushSubscriptionJSON) => http.post<void>('/push/subscriptions', subscription),
  remove: (endpoint: string) => http.post<void>('/push/unsubscribe', { endpoint }),
  sendTest: () => http.post<{ sent: number }>('/push/test'),
}
