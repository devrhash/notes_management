const time = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' })
const day = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short' })
const dayYear = new Intl.DateTimeFormat(undefined, { day: 'numeric', month: 'short', year: 'numeric' })

/** "Today 14:05", "Yesterday 09:10", "3 Dec 14:05", or "3 Dec 2025" for other years. */
export function formatWhen(iso: string, now: Date = new Date()): string {
  const d = new Date(iso)
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime()
  const diffDays = Math.floor((startOfToday - new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()) / 86_400_000)
  if (diffDays === 0) return `Today ${time.format(d)}`
  if (diffDays === 1) return `Yesterday ${time.format(d)}`
  if (d.getFullYear() === now.getFullYear()) return `${day.format(d)} ${time.format(d)}`
  return dayYear.format(d)
}

/** 75 → "1:15" */
export function formatDuration(seconds: number): string {
  const s = Math.max(0, Math.floor(seconds))
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`
}

export function plural(count: number, word: string): string {
  return `${count} ${word}${count === 1 ? '' : 's'}`
}
