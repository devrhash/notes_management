/**
 * Reads mind map arrow lines, the same format as app/mindmap.py on the server:
 *   A -> B
 *   C -> A, D      (a comma gives more than one target)
 *   E -> F -> G    (a chain)
 *   H              (a node with no links)
 * "→" works as well as "->". Cycles are allowed.
 */
export interface ParsedMindMap {
  nodes: string[]
  edges: [string, string][]
}

export type ParseResult = { ok: true; map: ParsedMindMap } | { ok: false; error: string }

const ARROW = /\s*(?:->|→)\s*/
const MAX_LABEL = 80

const label = (raw: string) => raw.replace(/\s+/g, ' ').trim().slice(0, MAX_LABEL)

export function parseMindMap(text: string): ParseResult {
  const nodes: string[] = []
  const edges: [string, string][] = []
  const seenNodes = new Set<string>()
  const seenEdges = new Set<string>()
  const lines = text.split(/\r?\n/)

  for (const [index, raw] of lines.entries()) {
    if (!raw.trim()) continue
    const groups = raw
      .trim()
      .split(ARROW)
      .map((part) => part.split(',').map(label).filter(Boolean))
    if (groups.some((g) => g.length === 0)) {
      return { ok: false, error: `Line ${index + 1}: a name is missing before or after an arrow` }
    }
    for (const name of groups.flat()) {
      if (!seenNodes.has(name)) {
        seenNodes.add(name)
        nodes.push(name)
      }
    }
    for (let i = 0; i + 1 < groups.length; i++) {
      for (const a of groups[i]!) {
        for (const b of groups[i + 1]!) {
          const key = JSON.stringify([a, b])
          if (!seenEdges.has(key)) {
            seenEdges.add(key)
            edges.push([a, b])
          }
        }
      }
    }
  }
  return { ok: true, map: { nodes, edges } }
}
