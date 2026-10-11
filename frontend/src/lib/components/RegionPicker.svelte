<script>
  import { onMount } from 'svelte'
  import { api } from '../../api.js'
  import { region } from '../../stores/region.js'

  let regions = $state([])

  onMount(async () => {
    try {
      regions = await api.regions()
    } catch (err) {
      console.error('Failed to load regions', err)
    }
  })
</script>

<label class="region">
  <span>Region</span>
  <select bind:value={$region}>
    {#each regions as r (r.code)}
      <option value={r.code}>{r.name}</option>
    {/each}
  </select>
</label>

<style>
  .region {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    font-size: 0.85rem;
    color: #9aa4b2;
  }
  select {
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.3rem 0.5rem;
  }
</style>
