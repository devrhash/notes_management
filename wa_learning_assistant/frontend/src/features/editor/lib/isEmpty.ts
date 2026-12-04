/** True when the Markdown has no real text (only spaces, empty list items, or format marks). */
export function isEmptyMarkdown(markdown: string): boolean {
  return !markdown.replace(/<\/?u>|&nbsp;|[*_~#>`\-[\]\s]|\d+\./g, '').trim()
}
