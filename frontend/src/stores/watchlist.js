import { writable } from 'svelte/store'
import { api } from '../api.js'

export const watchlist = writable([])

export async function refreshWatchlist() {
  watchlist.set(await api.watchlist())
}

export async function addToWatchlist(title) {
  const saved = await api.addWatch({
    title_id: title.id,
    title: title.title,
    poster: title.poster,
  })
  watchlist.update((items) => [saved, ...items.filter((i) => i.title_id !== saved.title_id)])
}

export async function removeFromWatchlist(titleId) {
  await api.removeWatch(titleId)
  watchlist.update((items) => items.filter((i) => i.title_id !== titleId))
}
