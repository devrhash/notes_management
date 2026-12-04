import { type ChangeEvent, useRef, useState } from 'react'
import { Alert, Button } from '@/components/ui'
import { audioTypeOf } from '@/lib/audio'
import styles from './Capture.module.css'

interface AudioFileUploadProps {
  onSave: (audio: Blob, filename: string) => Promise<unknown>
  busy: boolean
}

/** Upload voice notes that you recorded with another app (Voice Memos, a recorder app, WhatsApp export…). */
export function AudioFileUpload({ onSave, busy }: AudioFileUploadProps) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [files, setFiles] = useState<File[]>([])
  const [problem, setProblem] = useState<string | null>(null)

  function onChoose(event: ChangeEvent<HTMLInputElement>) {
    const chosen = Array.from(event.target.files ?? [])
    const rejected = chosen.filter((f) => !audioTypeOf(f))
    setProblem(rejected.length ? `Not audio: ${rejected.map((f) => f.name).join(', ')}` : null)
    setFiles(chosen.filter((f) => audioTypeOf(f)))
  }

  async function upload() {
    // One request per file: each file becomes its own note and its own question.
    for (const file of files) {
      const type = audioTypeOf(file) as string
      const blob = file.type === type ? file : new File([file], file.name, { type })
      await onSave(blob, file.name)
    }
    setFiles([])
    if (inputRef.current) inputRef.current.value = ''
  }

  return (
    <div className={styles.section}>
      <input
        ref={inputRef}
        type="file"
        accept="audio/*,.m4a,.mp3,.ogg,.opus,.wav,.webm,.aac,.flac"
        multiple
        onChange={onChoose}
        aria-label="Audio files"
      />
      {files.length > 0 && (
        <>
          <p className={styles.fileName}>{files.map((f) => f.name).join(', ')}</p>
          <Button onClick={upload} loading={busy} block>
            Upload {files.length === 1 ? 'file' : `${files.length} files`}
          </Button>
        </>
      )}
      {problem && <Alert tone="warning">{problem}</Alert>}
    </div>
  )
}
