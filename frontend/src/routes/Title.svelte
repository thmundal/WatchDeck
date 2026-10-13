<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { openEmbed } from '../stores/embed.js'
  import { watchlist, addToWatchlist, removeFromWatchlist } from '../stores/watchlist.js'
  import ProviderButtons from '../lib/components/ProviderButtons.svelte'
  import ProviderPicker from '../lib/components/ProviderPicker.svelte'
  import SeasonEpisodes from '../lib/components/SeasonEpisodes.svelte'

  let { id } = $props()

  let title = $state(null)
  let offers = $state([])
  let trailer = $state(null)
  let watchOffer = $state(null)
  let loading = $state(false)
  let error = $state('')

  // Per-title override: which service's offers to play. null = priority order.
  let preferredProvider = $state(null)
  let pickerOpen = $state(false)

  let inWatchlist = $derived($watchlist.some((i) => i.title_id === id))

  // Services that have the show, for the picker. One row per provider id.
  let providerList = $derived.by(() => {
    const byId = new Map()
    for (const o of offers) {
      if (!byId.has(o.provider)) byId.set(o.provider, { id: o.provider, name: o.provider_name })
    }
    return [...byId.values()].sort((a, b) => a.name.localeCompare(b.name))
  })

  const WATCH_LABELS = { FLATRATE: 'Watch', FREE: 'Watch free', ADS: 'Watch', RENT: 'Rent', BUY: 'Buy' }
  const KNOWN_MONETIZATIONS = ['FLATRATE', 'FREE', 'ADS', 'RENT', 'BUY']

  // Custom services only offer a search link, so say so instead of claiming a stream.
  function isCustom(offer) {
    return offer && !KNOWN_MONETIZATIONS.includes(offer.monetization)
  }

  function watchLabel(offer) {
    if (offer && offer.embed) return 'Play'
    return isCustom(offer) ? 'Look up' : WATCH_LABELS[offer.monetization] || 'Watch'
  }

  async function load(titleId, r) {
    loading = true
    error = ''
    title = null
    offers = []
    trailer = null
    watchOffer = null
    preferredProvider = null
    try {
      const [t, o, tr] = await Promise.all([
        api.title(titleId, r),
        api.offers(titleId, r).catch(() => []),
        api.trailer(titleId, r).catch(() => null),
      ])
      title = t
      offers = o
      trailer = tr
    } catch (err) {
      error = 'Could not load this title.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  async function loadWatch() {
    try {
      watchOffer = await api.watch(id, $region, preferredProvider)
    } catch (err) {
      watchOffer = null
      console.error(err)
    }
  }

  $effect(() => {
    load(id, $region)
  })

  $effect(() => {
    // Re-pick the main watch offer when the title, region, or chosen provider changes.
    id
    $region
    preferredProvider
    loadWatch()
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

        <div class="watch-row">
          {#if watchOffer}
            {#if watchOffer.embed}
              <button class="watch-now" onclick={() => openEmbed(watchOffer)}>
                <span class="play" aria-hidden="true">▶</span>
                {watchLabel(watchOffer)} on {watchOffer.provider_name}
              </button>
            {:else}
              <a
                class="watch-now"
                href={watchOffer.play_url || watchOffer.url}
              >
                <span class="play" aria-hidden="true">{isCustom(watchOffer) ? '⌕' : '▶'}</span>
                {watchLabel(watchOffer)} on {watchOffer.provider_name}
              </a>
            {/if}
          {:else if !loading}
            <p class="status">Not available to stream in this region.</p>
          {/if}

          {#if title.media_type === 'show' && providerList.length > 1}
            <button
              class="pick"
              onclick={() => (pickerOpen = true)}
              title="Choose which service plays the episodes"
              aria-label="Choose which service plays the episodes"
            >
              <span aria-hidden="true">⇄</span>
            </button>
          {/if}
        </div>

        {#if title.overview}<p class="overview">{title.overview}</p>{/if}
        <button class="watchlist" onclick={toggleWatchlist}>
          {inWatchlist ? 'Remove from watchlist' : 'Add to watchlist'}
        </button>
        <ProviderButtons {offers} />

        {#if title.media_type === 'show' && $region}
          <SeasonEpisodes titleId={title.id} region={$region} provider={preferredProvider} />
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

  <ProviderPicker
    open={pickerOpen}
    providers={providerList}
    selected={preferredProvider}
    onSelect={(pid) => {
      preferredProvider = pid
      pickerOpen = false
    }}
    onClose={() => (pickerOpen = false)}
  />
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
  .watch-row {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    margin-bottom: 1rem;
    flex-wrap: wrap;
  }
  .watch-now {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    background: #2563eb;
    color: #fff;
    text-decoration: none;
    border: 0;
    cursor: pointer;
    font: inherit;
    border-radius: 8px;
    padding: 0.6rem 1.1rem;
    font-weight: 600;
  }
  .watch-now:hover {
    background: #1d4ed8;
  }
  .pick {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    background: transparent;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 8px;
    padding: 0.6rem 0.7rem;
    cursor: pointer;
    font: inherit;
    font-size: 1rem;
    line-height: 1;
  }
  .pick:hover {
    border-color: #3b82f6;
    color: #93c5fd;
  }
  .watch-row .status {
    margin: 0;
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
