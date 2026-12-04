import { TaskItem, TaskList } from '@tiptap/extension-list'
import { CharacterCount, Placeholder } from '@tiptap/extensions'
import { Markdown } from '@tiptap/markdown'
import StarterKit from '@tiptap/starter-kit'

/** The server accepts at most this many characters of note text. */
export const MAX_NOTE_LENGTH = 20_000

/**
 * The editor's features. Notes are stored as Markdown, so every feature here must have a Markdown form.
 * (Underline has none; Tiptap writes it as <u>…</u>, and NoteText shows it safely.)
 */
export function noteExtensions(placeholder = 'Write your note…') {
  return [
    StarterKit.configure({
      heading: { levels: [1, 2, 3] },
      codeBlock: false, // not needed for study notes, and it makes the toolbar long
      link: { openOnClick: false, autolink: true, defaultProtocol: 'https' },
    }),
    TaskList,
    TaskItem.configure({ nested: true }),
    Placeholder.configure({ placeholder }),
    CharacterCount.configure({ limit: MAX_NOTE_LENGTH }),
    Markdown,
  ]
}
