import { render } from '@testing-library/react'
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
})
