import type { Editor } from '@tiptap/core'
import { TextSelection } from '@tiptap/pm/state'

/** UPPERCASE unless the text is already all capitals; then lowercase. */
export function nextCase(text: string): string {
  return text === text.toUpperCase() ? text.toLowerCase() : text.toUpperCase()
}

/**
 * The "Aa" button: change the selected text to capitals (or back to small letters).
 * Bold, italic and other marks stay on the text. Returns false when nothing is selected.
 */
export function toggleCase(editor: Editor): boolean {
  const { state, view } = editor
  const { from, to, empty } = state.selection
  if (empty) return false

  let selected = ''
  state.doc.nodesBetween(from, to, (node, pos) => {
    if (node.isText) selected += node.text!.slice(Math.max(from, pos) - pos, Math.min(to, pos + node.nodeSize) - pos)
  })
  const upper = nextCase(selected) === selected.toUpperCase()

  const tr = state.tr
  state.doc.nodesBetween(from, to, (node, pos) => {
    if (!node.isText) return
    const start = Math.max(from, pos)
    const end = Math.min(to, pos + node.nodeSize)
    const part = node.text!.slice(start - pos, end - pos)
    const changed = upper ? part.toUpperCase() : part.toLowerCase()
    if (changed !== part) {
      tr.replaceWith(tr.mapping.map(start), tr.mapping.map(end), state.schema.text(changed, node.marks))
    }
  })
  if (!tr.docChanged) return true
  // Keep the same text selected, so a second tap changes it back.
  tr.setSelection(TextSelection.create(tr.doc, from, tr.mapping.map(to)))
  view.dispatch(tr)
  return true
}
