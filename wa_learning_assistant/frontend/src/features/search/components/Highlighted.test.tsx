import { render } from '@testing-library/react'
import { Highlighted } from './Highlighted'

function html(text: string, ranges: [number, number][]) {
  return render(<Highlighted text={text} ranges={ranges} />).container.innerHTML
}

describe('Highlighted', () => {
  it('puts each range in a mark', () => {
    expect(html('Lens power of a lens', [[0, 4], [16, 20]])).toBe('<mark>Lens</mark> power of a <mark>lens</mark>')
  })

  it('shows the plain text without ranges, and skips bad ranges', () => {
    expect(html('abc', [])).toBe('abc')
    expect(html('abcdef', [[2, 4], [3, 5], [5, 99], [4, 4]])).toBe('ab<mark>cd</mark>ef')
  })

  it('escapes the text, so a note cannot add HTML', () => {
    expect(html('<b>x</b>', [[3, 4]])).toBe('&lt;b&gt;<mark>x</mark>&lt;/b&gt;')
  })
})
