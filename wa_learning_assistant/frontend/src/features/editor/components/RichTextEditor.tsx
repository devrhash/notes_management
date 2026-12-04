import { EditorContent, useEditor, useEditorState } from '@tiptap/react'
import { MAX_NOTE_LENGTH, noteExtensions } from '../lib/extensions'
import styles from './Editor.module.css'
import { Toolbar } from './Toolbar'

interface RichTextEditorProps {
  /** Markdown. Read only at the start; the editor keeps its own state after that. */
  initialMarkdown: string
  /** Called with Markdown after each change. */
  onChange: (markdown: string) => void
  placeholder?: string
  autoFocus?: boolean
}

export function RichTextEditor({ initialMarkdown, onChange, placeholder, autoFocus = true }: RichTextEditorProps) {
  const editor = useEditor({
    extensions: noteExtensions(placeholder),
    content: initialMarkdown,
    contentType: 'markdown',
    autofocus: autoFocus ? 'end' : false,
    immediatelyRender: true,
    editorProps: { attributes: { class: `${styles.prose} note-prose`, 'aria-label': 'Note text', 'aria-multiline': 'true', role: 'textbox' } },
    onUpdate: ({ editor: e }) => onChange(e.getMarkdown()),
  })
  const characters = useEditorState({
    editor,
    selector: ({ editor: e }) => e?.storage.characterCount.characters() ?? 0,
  })

  if (!editor) return null
  return (
    <div className={styles.editor}>
      <Toolbar editor={editor} />
      <EditorContent editor={editor} className={styles.content} />
      <div className={styles.count} aria-live="polite">
        {characters >= MAX_NOTE_LENGTH * 0.9 ? `${characters} / ${MAX_NOTE_LENGTH} characters` : ''}
      </div>
    </div>
  )
}
