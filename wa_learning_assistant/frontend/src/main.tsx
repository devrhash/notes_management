import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from '@/app/App'
import { registerServiceWorker } from '@/features/notifications'
import { applyReadingPrefs } from '@/lib/readingPrefs'
import '@/styles/global.css'
import '@/styles/prose.css'

// The theme and text size go on <html> before the first paint, so the page does not flash.
applyReadingPrefs()

registerServiceWorker().catch((e) => console.warn('Service worker registration failed', e))

createRoot(document.getElementById('root') as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
