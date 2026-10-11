<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import SearchBar from '../lib/components/SearchBar.svelte'
  import PosterCard from '../lib/components/PosterCard.svelte'

  let { query = '', onSearch } = $props()

  let results = $state([])
  let loading = $state(false)
  let error = $state('')

  async function run(q) {
    if (!q) {
      results = []
      return
    }
    loading = true
    error = ''
    try {
      results = await api.search(q, $region)
    } catch (err) {
      error = 'Search failed.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  $effect(() => {
    run(query)
  })

  $effect(() => {
    const r = $region
    if (query) run(query)
  })

  function submit(q) {
    if (onSearch) onSearch(q)
  }
</script>

  <SearchBar value={query} onsubmit={submit} />

{#if loading}
  <p class="status">Searching…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else if query}
  {#if results.length}
    <div class="grid">
      {#each results as item (item.id)}
        <PosterCard {item} />
      {/each}
    </div>
  {:else}
    <p class="status">No results for “{query}”.</p>
  {/if}
{/if}

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
    gap: 1rem;
    margin-top: 1.25rem;
  }
  .grid :global(.card) {
    width: 100%;
  }
  .grid :global(.poster) {
    width: 100%;
  }
  .status {
    color: #9aa4b2;
    margin-top: 1.25rem;
  }
  .error {
    color: #f87171;
  }
</style>
