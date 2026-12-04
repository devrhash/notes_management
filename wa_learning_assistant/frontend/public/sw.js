/* Service worker: shows push notifications and opens the right page when you tap one.
 * It has no build step, so it is plain JavaScript. The server sends it with "Cache-Control: no-cache". */

const DEFAULT_TITLE = 'Learning Assistant'

self.addEventListener('install', () => {
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim())
})

function readPayload(event) {
  if (!event.data) return {}
  try {
    return event.data.json()
  } catch {
    return { body: event.data.text() }
  }
}

async function tellOpenPages(message) {
  const pages = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
  for (const page of pages) page.postMessage(message)
}

self.addEventListener('push', (event) => {
  const payload = readPayload(event)
  const tag = payload.tag || undefined
  event.waitUntil(
    Promise.all([
      self.registration.showNotification(payload.title || DEFAULT_TITLE, {
        body: payload.body || '',
        tag,
        renotify: Boolean(tag),
        requireInteraction: true,
        icon: '/icons/icon-192.png',
        badge: '/icons/badge-96.png',
        data: { url: payload.url || '/', ...(payload.data || {}) },
      }),
      // An open app refreshes its inbox at once.
      tellOpenPages({ type: 'push-received', payload }),
    ]),
  )
})

self.addEventListener('notificationclick', (event) => {
  event.notification.close()
  const target = new URL(event.notification.data?.url || '/', self.location.origin)
  event.waitUntil(
    (async () => {
      const pages = await self.clients.matchAll({ type: 'window', includeUncontrolled: true })
      const page = pages.find((p) => new URL(p.url).origin === self.location.origin)
      if (page) {
        // The app does the navigation itself, so it keeps its state and does not reload.
        await page.focus()
        page.postMessage({ type: 'navigate', url: target.pathname + target.search })
        return
      }
      await self.clients.openWindow(target.href)
    })(),
  )
})
