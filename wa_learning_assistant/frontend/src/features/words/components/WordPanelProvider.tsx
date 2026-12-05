import { type ReactNode, useCallback, useMemo, useState } from 'react'
import { useVisitWord } from '../hooks'
import type { Word } from '../types'
import { WordPanelContext } from '../wordPanel'

/** Keeps the open word of the side panel. A click on a word counts one visit on the server. */
export function WordPanelProvider({ children }: { children: ReactNode }) {
  const [wordId, setWordId] = useState<number | null>(null)
  const visit = useVisitWord()
  const { mutate } = visit

  const openWord = useCallback(
    (id: number) => {
      setWordId(id)
      mutate(id)
    },
    [mutate],
  )
  const showWord = useCallback((word: Word) => setWordId(word.id), [])
  const close = useCallback(() => setWordId(null), [])

  const value = useMemo(
    () => ({ wordId, openWord, showWord, close, visiting: visit.isPending, visitError: visit.error }),
    [wordId, openWord, showWord, close, visit.isPending, visit.error],
  )
  return <WordPanelContext.Provider value={value}>{children}</WordPanelContext.Provider>
}
