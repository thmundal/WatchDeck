<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { filters, activeFilterCount } from '../stores/filters.js'
  import Row from '../lib/components/Row.svelte'
  import PosterCard from '../lib/components/PosterCard.svelte'
  import FilterBar from '../lib/components/FilterBar.svelte'

  const PAGE_SIZE = 60

  let rows = $state([])
  let items = $state([])
  let hasMore = $state(false)
  let loading = $state(false)
  let loadingMore = $state(false)
  let error = $state('')
  let sentinel = $state(null)

  let browsing = $derived(activeFilterCount($filters) > 0)

  async function loadRows(r, f) {
    loading = true
    error = ''
    try {
      rows = await api.rows(r, f)
    } catch (err) {
      error = 'Could not load titles.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  async function loadBrowse(r, f, append = false) {
    if (append) {
      if (loadingMore || !hasMore) return
      loadingMore = true
    } else {
      loading = true
    }
    error = ''
    try {
      const page = await api.browse(r, f, PAGE_SIZE, append ? items.length : 0)
      items = append ? [...items, ...page.items] : page.items
      hasMore = page.has_more
    } catch (err) {
      error = 'Could not load titles.'
      console.error(err)
    } finally {
      loading = false
      loadingMore = false
    }
  }

  function loadNextPage() {
    if (loading || loadingMore || !hasMore) return
    loadBrowse($region, $filters, true)
  }

  $effect(() => {
    const r = $region
    const f = $filters
    if (browsing) loadBrowse(r, f, false)
    else loadRows(r, f)
  })

  $effect(() => {
    if (!sentinel) return
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) loadNextPage()
      },
      { rootMargin: '500px 0px' },
    )
    observer.observe(sentinel)
    return () => observer.disconnect()
  })
</script>

<FilterBar />

{#if loading}
  <p class="status">Loading…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else if browsing}
  {#if items.length}
    <div class="grid">
      {#each items as item (item.id)}
        <PosterCard {item} />
      {/each}
    </div>
    {#if hasMore}
      <div class="sentinel" bind:this={sentinel} aria-hidden="true"></div>
      {#if loadingMore}
        <p class="status">Loading more…</p>
      {/if}
    {:else}
      <p class="end">That's everything ({items.length}).</p>
    {/if}
  {:else}
    <p class="status">No titles found for these filters.</p>
  {/if}
{:else if rows.length}
  {#each rows as row (row.id)}
    <Row title={row.title} items={row.items} />
  {/each}
{:else}
  <p class="status">No titles found for these filters.</p>
{/if}

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 1rem;
    margin-top: 1.25rem;
  }
  .sentinel {
    height: 1px;
  }
  .status {
    color: #9aa4b2;
    margin: 1.5rem 0;
    text-align: center;
  }
  .end {
    color: #6b7280;
    margin: 2rem 0;
    text-align: center;
    font-size: 0.9rem;
  }
  .error {
    color: #f87171;
  }
</style>
