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
  genres: () => request('/genres'),
  providers: (region, all = false) =>
    request(`/providers${qs({ region, all: all ? 'true' : undefined })}`),
  rows: (region, filters = {}) => request(`/rows${qs({ region, ...filters })}`),
  browse: (region, filters = {}, count = 60, offset = 0) =>
    request(`/browse${qs({ region, count, offset, ...filters })}`),
  search: (query, region, filters = {}, count = 20) =>
    request(`/search${qs({ region, count, ...filters, q: query })}`),
  title: (id, region) => request(`/titles/${encodeURIComponent(id)}${qs({ region })}`),
  offers: (id, region) => request(`/titles/${encodeURIComponent(id)}/offers${qs({ region })}`),
  trailer: (id, region) =>
    request(`/titles/${encodeURIComponent(id)}/trailer${qs({ region })}`),
  watch: (id, region, provider) =>
    request(`/titles/${encodeURIComponent(id)}/watch${qs({ region, provider })}`),
  settings: () => request('/settings'),
  saveSettings: (value) =>
    request('/settings', { method: 'PUT', body: JSON.stringify(value) }),
  customServices: () => request('/custom-services'),
  createCustomService: (value) =>
    request('/custom-services', { method: 'POST', body: JSON.stringify(value) }),
  updateCustomService: (id, value) =>
    request(`/custom-services/${encodeURIComponent(id)}`, {
      method: 'PUT',
      body: JSON.stringify(value),
    }),
  deleteCustomService: (id) =>
    request(`/custom-services/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  watchlist: () => request('/watchlist'),
  addWatch: (item) => request('/watchlist', { method: 'POST', body: JSON.stringify(item) }),
  removeWatch: (id) => request(`/watchlist/${encodeURIComponent(id)}`, { method: 'DELETE' }),
  seasons: (id, region) => request(`/titles/${encodeURIComponent(id)}/seasons${qs({ region })}`),
  episodes: (id, seasonId, region, provider) =>
    request(
      `/titles/${encodeURIComponent(id)}/seasons/${encodeURIComponent(seasonId)}/episodes${qs({ region, provider })}`,
    ),
}
