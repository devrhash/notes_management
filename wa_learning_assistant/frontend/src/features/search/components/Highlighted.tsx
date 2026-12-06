import type { ReactNode } from 'react'

/** The text with each [start, end] range in a <mark>. The ranges come sorted and do not overlap. */
export function Highlighted({ text, ranges, className }: { text: string; ranges: [number, number][]; className?: string }) {
  const parts: ReactNode[] = []
  let last = 0
  for (const [start, end] of ranges) {
    if (start < last || end > text.length || start >= end) continue
    if (start > last) parts.push(text.slice(last, start))
    parts.push(
      <mark key={start} className={className}>
        {text.slice(start, end)}
      </mark>,
    )
    last = end
  }
  if (last < text.length) parts.push(text.slice(last))
  return <>{parts}</>
}
