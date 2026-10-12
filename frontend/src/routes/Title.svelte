<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { watchlist, addToWatchlist, removeFromWatchlist } from '../stores/watchlist.js'
  import ProviderButtons from '../lib/components/ProviderButtons.svelte'
  import SeasonEpisodes from '../lib/components/SeasonEpisodes.svelte'

  let { id } = $props()

  let title = $state(null)
  let offers = $state([])
  let trailer = $state(null)
  let watchOffer = $state(null)
  let loading = $state(false)
  let error = $state('')

  let inWatchlist = $derived($watchlist.some((i) => i.title_id === id))

  const WATCH_LABELS = { FLATRATE: 'Watch', FREE: 'Watch free', ADS: 'Watch', RENT: 'Rent', BUY: 'Buy' }
  const KNOWN_MONETIZATIONS = ['FLATRATE', 'FREE', 'ADS', 'RENT', 'BUY']

  // Custom services only offer a search link, so say so instead of claiming a stream.
  function isCustom(offer) {
    return offer && !KNOWN_MONETIZATIONS.includes(offer.monetization)
  }

  function watchLabel(offer) {
    return isCustom(offer) ? 'Look up' : WATCH_LABELS[offer.monetization] || 'Watch'
  }

  async function load(titleId, r) {
    loading = true
    error = ''
    title = null
    offers = []
    trailer = null
    watchOffer = null
    try {
      const [t, o, tr, w] = await Promise.all([
        api.title(titleId, r),
        api.offers(titleId, r).catch(() => []),
        api.trailer(titleId, r).catch(() => null),
        api.watch(titleId, r).catch(() => null),
      ])
      title = t
      offers = o
      trailer = tr
      watchOffer = w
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

        {#if watchOffer}
          <a
            class="watch-now"
            href={watchOffer.play_url || watchOffer.url}
          >
            <span class="play" aria-hidden="true">{isCustom(watchOffer) ? '⌕' : '▶'}</span>
            {watchLabel(watchOffer)} on {watchOffer.provider_name}
          </a>
        {:else if !loading}
          <p class="status">Not available to stream in this region.</p>
        {/if}

        {#if title.overview}<p class="overview">{title.overview}</p>{/if}
        <button class="watchlist" onclick={toggleWatchlist}>
          {inWatchlist ? 'Remove from watchlist' : 'Add to watchlist'}
        </button>
        <ProviderButtons {offers} />

        {#if title.media_type === 'show' && $region}
          <SeasonEpisodes titleId={title.id} region={$region} />
        {/if}

        {#if trailer}
          <div class="trailer">
            <iframe
              src={trailer.embed_url}
              title="Trailer"
              allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
              allowfullscreen
              loading="lazy"
            ></iframe>
          </div>
        {/if}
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
    aspect-ratio: 2 / 3;
    height: auto;
    align-self: flex-start;
    object-fit: cover;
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
  .watch-now {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: #2563eb;
    color: #fff;
    text-decoration: none;
    border-radius: 8px;
    padding: 0.6rem 1.1rem;
    font-weight: 600;
    margin-bottom: 1rem;
  }
  .watch-now:hover {
    background: #1d4ed8;
  }
  .play {
    font-size: 0.8rem;
  }
  .overview {
    line-height: 1.5;
    color: #cbd3dd;
  }
  .watchlist {
    background: transparent;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.45rem 0.75rem;
    cursor: pointer;
    margin-bottom: 1rem;
  }
  .watchlist:hover {
    border-color: #3b82f6;
  }
  .trailer {
    margin-top: 1.5rem;
    aspect-ratio: 16 / 9;
    width: 100%;
    background: #000;
    border-radius: 10px;
    overflow: hidden;
  }
  .trailer iframe {
    width: 100%;
    height: 100%;
    border: 0;
    display: block;
  }
  .status {
    color: #9aa4b2;
  }
  .error {
    color: #f87171;
  }
</style>
