import { writable } from 'svelte/store'

export const EMPTY_FILTERS = { type: '', provider: '', genre: '', q: '' }

function createFilters() {
  const { subscribe, set, update } = writable({ ...EMPTY_FILTERS })
  return {
    subscribe,
    set: (key, value) => update((f) => ({ ...f, [key]: value })),
    reset: () => set({ ...EMPTY_FILTERS }),
  }
}

export const filters = createFilters()

export function activeFilterCount(f) {
  return [f.type, f.provider, f.genre, f.q].filter(Boolean).length
}
