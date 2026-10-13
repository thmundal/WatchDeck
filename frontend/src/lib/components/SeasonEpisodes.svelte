<script>
  import { api } from '../../api.js'
  import { openEmbed } from '../../stores/embed.js'

  let { titleId, region, provider = null } = $props()

  let seasons = $state([])
  let seasonId = $state(null)
  let episodes = $state([])
  let loadingSeasons = $state(true)
  let loadingEpisodes = $state(false)
  let error = $state('')

  // Tracks the provider the shown episodes were fetched with, so a provider
  // change (but not a title/region reload) triggers a re-fetch.
  let lastProvider = null

  let selectedSeason = $derived(seasons.find((s) => s.id === seasonId) ?? null)

  function seasonLabel(s) {
    return s.title || `Season ${s.season_number ?? '?'}`
  }

  async function fetchEpisodes(sid) {
    loadingEpisodes = true
    try {
      episodes = await api.episodes(titleId, sid, region, provider)
    } catch (err) {
      error = 'Could not load episodes.'
      console.error(err)
    } finally {
      loadingEpisodes = false
    }
  }

  async function loadSeasons() {
    loadingSeasons = true
    error = ''
    seasons = []
    seasonId = null
    episodes = []
    lastProvider = provider
    try {
      seasons = await api.seasons(titleId, region)
      if (seasons.length) await selectSeason(seasons[0].id)
    } catch (err) {
      error = 'Could not load seasons.'
      console.error(err)
    } finally {
      loadingSeasons = false
    }
  }

  async function selectSeason(sid) {
    if (sid === seasonId) return
    seasonId = sid
    episodes = []
    await fetchEpisodes(sid)
  }

  $effect(() => {
    titleId
    region
    loadSeasons()
  })

  $effect(() => {
    const p = provider
    if (p === lastProvider) return
    lastProvider = p
    if (seasonId) fetchEpisodes(seasonId)
  })
</script>

{#if loadingSeasons}
  <p class="status">Loading seasons…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else if seasons.length}
  <section class="episodes">
    <div class="season-row">
      <h2>Episodes</h2>
      <div class="select-wrap">
        <label class="sr-only" for="season-select">Season</label>
        <select
          id="season-select"
          class="season-select"
          value={seasonId}
          onchange={(e) => selectSeason(e.currentTarget.value)}
        >
          {#each seasons as s (s.id)}
            <option value={s.id}>{seasonLabel(s)}</option>
          {/each}
        </select>
        <span class="caret" aria-hidden="true">▾</span>
      </div>
    </div>

    {#if selectedSeason?.episode_count}
      <p class="count">{selectedSeason.episode_count} episodes</p>
    {/if}

    {#if loadingEpisodes}
      <p class="status">Loading episodes…</p>
    {:else}
      <ul class="list">
        {#each episodes as ep (ep.id)}
          <li class="episode">
            <span class="num">{ep.episode_number}</span>
            <div class="detail">
              <div class="head">
                <span class="ep-title">{ep.title}</span>
                {#if ep.runtime_minutes}<span class="runtime">{ep.runtime_minutes} min</span>{/if}
              </div>
              {#if ep.overview}<p class="overview">{ep.overview}</p>{/if}
            </div>
            <div class="action">
              {#if ep.offer}
                {#if ep.offer.embed}
                  <button
                    class="play"
                    onclick={() => openEmbed(ep.offer)}
                    title={`Play on ${ep.offer.provider_name}`}
                  >
                    <span aria-hidden="true">▶</span>
                    <span class="play-label">Play</span>
                    <span class="on">{ep.offer.provider_name}</span>
                  </button>
                {:else}
                  <a
                    class="play"
                    href={ep.offer.play_url || ep.offer.url}
                    title={`Watch on ${ep.offer.provider_name}`}
                  >
                    <span aria-hidden="true">▶</span>
                    <span class="play-label">Watch</span>
                    <span class="on">{ep.offer.provider_name}</span>
                  </a>
                {/if}
              {:else}
                <span class="unavailable">Not available</span>
              {/if}
            </div>
          </li>
        {/each}
      </ul>
    {/if}
  </section>
{/if}

<style>
  .episodes {
    margin-top: 2rem;
  }
  .season-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    margin-bottom: 0.25rem;
  }
  .episodes h2 {
    margin: 0;
    font-size: 1.25rem;
  }
  .sr-only {
    position: absolute;
    width: 1px;
    height: 1px;
    padding: 0;
    margin: -1px;
    overflow: hidden;
    clip: rect(0, 0, 0, 0);
    white-space: nowrap;
    border: 0;
  }
  .select-wrap {
    position: relative;
    display: inline-flex;
    align-items: center;
  }
  .season-select {
    appearance: none;
    background: #1a2032;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.4rem 2rem 0.4rem 0.75rem;
    font-size: 0.95rem;
    font-weight: 600;
    cursor: pointer;
  }
  .season-select:hover {
    border-color: #3b82f6;
  }
  .season-select:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 1px;
  }
  .caret {
    position: absolute;
    right: 0.7rem;
    color: #9aa4b2;
    font-size: 0.75rem;
    pointer-events: none;
  }
  .count {
    margin: 0 0 0.5rem;
    color: #9aa4b2;
    font-size: 0.85rem;
  }
  .list {
    list-style: none;
    margin: 0;
    padding: 0;
  }
  .episode {
    display: flex;
    gap: 0.9rem;
    align-items: center;
    padding: 0.7rem 0.25rem;
    border-bottom: 1px solid #232a3a;
  }
  .episode:hover {
    background: #171b28;
  }
  .num {
    flex: 0 0 2ch;
    text-align: right;
    color: #9aa4b2;
    font-size: 1.05rem;
  }
  .detail {
    flex: 1;
    min-width: 0;
  }
  .head {
    display: flex;
    gap: 0.6rem;
    align-items: baseline;
  }
  .ep-title {
    font-weight: 600;
  }
  .runtime {
    color: #9aa4b2;
    font-size: 0.8rem;
    white-space: nowrap;
  }
  .overview {
    margin: 0.2rem 0 0;
    color: #9aa4b2;
    font-size: 0.9rem;
    line-height: 1.45;
  }
  .action {
    flex: 0 0 auto;
  }
  .play {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: #2563eb;
    color: #fff;
    text-decoration: none;
    border: 0;
    cursor: pointer;
    font: inherit;
    border-radius: 6px;
    padding: 0.45rem 0.85rem;
    font-weight: 600;
    white-space: nowrap;
  }
  .play:hover {
    background: #1d4ed8;
  }
  .play .on {
    font-weight: 400;
    opacity: 0.85;
  }
  .unavailable {
    color: #6b7280;
    font-size: 0.85rem;
  }
  .status {
    color: #9aa4b2;
  }
  .error {
    color: #f87171;
  }
</style>
