import { useEffect, useRef, useState } from 'react'
import { Button, Spinner } from '@/components/ui'
import { useNoteAudio } from '../hooks'

/** Loads the audio only after a tap, so a long list does not download every file. */
export function NoteAudio({ noteId, autoLoad = false }: { noteId: number; autoLoad?: boolean }) {
  const [wanted, setWanted] = useState(autoLoad)
  const { data, isLoading, error } = useNoteAudio(noteId, wanted)
  const audioRef = useRef<HTMLAudioElement>(null)

  // The audio comes as a Blob (it needs the token header); give it to the element as an object URL.
  useEffect(() => {
    const element = audioRef.current
    if (!data || !element) return
    const url = URL.createObjectURL(data)
    element.src = url
    if (!autoLoad) element.play().catch(() => undefined) // the user tapped Play
    return () => {
      element.removeAttribute('src')
      URL.revokeObjectURL(url)
    }
  }, [data, autoLoad])

  if (!wanted) {
    return (
      <Button variant="secondary" size="small" onClick={() => setWanted(true)}>
        ▶ Play
      </Button>
    )
  }
  if (error) return <small style={{ color: 'var(--color-danger)' }}>Could not load the audio.</small>
  if (isLoading || !data) return <Spinner />
  return <audio ref={audioRef} controls preload="metadata" />
}
