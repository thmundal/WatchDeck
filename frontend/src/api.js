const BASE = '/api'

async function request(path, options = {}) {
  const res = await fetch(BASE + path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const detail = await res.text().catch(() => '')
    throw new Error(`${res.status} ${res.statusText} ${detail}`)
  }
  if (res.status === 204) return null
  return res.json()
}

function qs(params) {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params || {})) {
    if (value !== undefined && value !== null && value !== '') search.set(key, value)
  }
  const s = search.toString()
  return s ? `?${s}` : ''
}

export const api = {
  regions: () => request('/regions'),
  rows: (region) => request(`/rows${qs({ region })}`),
  search: (query, region, count = 20) => request(`/search${qs({ q: query, region, count })}`),
  title: (id, region) => request(`/titles/${encodeURIComponent(id)}${qs({ region })}`),
  offers: (id, region) => request(`/titles/${encodeURIComponent(id)}/offers${qs({ region })}`),
  watchlist: () => request('/watchlist'),
  addWatch: (item) => request('/watchlist', { method: 'POST', body: JSON.stringify(item) }),
  removeWatch: (id) => request(`/watchlist/${encodeURIComponent(id)}`, { method: 'DELETE' }),
}
