import { writable } from 'svelte/store'

const STORAGE_KEY = 'watchdeck.region'
const DEFAULT_REGION = localStorage.getItem(STORAGE_KEY) || 'NO'

export const region = writable(DEFAULT_REGION)

region.subscribe((value) => {
  if (value) localStorage.setItem(STORAGE_KEY, value)
})
