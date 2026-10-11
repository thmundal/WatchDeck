<script>
  import { onMount } from 'svelte'
  import RegionPicker from './lib/components/RegionPicker.svelte'
  import Home from './routes/Home.svelte'
  import Search from './routes/Search.svelte'
  import Settings from './routes/Settings.svelte'
  import Title from './routes/Title.svelte'
  import Watchlist from './routes/Watchlist.svelte'
  import { refreshWatchlist } from './stores/watchlist.js'
  import { loadSettings } from './stores/settings.js'

  function parseHash() {
    const raw = window.location.hash.replace(/^#/, '')
    const [pathPart, queryPart] = raw.split('?')
    const segments = pathPart.split('/').filter(Boolean)
    const params = new URLSearchParams(queryPart || '')
    return { segments, params }
  }

  let route = $state(parseHash())

  onMount(() => {
    const onHash = () => (route = parseHash())
    window.addEventListener('hashchange', onHash)
    refreshWatchlist().catch(() => {})
    loadSettings().catch(() => {})
    return () => window.removeEventListener('hashchange', onHash)
  })

  let page = $derived(route.segments[0] || 'home')

  function goSearch(query) {
    window.location.hash = `#/search?q=${encodeURIComponent(query)}`
  }
</script>

<div class="app">
  <header>
    <a class="brand" href="#/">watchdeck</a>
    <nav>
      <a href="#/" class:active={page === 'home'}>Home</a>
      <a href="#/watchlist" class:active={page === 'watchlist'}>Watchlist</a>
      <a href="#/settings" class:active={page === 'settings'}>Settings</a>
    </nav>
    <div class="spacer"></div>
    <RegionPicker />
  </header>

  <main>
    {#if page === 'search'}
      <Search
        query={route.params.get('q') || ''}
        onSearch={goSearch}
      />
    {:else if page === 'title' && route.segments[1]}
      {#key route.segments[1]}
        <Title id={decodeURIComponent(route.segments[1])} />
      {/key}
    {:else if page === 'watchlist'}
      <Watchlist />
    {:else if page === 'settings'}
      <Settings />
    {:else}
      <Home />
    {/if}
  </main>
</div>

<style>
  .app {
    max-width: 1100px;
    margin: 0 auto;
    padding: 1rem 1.25rem 3rem;
  }
  header {
    display: flex;
    align-items: center;
    gap: 1rem;
    padding-bottom: 1rem;
    border-bottom: 1px solid #2c3547;
    margin-bottom: 1rem;
  }
  .brand {
    font-weight: 700;
    font-size: 1.1rem;
    color: #e8ecf1;
    text-decoration: none;
  }
  nav {
    display: flex;
    gap: 0.75rem;
  }
  nav a {
    color: #9aa4b2;
    text-decoration: none;
    font-size: 0.9rem;
    padding: 0.2rem 0;
  }
  nav a.active {
    color: #e8ecf1;
    border-bottom: 2px solid #3b82f6;
  }
  .spacer {
    flex: 1;
  }
</style>
