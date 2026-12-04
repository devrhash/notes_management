import { useCallback, useEffect, useRef, useState } from 'react'
import { pickRecordingType } from '@/lib/audio'

export type RecorderStatus = 'idle' | 'starting' | 'recording' | 'recorded'

export interface Recording {
  blob: Blob
  url: string
  mimeType: string
  seconds: number
}

const MAX_SECONDS = 15 * 60

function describe(error: unknown): string {
  if (error instanceof DOMException && (error.name === 'NotAllowedError' || error.name === 'SecurityError')) {
    return 'Microphone access is blocked. Allow it in the browser settings (the page must use https).'
  }
  if (error instanceof DOMException && error.name === 'NotFoundError') return 'No microphone was found.'
  return error instanceof Error ? error.message : 'Could not start the recording.'
}

/** Record from the microphone with MediaRecorder. The result is a Blob plus an object URL for preview. */
export function useRecorder() {
  const [status, setStatus] = useState<RecorderStatus>('idle')
  const [seconds, setSeconds] = useState(0)
  const [recording, setRecording] = useState<Recording | null>(null)
  const [error, setError] = useState<string | null>(null)

  const recorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)
  const timerRef = useRef<number | undefined>(undefined)
  const startedAtRef = useRef(0)

  const releaseMicrophone = useCallback(() => {
    window.clearInterval(timerRef.current)
    streamRef.current?.getTracks().forEach((track) => track.stop())
    streamRef.current = null
  }, [])

  const stop = useCallback(() => {
    if (recorderRef.current?.state === 'recording') recorderRef.current.stop()
  }, [])

  const start = useCallback(async () => {
    if (typeof MediaRecorder === 'undefined' || !navigator.mediaDevices?.getUserMedia) {
      setError('This browser cannot record audio. Upload a file instead.')
      return
    }
    setError(null)
    setStatus('starting')
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } })
      streamRef.current = stream
      const preferred = pickRecordingType()
      const recorder = new MediaRecorder(stream, preferred ? { mimeType: preferred } : undefined)
      const chunks: Blob[] = []
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunks.push(event.data)
      }
      recorder.onstop = () => {
        releaseMicrophone()
        const mimeType = recorder.mimeType || preferred || 'audio/webm'
        const blob = new Blob(chunks, { type: mimeType })
        const elapsed = (Date.now() - startedAtRef.current) / 1000
        setRecording({ blob, url: URL.createObjectURL(blob), mimeType, seconds: elapsed })
        setStatus('recorded')
      }
      recorderRef.current = recorder
      startedAtRef.current = Date.now()
      setSeconds(0)
      recorder.start(1000)
      setStatus('recording')
      timerRef.current = window.setInterval(() => {
        const elapsed = (Date.now() - startedAtRef.current) / 1000
        setSeconds(elapsed)
        if (elapsed >= MAX_SECONDS) stop()
      }, 250)
    } catch (e) {
      releaseMicrophone()
      setError(describe(e))
      setStatus('idle')
    }
  }, [releaseMicrophone, stop])

  const reset = useCallback(() => {
    setRecording((current) => {
      if (current) URL.revokeObjectURL(current.url)
      return null
    })
    setSeconds(0)
    setStatus('idle')
  }, [])

  // Free the microphone if the page closes during a recording.
  useEffect(
    () => () => {
      if (recorderRef.current?.state === 'recording') {
        recorderRef.current.onstop = null
        recorderRef.current.stop()
      }
      releaseMicrophone()
    },
    [releaseMicrophone],
  )

  useEffect(() => () => {
    if (recording) URL.revokeObjectURL(recording.url)
  }, [recording])

  return { status, seconds, recording, error, start, stop, reset, maxSeconds: MAX_SECONDS }
}
