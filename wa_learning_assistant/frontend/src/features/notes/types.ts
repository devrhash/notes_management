export type NoteStatus = 'processing' | 'ready' | 'failed'
export type NoteSource = 'typed' | 'voice'

export interface UserRef {
  id: string
  email: string
  name: string
}

export interface MindMap {
  /** Arrow lines: "A -> B", "C -> A, D". */
  text: string
  nodes: string[]
  edges: [string, string][]
}

export interface Note {
  id: number
  text: string
  source: NoteSource
  status: NoteStatus
  /** Your topic. Null on a note that someone shared with you. */
  topic_id: number | null
  topic_path: string | null
  has_audio: boolean
  audio_mime: string | null
  created_at: string
  is_owner: boolean
  owner: UserRef
  mind_map: MindMap
  /** Only in the Shared folder list. */
  shared_at?: string | null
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
  mind_map?: string
}
