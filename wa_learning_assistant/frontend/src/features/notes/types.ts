export type NoteStatus = 'processing' | 'ready' | 'failed'
export type NoteSource = 'typed' | 'voice'

export interface Note {
  id: number
  text: string
  source: NoteSource
  status: NoteStatus
  topic_id: number | null
  topic_path: string | null
  has_audio: boolean
  audio_mime: string | null
  created_at: string
}

export interface NoteFilter {
  /** Only notes that wait for a topic (the inbox). */
  pending?: boolean
  /** Notes in this topic and its sub-topics. */
  topicId?: number
  limit?: number
}

export interface NewNote {
  audio?: Blob
  filename?: string
  text?: string
  topic?: string
}

export interface NoteUpdate {
  text?: string
  topic?: string
}
