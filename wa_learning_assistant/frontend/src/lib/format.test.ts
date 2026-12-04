import { formatDuration, formatWhen, plural } from './format'

describe('format', () => {
  const now = new Date(2026, 11, 3, 15, 0)

  it('shows today and yesterday by name', () => {
    expect(formatWhen(new Date(2026, 11, 3, 9, 5).toISOString(), now)).toMatch(/^Today /)
    expect(formatWhen(new Date(2026, 11, 2, 23, 59).toISOString(), now)).toMatch(/^Yesterday /)
    expect(formatWhen(new Date(2025, 0, 1).toISOString(), now)).toMatch(/2025/)
  })

  it('formats durations and plurals', () => {
    expect(formatDuration(75)).toBe('1:15')
    expect(formatDuration(-3)).toBe('0:00')
    expect(plural(1, 'note')).toBe('1 note')
    expect(plural(2, 'note')).toBe('2 notes')
  })
})
