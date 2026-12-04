import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from '@/app/App'
import { registerServiceWorker } from '@/features/notifications'
import '@/styles/global.css'
import '@/styles/prose.css'

registerServiceWorker().catch((e) => console.warn('Service worker registration failed', e))

createRoot(document.getElementById('root') as HTMLElement).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
