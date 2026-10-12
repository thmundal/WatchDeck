// Minimal service worker. Its presence (with a fetch handler) is what makes the
// app installable as a PWA. API responses are intentionally never cached.
const CACHE = 'watchdeck-v2'

self.addEventListener('install', () => {
  self.skipWaiting()
})

self.addEventListener('activate', (event) => {
  event.waitUntil(self.clients.claim())
})

self.addEventListener('fetch', (event) => {
  const { request } = event
  if (request.method !== 'GET') return

  const url = new URL(request.url)
  if (url.origin !== self.location.origin) return
  if (url.pathname.startsWith('/api/')) return

  event.respondWith(fetch(request).catch(() => caches.match(request)))
})
