import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { whatsappApi } from './api'

export const whatsappKeys = {
  all: ['whatsapp'] as const,
  status: ['whatsapp', 'status'] as const,
  subscribers: (noteId: number) => ['whatsapp', 'note', noteId] as const,
}

/** poll: ask again every few seconds, while the user sends the code from their phone. */
export function useWhatsAppStatus({ poll = false }: { poll?: boolean } = {}) {
  return useQuery({
    queryKey: whatsappKeys.status,
    queryFn: whatsappApi.status,
    refetchInterval: poll ? 4000 : false,
  })
}

export function useStartLink() {
  return useMutation({ mutationFn: whatsappApi.startLink })
}

export function useUnlink() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: whatsappApi.unlink,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: whatsappKeys.all }),
  })
}

export function useSubscribers(noteId: number) {
  return useQuery({ queryKey: whatsappKeys.subscribers(noteId), queryFn: () => whatsappApi.subscribers(noteId) })
}

function useNoteMutation<A, R>(noteId: number, fn: (arg: A) => Promise<R>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: fn,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: whatsappKeys.subscribers(noteId) }),
  })
}

export function useAddNumber(noteId: number) {
  return useNoteMutation(noteId, ({ phone, name }: { phone: string; name: string }) =>
    whatsappApi.addNumber(noteId, phone, name),
  )
}

export function useRemoveNumber(noteId: number) {
  return useNoteMutation(noteId, (contactId: number) => whatsappApi.removeNumber(noteId, contactId))
}

export function useSubscribeMe(noteId: number) {
  return useNoteMutation(noteId, () => whatsappApi.subscribeMe(noteId))
}

export function useUnsubscribeMe(noteId: number) {
  return useNoteMutation(noteId, () => whatsappApi.unsubscribeMe(noteId))
}
