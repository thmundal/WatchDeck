<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import Row from '../lib/components/Row.svelte'

  let titles = $state([])
  let loading = $state(false)
  let error = $state('')

  async function load(r) {
    loading = true
    error = ''
    try {
      titles = await api.rows(r)
    } catch (err) {
      error = 'Could not load titles.'
      console.error(err)
    } finally {
      loading = false
    }
  }

  $effect(() => {
    load($region)
  })
</script>

{#if loading}
  <p class="status">Loading…</p>
{:else if error}
  <p class="status error">{error}</p>
{:else}
  <Row title="Trending in your region" items={titles} />
  {#if !titles.length}
    <p class="status">No titles found for this region.</p>
  {/if}
{/if}

<style>
  .status {
    color: #9aa4b2;
  }
  .error {
    color: #f87171;
  }
</style>
