import type { Element, ElementContent, Root, RootContent, Text } from 'hast'

/** A word to mark in the note text. A click on the mark gives back the id. */
export interface Highlight {
  id: number
  term: string
}

type Parent = Root | Element
// No marks inside links and code, and no mark inside another mark.
const SKIP = new Set(['a', 'code', 'pre', 'mark'])
// A letter, a combining mark (Devanagari vowel signs), a digit or "_" next to a match means it is part of a longer word.
const WORD_CHAR = '[\\p{L}\\p{M}\\p{N}_]'

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
const keyOf = (s: string) => s.replace(/\s+/g, ' ').trim().toLowerCase()

/**
 * Wraps each place where a highlighted word occurs in <mark data-word-id="…">. The match ignores case, and only
 * whole words match ("lens" does not match in "lenses"). Longer words win: "focal length" before "length".
 */
export function rehypeHighlight(highlights: Highlight[] = []) {
  return (tree: Root) => {
    const ids = new Map<string, number>()
    for (const h of highlights) if (keyOf(h.term)) ids.set(keyOf(h.term), h.id)
    if (ids.size === 0) return
    const terms = [...ids.keys()].sort((a, b) => b.length - a.length).map((t) => escape(t).replace(/ /g, '\\s+'))
    const pattern = new RegExp(`(?<!${WORD_CHAR})(?:${terms.join('|')})(?!${WORD_CHAR})`, 'giu')
    walk(tree, pattern, ids)
  }
}

function walk(parent: Parent, pattern: RegExp, ids: Map<string, number>): void {
  const out: (RootContent | ElementContent)[] = []
  for (const child of parent.children) {
    if (child.type === 'text') {
      out.push(...split(child, pattern, ids))
      continue
    }
    if (child.type === 'element' && !SKIP.has(child.tagName)) walk(child, pattern, ids)
    out.push(child)
  }
  parent.children = out as typeof parent.children
}

function split(text: Text, pattern: RegExp, ids: Map<string, number>): ElementContent[] {
  const out: ElementContent[] = []
  let last = 0
  for (const m of text.value.matchAll(pattern)) {
    const id = ids.get(keyOf(m[0]))
    if (id === undefined || m.index === undefined) continue
    if (m.index > last) out.push({ type: 'text', value: text.value.slice(last, m.index) })
    out.push({
      type: 'element',
      tagName: 'mark',
      properties: { dataWordId: String(id) },
      children: [{ type: 'text', value: m[0] }],
    })
    last = m.index + m[0].length
  }
  if (out.length === 0) return [text]
  if (last < text.value.length) out.push({ type: 'text', value: text.value.slice(last) })
  return out
}
