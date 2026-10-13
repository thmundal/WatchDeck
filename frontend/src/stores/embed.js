import { writable } from 'svelte/store'

// The offer currently playing in the embedded player overlay, or null.
export const embedOffer = writable(null)

export function openEmbed(offer) {
  embedOffer.set(offer)
}

export function closeEmbed() {
  embedOffer.set(null)
}
