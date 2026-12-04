export interface Topic {
  id: number
  title: string
  /** Full path, for example "physics/optics". */
  path: string
  parent_id: number | null
  /** Notes in this topic and all its sub-topics. */
  note_count: number
  last_used_at: string | null
}

export interface TopicNode {
  topic: Topic
  children: TopicNode[]
}
