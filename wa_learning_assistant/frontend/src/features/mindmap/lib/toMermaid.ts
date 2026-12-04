import type { ParsedMindMap } from './parse'

/**
 * Mermaid entity codes, so a label cannot end the quoted text or add markup.
 * "#" goes first, because the other codes start with it.
 */
export function escapeLabel(text: string): string {
  return text
    .replace(/#/g, '#35;')
    .replace(/"/g, '#quot;')
    .replace(/</g, '#lt;')
    .replace(/>/g, '#gt;')
}

/** A left-to-right Mermaid flowchart. Nodes get safe ids (n0, n1, …); the names are only labels. */
export function toMermaid(map: ParsedMindMap): string {
  const ids = new Map(map.nodes.map((name, i) => [name, `n${i}`]))
  const lines = ['flowchart LR']
  for (const [name, id] of ids) lines.push(`  ${id}["${escapeLabel(name)}"]`)
  for (const [a, b] of map.edges) {
    const from = ids.get(a)
    const to = ids.get(b)
    if (from && to) lines.push(`  ${from} --> ${to}`)
  }
  return lines.join('\n')
}
