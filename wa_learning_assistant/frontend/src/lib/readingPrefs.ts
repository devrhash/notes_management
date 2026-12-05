import { useSyncExternalStore } from 'react'

/**
 * Reading comfort settings, kept on this device (localStorage).
 * - theme: "auto" follows the system light/dark setting; "paper", "sepia" and "night" are fixed.
 * - textSize: the size of note text. The rest of the interface keeps its size.
 */
export type Theme = 'auto' | 'paper' | 'sepia' | 'night'
export type TextSize = 'small' | 'medium' | 'large' | 'xlarge'

export interface ReadingPrefs {
  theme: Theme
  textSize: TextSize
}

export const THEMES: { value: Theme; label: string; icon: string }[] = [
  { value: 'auto', label: 'Same as system', icon: '◐' },
  { value: 'paper', label: 'Paper', icon: '☀️' },
  { value: 'sepia', label: 'Sepia', icon: '📜' },
  { value: 'night', label: 'Night', icon: '🌙' },
]

export const TEXT_SIZES: TextSize[] = ['small', 'medium', 'large', 'xlarge']
const SIZE_REM: Record<TextSize, string> = { small: '1rem', medium: '1.125rem', large: '1.25rem', xlarge: '1.375rem' }
// The colour of the browser bar on phones, for each theme.
const BAR_COLOR: Record<Exclude<Theme, 'auto'>, string> = { paper: '#f6f2e9', sepia: '#f1e7d0', night: '#1b1d1c' }

const KEY = 'reading-prefs'
const DEFAULTS: ReadingPrefs = { theme: 'auto', textSize: 'medium' }
const listeners = new Set<() => void>()

function load(): ReadingPrefs {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? '{}') as Partial<ReadingPrefs>
    return {
      theme: THEMES.some((t) => t.value === saved.theme) ? (saved.theme as Theme) : DEFAULTS.theme,
      textSize: TEXT_SIZES.includes(saved.textSize as TextSize) ? (saved.textSize as TextSize) : DEFAULTS.textSize,
    }
  } catch {
    return DEFAULTS
  }
}

let current = load()

/** Put the settings on <html>: data-theme for the colours, --reading-size for the note text. */
export function applyReadingPrefs(prefs: ReadingPrefs = current): void {
  const root = document.documentElement
  if (prefs.theme === 'auto') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', prefs.theme)
  root.style.setProperty('--reading-size', SIZE_REM[prefs.textSize])
  const dark = prefs.theme === 'night' || (prefs.theme === 'auto' && window.matchMedia?.('(prefers-color-scheme: dark)').matches)
  const bar = prefs.theme === 'auto' ? (dark ? BAR_COLOR.night : BAR_COLOR.paper) : BAR_COLOR[prefs.theme]
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', bar)
}

export function setReadingPrefs(change: Partial<ReadingPrefs>): void {
  current = { ...current, ...change }
  try {
    localStorage.setItem(KEY, JSON.stringify(current))
  } catch {
    // Private mode: the setting works until the page closes.
  }
  applyReadingPrefs(current)
  listeners.forEach((l) => l())
}

/** One step bigger (+1) or smaller (-1). */
export function stepTextSize(size: TextSize, step: 1 | -1): TextSize {
  const i = Math.min(TEXT_SIZES.length - 1, Math.max(0, TEXT_SIZES.indexOf(size) + step))
  return TEXT_SIZES[i] ?? size
}

export function useReadingPrefs(): ReadingPrefs {
  return useSyncExternalStore(
    (listener) => {
      listeners.add(listener)
      return () => listeners.delete(listener)
    },
    () => current,
  )
}
