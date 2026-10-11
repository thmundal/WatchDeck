<script>
  import { onMount } from 'svelte'
  import { api } from '../../api.js'
  import { region } from '../../stores/region.js'
  import { filters, activeFilterCount } from '../../stores/filters.js'

  let genres = $state([])
  let providers = $state([])

  onMount(async () => {
    try {
      genres = await api.genres()
    } catch (err) {
      console.error('Failed to load genres', err)
    }
  })

  $effect(() => {
    const r = $region
    api
      .providers(r)
      .then((list) => {
        providers = list
        if ($filters.provider && !list.some((p) => p.id === $filters.provider)) {
          filters.set('provider', '')
        }
      })
      .catch((err) => console.error('Failed to load providers', err))
  })

  let active = $derived(activeFilterCount($filters))
</script>

<div class="filters">
  <label>
    <span>Type</span>
    <select value={$filters.type} onchange={(e) => filters.set('type', e.currentTarget.value)}>
      <option value="">All</option>
      <option value="movie">Movies</option>
      <option value="show">Shows</option>
    </select>
  </label>

  <label>
    <span>Service</span>
    <select value={$filters.provider} onchange={(e) => filters.set('provider', e.currentTarget.value)}>
      <option value="">All services</option>
      {#each providers as p (p.id)}
        <option value={p.id}>{p.name}</option>
      {/each}
    </select>
  </label>

  <label>
    <span>Genre</span>
    <select value={$filters.genre} onchange={(e) => filters.set('genre', e.currentTarget.value)}>
      <option value="">All genres</option>
      {#each genres as g (g.code)}
        <option value={g.code}>{g.name}</option>
      {/each}
    </select>
  </label>

  {#if active}
    <button class="clear" onclick={() => filters.reset()}>Clear ({active})</button>
  {/if}
</div>

<style>
  .filters {
    display: flex;
    flex-wrap: wrap;
    gap: 0.75rem;
    align-items: flex-end;
    margin: 0.5rem 0 0.25rem;
  }
  label {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    font-size: 0.75rem;
    color: #9aa4b2;
  }
  select {
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.4rem 0.5rem;
    min-width: 130px;
  }
  .clear {
    background: transparent;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.4rem 0.7rem;
    cursor: pointer;
    font-size: 0.85rem;
  }
  .clear:hover {
    border-color: #3b82f6;
  }
</style>
