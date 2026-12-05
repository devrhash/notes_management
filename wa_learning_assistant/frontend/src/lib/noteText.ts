/** Markdown to one line of plain text: no #, *, _, `, >, list marks or link targets. */
export function plainLine(markdown: string): string {
  return markdown
    .replace(/!\[[^\]]*\]\([^)]*\)/g, '')
    .replace(/\[([^\]]*)\]\([^)]*\)/g, '$1')
    .replace(/<\/?u>/g, '')
    .replace(/^\s{0,3}(#{1,6}\s+|>\s?|[-*+]\s+(\[[ xX]\]\s+)?|\d+[.)]\s+)/gm, '')
    .replace(/[*_~`]+/g, '')
    .replace(/\s+/g, ' ')
    .trim()
}

/** A short title for a note: its first line with text, cut at about `max` characters. */
export function noteTitle(markdown: string, max = 60): string {
  const first = markdown.split('\n').map(plainLine).find((line) => line !== '') ?? ''
  if (first.length <= max) return first
  const cut = first.slice(0, max)
  const space = cut.lastIndexOf(' ')
  return `${(space > max / 2 ? cut.slice(0, space) : cut).trimEnd()}…`
}

/** Reading time in whole minutes, at about 200 words a minute; at least 1 for any text. */
export function readingMinutes(markdown: string): number {
  const words = plainLine(markdown).split(' ').filter(Boolean).length
  return words === 0 ? 0 : Math.max(1, Math.round(words / 200))
}
