import { Editor } from '@tiptap/core'
import { noteExtensions } from './extensions'
import { isEmptyMarkdown } from './isEmpty'
import { nextCase, toggleCase } from './toggleCase'

function makeEditor(markdown: string) {
  return new Editor({ extensions: noteExtensions(), content: markdown, contentType: 'markdown' })
}

/** Select the first `length` characters of the first paragraph (it starts at position 1). */
function selectStart(editor: Editor, length: number) {
  editor.commands.setTextSelection({ from: 1, to: 1 + length })
}

describe('nextCase', () => {
  it('goes to capitals, and back to small letters when all are capitals', () => {
    expect(nextCase('Lens')).toBe('LENS')
    expect(nextCase('LENS')).toBe('lens')
  })
})

describe('editor', () => {
  it('keeps the formats when it saves and opens Markdown', () => {
    const markdown = '# Optics\n\n**Lens** power is *one* over <u>focal</u> length\n\n- one\n- two\n\n- [ ] read\n- [x] write'
    const editor = makeEditor(markdown)
    const again = makeEditor(editor.getMarkdown())
    expect(again.getHTML()).toBe(editor.getHTML())
    expect(editor.getHTML()).toContain('<strong>Lens</strong>')
    expect(editor.getHTML()).toContain('<u>focal</u>')
    expect(editor.getHTML()).toContain('data-type="taskList"')
    editor.destroy()
    again.destroy()
  })

  it('Aa changes the selected text to capitals and keeps bold', () => {
    const editor = makeEditor('**lens power** is one over f')
    selectStart(editor, 'lens power is'.length) // across the bold text and the normal text
    expect(toggleCase(editor)).toBe(true)
    expect(editor.getMarkdown()).toBe('**LENS POWER** IS one over f')
    toggleCase(editor) // the same text is still selected: back to small letters
    expect(editor.getMarkdown()).toBe('**lens power** is one over f')
    editor.destroy()
  })

  it('Aa does nothing without a selection', () => {
    const editor = makeEditor('lens')
    editor.commands.setTextSelection(2)
    expect(toggleCase(editor)).toBe(false)
    expect(editor.getMarkdown()).toBe('lens')
    editor.destroy()
  })
})

describe('isEmptyMarkdown', () => {
  it.each(['', '  \n', '**  **', '- [ ] ', '# ', '1. '])('%j is empty', (md) => expect(isEmptyMarkdown(md)).toBe(true))
  it.each(['a', '**b**', '- [ ] buy milk', '42'])('%j has text', (md) => expect(isEmptyMarkdown(md)).toBe(false))
})
