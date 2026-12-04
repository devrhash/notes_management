import { audioTypeOf, extensionFor } from './audio'

describe('audio helpers', () => {
  it('keeps a real audio type and guesses a missing one from the name', () => {
    expect(audioTypeOf(new File([''], 'a.ogg', { type: 'audio/ogg' }))).toBe('audio/ogg')
    expect(audioTypeOf(new File([''], 'memo.M4A'))).toBe('audio/mp4')
    expect(audioTypeOf(new File([''], 'rec.webm', { type: 'video/webm' }))).toBe('audio/webm')
    expect(audioTypeOf(new File([''], 'notes.txt', { type: 'text/plain' }))).toBeUndefined()
  })

  it('picks a file extension for a recording type', () => {
    expect(extensionFor('audio/webm;codecs=opus')).toBe('webm')
    expect(extensionFor('audio/mp4')).toBe('m4a')
    expect(extensionFor('audio/x-unknown')).toBe('bin')
  })
})
