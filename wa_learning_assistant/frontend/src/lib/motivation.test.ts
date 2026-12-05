import { describe, expect, it } from 'vitest'
import { encouragement, greeting, QUOTES, quoteOfTheDay } from './motivation'

describe('motivation', () => {
  it('greets by the time of day', () => {
    expect(greeting(new Date(2026, 0, 1, 8))).toBe('Good morning')
    expect(greeting(new Date(2026, 0, 1, 14))).toBe('Good afternoon')
    expect(greeting(new Date(2026, 0, 1, 20))).toBe('Good evening')
  })

  it('gives one quote all day and another quote the next day', () => {
    const morning = quoteOfTheDay(new Date(2026, 4, 3, 7))
    expect(quoteOfTheDay(new Date(2026, 4, 3, 23))).toBe(morning)
    expect(quoteOfTheDay(new Date(2026, 4, 4, 7))).not.toBe(morning)
    expect(QUOTES).toContain(morning)
  })

  it('fits the words to the progress', () => {
    expect(encouragement(0, 0)).toMatch(/first note/)
    expect(encouragement(5, 1)).toBe('1 question waits for you. A short review keeps it all fresh.')
    expect(encouragement(80, 0)).toMatch(/library of your own/)
  })
})
