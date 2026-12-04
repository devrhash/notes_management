import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { rehypeUnderline } from '../lib/rehypeUnderline'

/**
 * Notes are Markdown. A note can come from another user (a shared note), so no raw HTML is shown except <u>
 * (see rehypeUnderline). react-markdown also removes unsafe link targets such as javascript:.
 */
const components: Components = {
  a: ({ href, children }) => (
    <a href={href} target="_blank" rel="noopener noreferrer">
      {children}
    </a>
  ),
}

export function NoteText({ markdown, className }: { markdown: string; className?: string }) {
  return (
    <div className={['note-prose', className].filter(Boolean).join(' ')}>
      <Markdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeUnderline]} components={components}>
        {markdown}
      </Markdown>
    </div>
  )
}
