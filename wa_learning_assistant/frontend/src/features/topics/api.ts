import { http } from '@/lib/http'
import type { Topic } from './types'

export const topicsApi = {
  list: () => http.get<Topic[]>('/topics'),
  recent: () => http.get<Topic[]>('/topics/recent'),
  create: (path: string) => http.post<Topic>('/topics', { path }),
}
