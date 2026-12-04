/** Recording formats, best first. Chrome and Firefox record webm; Safari records mp4. */
const RECORDING_TYPES = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4', 'audio/webm']

export function pickRecordingType(): string | undefined {
  if (typeof MediaRecorder === 'undefined') return undefined
  return RECORDING_TYPES.find((t) => MediaRecorder.isTypeSupported(t))
}

const BY_EXTENSION: Record<string, string> = {
  m4a: 'audio/mp4',
  mp4: 'audio/mp4',
  aac: 'audio/aac',
  mp3: 'audio/mpeg',
  ogg: 'audio/ogg',
  oga: 'audio/ogg',
  opus: 'audio/ogg',
  webm: 'audio/webm',
  wav: 'audio/wav',
  flac: 'audio/flac',
}

/** Some phones give an empty or wrong type for audio files; the server needs an audio/* type. */
export function audioTypeOf(file: File): string | undefined {
  if (file.type.startsWith('audio/')) return file.type
  const ext = file.name.split('.').pop()?.toLowerCase() ?? ''
  return BY_EXTENSION[ext] ?? (file.type === 'video/webm' ? 'audio/webm' : undefined)
}

export function extensionFor(mimeType: string): string {
  const base = mimeType.split(';')[0]?.trim() ?? ''
  const found = Object.entries(BY_EXTENSION).find(([, type]) => type === base)
  return found?.[0] ?? 'bin'
}
