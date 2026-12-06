/** One note that matches a search. */
export interface SearchHit {
  note_id: number
  title: string
  /** Plain text around the first match. */
  snippet: string
  /** [start, end] of each match in the snippet. */
  highlights: [number, number][]
  matches: number
  topic_id: number | null
  topic_path: string | null
  has_audio: boolean
  created_at: string
}
