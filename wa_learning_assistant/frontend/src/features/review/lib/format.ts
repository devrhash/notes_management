/** 45 → "<1 min", 600 → "10 min", 7200 → "2 h", 345600 → "4 days", 5184000 → "2 mo" */
export function formatInterval(seconds: number): string {
  const minutes = seconds / 60
  if (minutes < 1) return '<1 min'
  if (minutes < 60) return `${Math.round(minutes)} min`
  const hours = minutes / 60
  if (hours < 24) return `${Math.round(hours)} h`
  const days = hours / 24
  if (days < 30) return `${Math.round(days)} day${Math.round(days) === 1 ? '' : 's'}`
  if (days < 365) return `${Math.round(days / 30)} mo`
  return `${(days / 365).toFixed(1).replace(/\.0$/, '')} y`
}

/** A fill-in-the-blank question split at its blanks ("___"), to show each blank as a box. */
export function clozeParts(prompt: string): string[] {
  return prompt.split(/_{3,}/)
}
