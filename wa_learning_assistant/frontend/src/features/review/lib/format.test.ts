import { clozeParts, formatInterval } from './format'

describe('formatInterval', () => {
  it.each([
    [30, '<1 min'],
    [600, '10 min'],
    [7200, '2 h'],
    [86400, '1 day'],
    [4 * 86400, '4 days'],
    [60 * 86400, '2 mo'],
    [730 * 86400, '2 y'],
  ])('%i seconds is %s', (seconds, text) => expect(formatInterval(seconds)).toBe(text))
})

describe('clozeParts', () => {
  it('splits at each blank', () => {
    expect(clozeParts('Lens power is ___ over ____ length')).toEqual(['Lens power is ', ' over ', ' length'])
  })
})
