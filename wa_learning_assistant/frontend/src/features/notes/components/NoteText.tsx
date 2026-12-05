import { useMemo } from 'react'
import Markdown, { type Components, type Options } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { type Highlight, rehypeHighlight } from '../lib/rehypeHighlight'
import { rehypeUnderline } from '../lib/rehypeUnderline'

/**
 * Notes are Markdown. A note can come from another user (a shared note), so no raw HTML is shown except <u>
 * (see rehypeUnderline). react-markdown also removes unsafe link targets such as javascript:.
 */
const link: Components['a'] = ({ href, children }) => (
  <a href={href} target="_blank" rel="noopener noreferrer">
    {children}
  </a>
)

interface NoteTextProps {
  markdown: string
  className?: string
  /** Words to mark in the text (the words you highlighted in this topic). */
  highlights?: Highlight[]
  /** A click (or Enter) on a marked word. */
  onHighlightClick?: (id: number) => void
}

export function NoteText({ markdown, className, highlights, onHighlightClick }: NoteTextProps) {
  const rehypePlugins = useMemo<Options['rehypePlugins']>(
    () => (highlights?.length ? [rehypeUnderline, [rehypeHighlight, highlights]] : [rehypeUnderline]),
    [highlights],
  )
  const components = useMemo<Components>(
    () => ({
      a: link,
      mark: ({ node, children }) => {
        const id = Number(node?.properties?.dataWordId)
        // A <mark> from a highlighted word has an id. Other marks stay plain.
        if (!Number.isFinite(id) || !onHighlightClick) return <mark>{children}</mark>
        const open = () => {
          // The end of a text selection also fires a click. Do not open the word then.
          if (window.getSelection()?.isCollapsed === false) return
          onHighlightClick(id)
        }
        return (
          <mark
            className="word-mark"
            role="button"
            tabIndex={0}
            title="Show the details of this word"
            onClick={open}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault()
                onHighlightClick(id)
              }
            }}
          >
            {children}
          </mark>
        )
      },
    }),
    [onHighlightClick],
  )

  return (
    <div className={['note-prose', className].filter(Boolean).join(' ')}>
      <Markdown remarkPlugins={[remarkGfm]} rehypePlugins={rehypePlugins} components={components}>
        {markdown}
      </Markdown>
    </div>
  )
}
