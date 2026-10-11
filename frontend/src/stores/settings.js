import { writable } from 'svelte/store'

import { api } from '../api.js'

export const settings = writable({ provider_priority: [] })

export async function loadSettings() {
  try {
    settings.set(await api.settings())
  } catch {
    settings.set({ provider_priority: [] })
  }
}

export async function saveSettings(next) {
  const saved = await api.saveSettings(next)
  settings.set(saved)
  return saved
}
