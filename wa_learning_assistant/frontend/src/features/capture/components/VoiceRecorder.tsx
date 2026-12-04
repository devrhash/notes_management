import { Button, ErrorAlert } from '@/components/ui'
import { extensionFor } from '@/lib/audio'
import { formatDuration } from '@/lib/format'
import { useRecorder } from '../hooks/useRecorder'
import styles from './Capture.module.css'

interface VoiceRecorderProps {
  onSave: (audio: Blob, filename: string) => Promise<unknown>
  busy: boolean
}

export function VoiceRecorder({ onSave, busy }: VoiceRecorderProps) {
  const { status, seconds, recording, error, start, stop, reset, maxSeconds } = useRecorder()
  const isRecording = status === 'recording'

  async function save() {
    if (!recording) return
    await onSave(recording.blob, `voice-note.${extensionFor(recording.mimeType)}`)
    reset()
  }

  return (
    <div className={styles.recorder}>
      {status !== 'recorded' && (
        <>
          <button
            type="button"
            className={[styles.recordButton, isRecording && styles.recording].filter(Boolean).join(' ')}
            onClick={isRecording ? stop : start}
            disabled={status === 'starting'}
            aria-label={isRecording ? 'Stop recording' : 'Start recording'}
          >
            {isRecording ? '■' : '🎙'}
          </button>
          <p className={isRecording ? styles.timer : styles.hint}>
            {isRecording ? formatDuration(seconds) : 'Tap to record. Tap again to stop.'}
          </p>
          {isRecording && <p className={styles.hint}>Stops by itself at {formatDuration(maxSeconds)}.</p>}
        </>
      )}

      {status === 'recorded' && recording && (
        <>
          <audio controls src={recording.url} />
          <p className={styles.hint}>{formatDuration(recording.seconds)} recorded</p>
          <div className={styles.row}>
            <Button variant="secondary" onClick={reset} disabled={busy}>
              Discard
            </Button>
            <Button onClick={save} loading={busy}>
              Save voice note
            </Button>
          </div>
        </>
      )}
      {error && <ErrorAlert error={new Error(error)} />}
    </div>
  )
}
