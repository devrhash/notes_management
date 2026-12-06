import { http } from '@/lib/http'
import type { SearchHit } from './types'

export const searchApi = {
  notes(q: string, topicId?: number) {
    const params = new URLSearchParams({ q })
    if (topicId !== undefined) params.set('topic_id', String(topicId))
    return http.get<SearchHit[]>(`/search?${params}`)
  },
}
