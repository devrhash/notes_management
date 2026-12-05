import { describe, expect, it } from 'vitest'
import { noteTitle, plainLine, readingMinutes } from './noteText'

describe('noteTitle', () => {
  it('uses the first line with text, without Markdown marks', () => {
    expect(noteTitle('\n\n## **Lens** power\nmore text')).toBe('Lens power')
    expect(noteTitle('- [x] done item')).toBe('done item')
    expect(noteTitle('> a [link](https://x.y) here')).toBe('a link here')
  })

  it('cuts a long line at a word', () => {
    const title = noteTitle('one two three four five six seven eight nine ten', 20)
    expect(title).toBe('one two three four…')
  })

  it('gives an empty string for an empty note', () => {
    expect(noteTitle('  \n ')).toBe('')
  })
})

describe('readingMinutes', () => {
  it('counts about 200 words a minute, at least 1', () => {
    expect(readingMinutes('')).toBe(0)
    expect(readingMinutes('a few words')).toBe(1)
    expect(readingMinutes(Array(600).fill('word').join(' '))).toBe(3)
  })
})

describe('plainLine', () => {
  it('removes underline tags and code marks', () => {
    expect(plainLine('<u>key</u> `code`')).toBe('key code')
  })
})
