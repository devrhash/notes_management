import { createContext, useContext } from 'react'
import type { Word } from './types'

export interface WordPanelValue {
  /** The word in the side panel, or null when the panel is closed. */
  wordId: number | null
  /** Open a word that you clicked (in a note or in a word list). This counts one visit. */
  openWord: (id: number) => void
  /** Show a word that the server just gave back (a new look-up already counted its visit). */
  showWord: (word: Word) => void
  close: () => void
  visiting: boolean
  visitError: Error | null
}

export const WordPanelContext = createContext<WordPanelValue | null>(null)

export function useWordPanel(): WordPanelValue {
  const value = useContext(WordPanelContext)
  if (!value) throw new Error('useWordPanel needs a WordPanelProvider above it')
  return value
}
