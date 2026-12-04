import { useState } from 'react'
import { Alert, Button, ErrorAlert } from '@/components/ui'
import { type Note, useGenerateMindMap, useUpdateNote } from '@/features/notes'
import { parseMindMap } from '../lib/parse'
import styles from './MindMap.module.css'
import { MindMapView } from './MindMapView'

/** The owner's mind map: let the AI make a first version, then change the arrow lines by hand. */
export function MindMapEditor({ note }: { note: Note }) {
  const [text, setText] = useState(note.mind_map.text)
  const [savedText, setSavedText] = useState(note.mind_map.text)
  const update = useUpdateNote()
  const generate = useGenerateMindMap()
  const parsed = parseMindMap(text)
  const changed = text.trim() !== savedText.trim()

  async function save() {
    const saved = await update.mutateAsync({ id: note.id, update: { mind_map: text } })
    setText(saved.mind_map.text)
    setSavedText(saved.mind_map.text)
  }

  async function makeWithAi() {
    if (text.trim() && !window.confirm('Replace the current mind map with a new one from the AI?')) return
    const saved = await generate.mutateAsync(note.id)
    setText(saved.mind_map.text)
    setSavedText(saved.mind_map.text)
  }

  return (
    <div className={styles.editor}>
      {parsed.ok ? <MindMapView map={parsed.map} /> : <Alert tone="warning">{parsed.error}</Alert>}
      <div>
        <label htmlFor="mind-map">Arrows</label>
        <textarea
          id="mind-map"
          className={styles.code}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={'A -> B\nB -> C\nC -> A, D'}
          spellCheck={false}
        />
        <p className={styles.hint}>One link on each line: “A -&gt; B”. Use a comma for more targets: “C -&gt; A, D”.</p>
      </div>
      <div className={styles.row}>
        <Button onClick={save} loading={update.isPending} disabled={!changed || !parsed.ok}>
          Save mind map
        </Button>
        <Button
          variant="secondary"
          onClick={makeWithAi}
          loading={generate.isPending}
          disabled={!note.text.trim()}
          title={note.text.trim() ? undefined : 'The note has no text yet'}
        >
          ✨ Make with AI
        </Button>
      </div>
      <ErrorAlert error={update.error ?? generate.error} />
    </div>
  )
}
