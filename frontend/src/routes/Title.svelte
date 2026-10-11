<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { watchlist, addToWatchlist, removeFromWatchlist } from '../stores/watchlist.js'
  import ProviderButtons from '../lib/components/ProviderButtons.svelte'

  let { id } = $props()

  let title = $state(null)
  let offers = $state([])
  let loading = $state(false)
  let error = $state('')

  let inWatchlist = $derived($watchlist.some((i) => i.title_id === id))

  async function load(titleId, r) {
    loading = true
    error = ''
    try {
      const [t, o] = await Promise.all([
        api.title(titleId, r),
        api.offers(titleId, r).catch(() => []),
      ])
      title = t
      offers = o
    } catch (err) {
      error = 'Could not load this title.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  $effect(() => {
    load(id, $region)
  })

  async function toggleWatchlist() {
    if (!title) return
    if (inWatchlist) {
      await removeFromWatchlist(title.id)
    } else {
      await addToWatchlist(title)
    }
  }
</script>

{#if loading}
  <p class="status">Loading…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else if title}
  <article class="title">
    {#if title.backdrop}
      <div class="backdrop" style={`background-image:url(${title.backdrop})`}></div>
    {/if}
    <div class="body">
      {#if title.poster}
        <img class="poster" src={title.poster} alt={title.title} />
      {/if}
      <div class="info">
        <h1>
          {title.title}
          {#if title.year}<span class="year">({title.year})</span>{/if}
        </h1>
        <p class="type">{title.media_type}</p>
        {#if title.overview}<p class="overview">{title.overview}</p>{/if}
        <button class="watch" onclick={toggleWatchlist}>
          {inWatchlist ? 'Remove from watchlist' : 'Add to watchlist'}
        </button>
        <ProviderButtons {offers} />
      </div>
    </div>
  </article>
{/if}

<style>
  .backdrop {
    height: 220px;
    background-size: cover;
    background-position: center;
    border-radius: 10px;
    mask-image: linear-gradient(to bottom, #000 40%, transparent);
  }
  .body {
    display: flex;
    gap: 1.25rem;
    margin-top: -60px;
    position: relative;
  }
  .poster {
    width: 160px;
    border-radius: 8px;
    flex: 0 0 auto;
  }
  .info {
    flex: 1;
  }
  h1 {
    margin: 0 0 0.25rem;
    font-size: 1.5rem;
  }
  .year {
    color: #9aa4b2;
    font-weight: 400;
  }
  .type {
    text-transform: capitalize;
    color: #9aa4b2;
    margin: 0 0 0.75rem;
    font-size: 0.85rem;
  }
  .overview {
    line-height: 1.5;
    color: #cbd3dd;
  }
  .watch {
    background: transparent;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.45rem 0.75rem;
    cursor: pointer;
    margin-bottom: 1rem;
  }
  .watch:hover {
    border-color: #3b82f6;
  }
  .status {
    color: #9aa4b2;
  }
  .error {
    color: #f87171;
  }
</style>
