import { useEffect, useMemo, useRef, useState } from 'react'
import { NavLink } from 'react-router'
import { Spinner } from '@/components/ui'
import { useNotes } from '@/features/notes'
import { SearchResults } from '@/features/search'
import { buildTree, type Topic, type TopicNode } from '@/features/topics'
import { TopicWords } from '@/features/words'
import { useDebouncedValue } from '@/hooks/useDebouncedValue'
import { noteTitle } from '@/lib/noteText'
import styles from './TopicSidebar.module.css'

interface Props {
  topics: Topic[]
  activeTopicId?: number
  activeNoteId?: number
}

/** The ids of the topic and of every topic above it, so the path to the open note is unfolded. */
function pathIds(topics: Topic[], id: number | undefined): Set<number> {
  const byId = new Map(topics.map((t) => [t.id, t]))
  const ids = new Set<number>()
  for (let t = id === undefined ? undefined : byId.get(id); t; t = t.parent_id === null ? undefined : byId.get(t.parent_id)) {
    ids.add(t.id)
  }
  return ids
}

/** True when the user types in a field, so a one-key shortcut must not act. */
function typingIn(target: EventTarget | null): boolean {
  return target instanceof HTMLElement && (target.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(target.tagName))
}

/**
 * All topics as a tree. Unfold a topic to see its own notes; sub-topics hold theirs.
 * The search box finds topics by name and notes by the words in their text. Press "/" to go to it.
 */
export function TopicSidebar({ topics, activeTopicId, activeNoteId }: Props) {
  const [query, setQuery] = useState('')
  const searchRef = useRef<HTMLInputElement>(null)
  // Topics are in memory, so they filter at once. Notes come from the server, after a short pause in the typing.
  const noteQuery = useDebouncedValue(query, 250)

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key !== '/' || e.metaKey || e.ctrlKey || e.altKey || typingIn(e.target)) return
      e.preventDefault()
      searchRef.current?.focus()
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [])
  // A topic is open when the user opened it, or when it is on the path to the open topic (until the user closes it).
  const [toggled, setToggled] = useState<Map<number, boolean>>(new Map())
  const onPath = useMemo(() => pathIds(topics, activeTopicId), [topics, activeTopicId])
  const tree = useMemo(() => buildTree(topics), [topics])
  const isOpen = (id: number) => toggled.get(id) ?? onPath.has(id)
  const toggle = (id: number) => setToggled((m) => new Map(m).set(id, !isOpen(id)))

  const q = query.trim().toLowerCase()
  const matches = q ? topics.filter((t) => t.path.includes(q)).sort((a, b) => a.path.localeCompare(b.path)) : []

  return (
    <nav className={styles.sidebar} aria-label="Topics and notes">
      <div className={styles.head}>
        <h2 className={styles.heading}>📚 Your library</h2>
        <input
          ref={searchRef}
          type="search"
          className={styles.search}
          placeholder="Search topics and notes…  ( / )"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          onKeyDown={(e) => e.key === 'Escape' && setQuery('')}
          aria-label="Search topics and notes"
        />
      </div>
      {q ? (
        <>
          {matches.length > 0 && (
            <section aria-label="Topics found">
              <h3 className={styles.sectionHeading}>Topics</h3>
              <ul className={styles.list}>
                {matches.map((t) => (
                  <li key={t.id}>
                    <TopicLink topic={t} label={t.path} />
                  </li>
                ))}
              </ul>
            </section>
          )}
          <SearchResults query={noteQuery} activeNoteId={activeNoteId} />
        </>
      ) : (
        <Branch nodes={tree} isOpen={isOpen} toggle={toggle} activeNoteId={activeNoteId} />
      )}
    </nav>
  )
}

function TopicLink({ topic, label }: { topic: Topic; label: string }) {
  return (
    <NavLink
      to={`/topics/${topic.id}`}
      end
      className={({ isActive }) => [styles.topic, isActive && styles.active].filter(Boolean).join(' ')}
    >
      <span className={styles.topicTitle}>{label}</span>
      <span className={styles.count} aria-label={`${topic.note_count} notes`}>
        {topic.note_count}
      </span>
    </NavLink>
  )
}

interface BranchProps {
  nodes: TopicNode[]
  isOpen: (id: number) => boolean
  toggle: (id: number) => void
  activeNoteId?: number
}

function Branch({ nodes, isOpen, toggle, activeNoteId }: BranchProps) {
  return (
    <ul className={styles.list}>
      {nodes.map(({ topic, children }) => {
        const open = isOpen(topic.id)
        return (
          <li key={topic.id}>
            <div className={styles.row}>
              <button
                type="button"
                className={styles.chevron}
                aria-expanded={open}
                aria-label={`${open ? 'Close' : 'Open'} ${topic.title}`}
                onClick={() => toggle(topic.id)}
              >
                <span className={open ? styles.chevronOpen : undefined} aria-hidden="true">
                  ▸
                </span>
              </button>
              <TopicLink topic={topic} label={topic.title} />
            </div>
            {open && (
              <div className={styles.children}>
                {children.length > 0 && (
                  <Branch nodes={children} isOpen={isOpen} toggle={toggle} activeNoteId={activeNoteId} />
                )}
                <TopicWords topicId={topic.id} subtopics={false} variant="sidebar" />
                <TopicNotes topicId={topic.id} activeNoteId={activeNoteId} />
              </div>
            )}
          </li>
        )
      })}
    </ul>
  )
}

/** The notes filed directly in this topic. The query is the same as the one of the topic page, so it is shared. */
function TopicNotes({ topicId, activeNoteId }: { topicId: number; activeNoteId?: number }) {
  const { data, isLoading } = useNotes({ topicId, limit: 200 })
  if (isLoading) return <Spinner />
  const own = data?.filter((n) => n.topic_id === topicId) ?? []
  if (own.length === 0) return null
  return (
    <ul className={styles.notes}>
      {own.map((note) => (
        <li key={note.id}>
          <NavLink
            to={`/topics/${topicId}/notes/${note.id}`}
            className={[styles.note, note.id === activeNoteId && styles.active].filter(Boolean).join(' ')}
            aria-current={note.id === activeNoteId ? 'page' : undefined}
          >
            <span aria-hidden="true">{note.has_audio ? '🎙' : '📝'}</span>
            <span className={styles.noteTitle}>
              {noteTitle(note.text, 48) || (note.status === 'processing' ? 'Transcribing…' : 'Untitled note')}
            </span>
          </NavLink>
        </li>
      ))}
    </ul>
  )
}
