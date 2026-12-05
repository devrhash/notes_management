import { type ReactNode, useEffect, useRef, useState } from 'react'
import { ErrorAlert, Spinner } from '@/components/ui'
import { useLookUpWord } from '../hooks'
import { useWordPanel } from '../wordPanel'
import styles from '../Words.module.css'

const MAX_CHARS = 80
const MAX_WORDS = 8

interface Pick {
  text: string
  /** The middle of the selection, and the line below it, in window coordinates. */
  x: number
  y: number
}

/** The text selection inside the note text of this container, if it is a word or a short phrase. */
function currentPick(root: HTMLElement): Pick | null {
  const sel = window.getSelection()
  if (!sel || sel.isCollapsed || sel.rangeCount === 0) return null
  const range = sel.getRangeAt(0)
  const node = range.commonAncestorContainer
  const element = node instanceof Element ? node : node.parentElement
  const prose = element?.closest('.note-prose')
  if (!prose || !root.contains(prose)) return null
  const text = sel.toString().replace(/\s+/g, ' ').trim()
  if (!text || text.length > MAX_CHARS || text.split(' ').length > MAX_WORDS) return null
  const rect = range.getBoundingClientRect()
  return { text, x: rect.left + rect.width / 2, y: rect.bottom }
}

/**
 * Select a word in the note: a "Look up" button shows below it. The AI explains the word (general knowledge), the
 * word is kept under the topic of the note, and the side panel opens. Later the word is marked in the text.
 */
export function WordLookup({ noteId, children }: { noteId: number; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  const [pick, setPick] = useState<Pick | null>(null)
  const lookUp = useLookUpWord()
  const { showWord } = useWordPanel()

  useEffect(() => {
    let timer: number | undefined
    const check = () => setPick(ref.current ? currentPick(ref.current) : null)
    // Wait until the selection stops changing (a drag, or the handles on a phone).
    const later = () => {
      window.clearTimeout(timer)
      timer = window.setTimeout(check, 150)
    }
    document.addEventListener('selectionchange', later)
    window.addEventListener('scroll', check, true)
    window.addEventListener('resize', check)
    return () => {
      window.clearTimeout(timer)
      document.removeEventListener('selectionchange', later)
      window.removeEventListener('scroll', check, true)
      window.removeEventListener('resize', check)
    }
  }, [])

  function run() {
    if (!pick) return
    lookUp.mutate(
      { noteId, term: pick.text },
      {
        onSuccess: (word) => {
          window.getSelection()?.removeAllRanges()
          setPick(null)
          showWord(word)
        },
      },
    )
  }

  return (
    <div ref={ref} className={styles.lookup}>
      <ErrorAlert error={lookUp.error} />
      {children}
      {pick && (
        <button
          type="button"
          className={styles.lookupButton}
          style={{ left: pick.x, top: pick.y + 8 }}
          // Keep the selection: a normal mouse down on a button clears it.
          onMouseDown={(e) => e.preventDefault()}
          onClick={run}
          disabled={lookUp.isPending}
        >
          {lookUp.isPending ? <Spinner /> : '🔎'} Look up “{pick.text.length > 24 ? `${pick.text.slice(0, 24)}…` : pick.text}”
        </button>
      )}
    </div>
  )
}
