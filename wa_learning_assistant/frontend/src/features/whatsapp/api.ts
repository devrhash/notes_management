import { http } from '@/lib/http'

export interface WhatsAppStatus {
  /** False: the server has no Twilio settings, so WhatsApp is off. */
  available: boolean
  /** The app's WhatsApp number. People send "LINK <code>" to it. */
  number: string
  linked: { phone: string; opted_out: boolean } | null
}

export interface WhatsAppCode {
  code: string
  /** What to send, for example "LINK 123456". */
  message: string
  number: string
  expires_at: string
}

export interface WhatsAppSubscriber {
  contact_id: number
  name: string
  phone: string
  /** The person sent the code from the number. Nothing is sent before that. */
  confirmed: boolean
  /** The person sent STOP. */
  stopped: boolean
  /** The signed-in user's own linked number. */
  is_me: boolean
  created_at: string
}

export interface WhatsAppAdded {
  subscriber: WhatsAppSubscriber
  /** Null when the number is already confirmed. */
  code: WhatsAppCode | null
}

export const whatsappApi = {
  status: () => http.get<WhatsAppStatus>('/whatsapp'),
  startLink: () => http.post<WhatsAppCode>('/whatsapp/link'),
  unlink: () => http.delete('/whatsapp/link'),
  subscribers: (noteId: number) => http.get<WhatsAppSubscriber[]>(`/notes/${noteId}/whatsapp`),
  addNumber: (noteId: number, phone: string, name: string) =>
    http.post<WhatsAppAdded>(`/notes/${noteId}/whatsapp`, { phone, name }),
  removeNumber: (noteId: number, contactId: number) => http.delete(`/notes/${noteId}/whatsapp/${contactId}`),
  subscribeMe: (noteId: number) => http.post<WhatsAppSubscriber>(`/notes/${noteId}/whatsapp/me`),
  unsubscribeMe: (noteId: number) => http.delete(`/notes/${noteId}/whatsapp/me`),
}

/** A wa.me link that opens WhatsApp with the message already typed. */
export function waLink(number: string, message: string): string {
  return `https://wa.me/${number.replace(/\D/g, '')}?text=${encodeURIComponent(message)}`
}
