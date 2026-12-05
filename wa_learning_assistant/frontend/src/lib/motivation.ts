/** Friendly words for the start page. Everything depends only on the date, so they do not change while you read. */

export function greeting(now: Date = new Date()): string {
  const hour = now.getHours()
  if (hour < 5) return 'Still up? Learning late'
  if (hour < 12) return 'Good morning'
  if (hour < 17) return 'Good afternoon'
  return 'Good evening'
}

export const QUOTES: { text: string; by: string }[] = [
  { text: 'Small steps every day add up to big results.', by: 'Proverb' },
  { text: 'The expert in anything was once a beginner.', by: 'Helen Hayes' },
  { text: 'Learning never exhausts the mind.', by: 'Leonardo da Vinci' },
  { text: 'It does not matter how slowly you go, as long as you do not stop.', by: 'Confucius' },
  { text: 'An investment in knowledge pays the best interest.', by: 'Benjamin Franklin' },
  { text: 'Live as if you were to die tomorrow. Learn as if you were to live forever.', by: 'Mahatma Gandhi' },
  { text: 'The beautiful thing about learning is that nobody can take it away from you.', by: 'B. B. King' },
  { text: 'Success is the sum of small efforts, repeated day in and day out.', by: 'Robert Collier' },
  { text: 'Education is the most powerful weapon which you can use to change the world.', by: 'Nelson Mandela' },
  { text: 'Tell me and I forget. Teach me and I remember. Involve me and I learn.', by: 'Proverb' },
]

/** The same quote all day; a new one each day. */
export function quoteOfTheDay(now: Date = new Date()): { text: string; by: string } {
  const day = Math.floor(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()) / 86_400_000)
  return QUOTES[day % QUOTES.length] ?? QUOTES[0]!
}

/** A short line that fits what the user has done so far. */
export function encouragement(notes: number, dueToday: number): string {
  if (notes === 0) return 'Your first note is the hardest one. Record a thought and it starts from there.'
  if (dueToday > 0) return `${dueToday} ${dueToday === 1 ? 'question waits' : 'questions wait'} for you. A short review keeps it all fresh.`
  if (notes < 10) return 'A good start. Every note you add makes the next one easier to remember.'
  if (notes < 50) return 'You are building a real library. Keep going!'
  return 'Look how far you have come. Your notes are a library of your own.'
}
