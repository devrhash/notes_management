import { useQuery } from '@tanstack/react-query'
import { topicsApi } from './api'

export const topicKeys = {
  all: ['topics'] as const,
  list: () => ['topics', 'list'] as const,
  recent: () => ['topics', 'recent'] as const,
}

export function useTopics() {
  return useQuery({ queryKey: topicKeys.list(), queryFn: topicsApi.list })
}

export function useRecentTopics() {
  return useQuery({ queryKey: topicKeys.recent(), queryFn: topicsApi.recent })
}
