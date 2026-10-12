<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { filters } from '../stores/filters.js'
  import FilterBar from '../lib/components/FilterBar.svelte'
  import PosterCard from '../lib/components/PosterCard.svelte'

  let results = $state([])
  let loading = $state(false)
  let error = $state('')

  async function run(q, r, f) {
    loading = true
    error = ''
    try {
      results = await api.search(q, r, f)
    } catch (err) {
      error = 'Search failed.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  $effect(() => {
    const q = $filters.q
    const r = $region
    const f = $filters
    if (q) {
      run(q, r, f)
    } else {
      results = []
    }
  })
</script>

<FilterBar />

{#if loading}
  <p class="status">Searching…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else if $filters.q}
  {#if results.length}
    <div class="grid">
      {#each results as item (item.id)}
        <PosterCard {item} />
      {/each}
    </div>
  {:else}
    <p class="status">No results for “{$filters.q}”.</p>
  {/if}
{:else}
  <p class="status">Type in the search box to find titles, actors, directors or genres.</p>
{/if}

<style>
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(130px, 1fr));
    gap: 1rem;
    margin-top: 1.25rem;
  }
  .status {
    color: #9aa4b2;
    margin-top: 1.25rem;
  }
  .error {
    color: #f87171;
  }
</style>
