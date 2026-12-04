import { useEffect, useId, useRef, useState } from 'react'
import { Spinner } from '@/components/ui'
import type { ParsedMindMap } from '../lib/parse'
import { toMermaid } from '../lib/toMermaid'
import styles from './MindMap.module.css'

type Mermaid = (typeof import('mermaid'))['default']
let loading: Promise<Mermaid> | null = null

/** Mermaid is large, so it loads only when a page shows a mind map. */
function loadMermaid(): Promise<Mermaid> {
  loading ??= import('mermaid').then(({ default: mermaid }) => {
    const dark = window.matchMedia?.('(prefers-color-scheme: dark)').matches
    // "strict": no scripts, no click handlers, and the labels are cleaned.
    mermaid.initialize({ startOnLoad: false, securityLevel: 'strict', theme: dark ? 'dark' : 'default' })
    return mermaid
  })
  return loading
}

/** Draws the mind map as a diagram. Cycles (A → B → C → A) are drawn as they are. */
export function MindMapView({ map }: { map: ParsedMindMap }) {
  const ref = useRef<HTMLDivElement>(null)
  const id = `mindmap-${useId().replace(/[^a-zA-Z0-9]/g, '')}`
  // Which code is on the screen now, or why it failed. "Busy" is the time between a change and the result.
  const [result, setResult] = useState<{ code: string; error: string | null } | null>(null)
  const empty = map.nodes.length === 0
  const code = toMermaid(map)

  useEffect(() => {
    if (empty) return
    let cancelled = false
    loadMermaid()
      .then((mermaid) => mermaid.render(id, code))
      .then(({ svg }) => {
        if (cancelled || !ref.current) return
        ref.current.innerHTML = svg // Mermaid made and cleaned this SVG ("strict" mode)
        setResult({ code, error: null })
      })
      .catch((e: unknown) => {
        if (!cancelled) setResult({ code, error: e instanceof Error ? e.message : 'Could not draw the mind map.' })
      })
    return () => {
      cancelled = true
    }
  }, [id, code, empty])

  if (empty) return null
  const busy = result?.code !== code
  const error = !busy ? result?.error : null
  return (
    <div className={styles.view}>
      {busy && <Spinner />}
      {error && <small style={{ color: 'var(--color-danger)' }}>{error}</small>}
      <div
        ref={ref}
        className={styles.diagram}
        role="img"
        aria-label={`Mind map: ${map.edges.map((e) => e.join(' to ')).join('; ')}`}
      />
    </div>
  )
}
