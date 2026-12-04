import type { Editor } from '@tiptap/core'
import { useEditorState } from '@tiptap/react'
import { toggleCase } from '../lib/toggleCase'
import styles from './Editor.module.css'

interface Tool {
  label: string
  title: string
  run: () => void
  active?: boolean
  style?: React.CSSProperties
}

/** The buttons above the text. Each shows when it is on for the text at the cursor. */
export function Toolbar({ editor }: { editor: Editor }) {
  // Read only what the buttons need, so typing does not render the whole toolbar on each key.
  const on = useEditorState({
    editor,
    selector: ({ editor: e }) => ({
      bold: e.isActive('bold'),
      italic: e.isActive('italic'),
      underline: e.isActive('underline'),
      strike: e.isActive('strike'),
      h1: e.isActive('heading', { level: 1 }),
      h2: e.isActive('heading', { level: 2 }),
      bullets: e.isActive('bulletList'),
      numbers: e.isActive('orderedList'),
      tasks: e.isActive('taskList'),
      quote: e.isActive('blockquote'),
      link: e.isActive('link'),
      canUndo: e.can().undo(),
      canRedo: e.can().redo(),
    }),
  })
  const chain = () => editor.chain().focus()

  function setLink() {
    const current = editor.getAttributes('link').href as string | undefined
    const url = window.prompt('Link address (leave empty to remove the link)', current ?? 'https://')
    if (url === null) return
    if (!url.trim()) chain().extendMarkRange('link').unsetLink().run()
    else chain().extendMarkRange('link').setLink({ href: url.trim() }).run()
  }

  const groups: Tool[][] = [
    [
      { label: 'B', title: 'Bold (Ctrl+B)', run: () => chain().toggleBold().run(), active: on.bold, style: { fontWeight: 800 } },
      { label: 'I', title: 'Italic (Ctrl+I)', run: () => chain().toggleItalic().run(), active: on.italic, style: { fontStyle: 'italic' } },
      { label: 'U', title: 'Underline (Ctrl+U)', run: () => chain().toggleUnderline().run(), active: on.underline, style: { textDecoration: 'underline' } },
      { label: 'S', title: 'Strikethrough', run: () => chain().toggleStrike().run(), active: on.strike, style: { textDecoration: 'line-through' } },
      { label: 'Aa', title: 'CAPITAL letters (select text first)', run: () => { editor.commands.focus(); toggleCase(editor) } },
    ],
    [
      { label: 'H1', title: 'Large heading', run: () => chain().toggleHeading({ level: 1 }).run(), active: on.h1 },
      { label: 'H2', title: 'Heading', run: () => chain().toggleHeading({ level: 2 }).run(), active: on.h2 },
    ],
    [
      { label: '•', title: 'Bullet list', run: () => chain().toggleBulletList().run(), active: on.bullets },
      { label: '1.', title: 'Numbered list', run: () => chain().toggleOrderedList().run(), active: on.numbers },
      { label: '☑', title: 'Checklist', run: () => chain().toggleTaskList().run(), active: on.tasks },
      { label: '❝', title: 'Quote', run: () => chain().toggleBlockquote().run(), active: on.quote },
      { label: '🔗', title: 'Link', run: setLink, active: on.link },
    ],
    [
      { label: '↶', title: 'Undo (Ctrl+Z)', run: () => chain().undo().run() },
      { label: '↷', title: 'Redo (Ctrl+Shift+Z)', run: () => chain().redo().run() },
    ],
  ]

  return (
    <div className={styles.toolbar} role="toolbar" aria-label="Text format">
      {groups.map((group, i) => (
        <div key={i} className={styles.group}>
          {group.map((tool) => (
            <button
              key={tool.title}
              type="button"
              className={[styles.tool, tool.active && styles.toolOn].filter(Boolean).join(' ')}
              title={tool.title}
              aria-label={tool.title}
              aria-pressed={tool.active ?? undefined}
              disabled={(tool.label === '↶' && !on.canUndo) || (tool.label === '↷' && !on.canRedo)}
              // Keep the text selection: a normal click would move the focus to the button first.
              onMouseDown={(e) => e.preventDefault()}
              onClick={tool.run}
              style={tool.style}
            >
              {tool.label}
            </button>
          ))}
        </div>
      ))}
    </div>
  )
}
