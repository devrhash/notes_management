import { QueryClient } from '@tanstack/react-query'
import { ApiError } from '@/lib/http'

export const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      // Mutations and push messages already make the changed data fresh. Thus a refetch on mount, on a return
      // to the tab or on a reconnect is necessary only for data older than 5 minutes.
      staleTime: 5 * 60_000,
      refetchOnWindowFocus: true,
      // Do not retry what will fail again: wrong token, missing note, bad input.
      retry: (count, error) => !(error instanceof ApiError && error.status < 500) && count < 2,
    },
  },
})
