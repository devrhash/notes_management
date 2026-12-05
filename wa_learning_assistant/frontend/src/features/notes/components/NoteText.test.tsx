import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { vi } from 'vitest'
import { NoteText } from './NoteText'

function html(markdown: string) {
  return render(<NoteText markdown={markdown} />).container.innerHTML
}

describe('NoteText', () => {
  it('shows bold, italic, underline, headings, lists and checklists', () => {
    const out = html('# Title\n\n**bold** *italic* <u>under</u>\n\n- one\n- [x] done')
    expect(out).toContain('<h1>Title</h1>')
    expect(out).toContain('<strong>bold</strong>')
    expect(out).toContain('<em>italic</em>')
    expect(out).toContain('<u>under</u>')
    expect(out).toContain('type="checkbox"')
  })

  it('removes dangerous HTML from a shared note', () => {
    const out = html('<img src=x onerror="alert(1)"> <script>alert(2)</script> [x](javascript:alert(3))')
    expect(out).not.toContain('onerror')
    expect(out).not.toContain('<script')
    expect(out).not.toContain('javascript:')
  })

  it('keeps underline that spans bold text, and drops other raw HTML around it', () => {
    const out = html('a <u>**b** c</u> <b>x</b> <div>y</div>')
    expect(out).toContain('<u><strong>b</strong> c</u>')
    expect(out).not.toContain('<b>')
    expect(out).not.toContain('<div>y')
  })

  it('opens links in a new tab', () => {
    expect(html('[site](https://example.com)')).toContain('target="_blank"')
  })

  it('marks highlighted words as whole words, ignores case, and skips links and code', () => {
    const highlights = [
      { id: 1, term: 'lens' },
      { id: 2, term: 'focal length' },
      { id: 3, term: 'length' },
    ]
    const markdown = 'A Lens and lenses. The focal\nlength, a length. [lens](https://x.org) `lens`'
    const { container } = render(<NoteText markdown={markdown} highlights={highlights} onHighlightClick={() => {}} />)
    const marks = [...container.querySelectorAll('mark.word-mark')].map((m) => m.textContent)
    expect(marks).toEqual(['Lens', 'focal\nlength', 'length'])
    expect(container.querySelector('a mark')).toBeNull()
    expect(container.querySelector('code mark')).toBeNull()
  })

  it('gives back the word id on a click on a marked word', async () => {
    const onClick = vi.fn()
    render(<NoteText markdown="Power is work over time." highlights={[{ id: 7, term: 'work' }]} onHighlightClick={onClick} />)
    await userEvent.click(screen.getByRole('button', { name: 'work' }))
    expect(onClick).toHaveBeenCalledWith(7)
  })
})
