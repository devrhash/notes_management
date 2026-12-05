/** A word you highlighted in a note. The details come from the AI (general knowledge, not your notes). */
export interface Word {
  id: number
  term: string
  topic_id: number
  topic_path: string
  /** How many times you opened the word. */
  visit_count: number
  created_at: string
  last_visited_at: string | null
  summary: string
  explanation: string
  examples: string[]
  related: string[]
}
