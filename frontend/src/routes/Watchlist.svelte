<script>
  import { onMount } from 'svelte'
  import { watchlist, refreshWatchlist, removeFromWatchlist } from '../stores/watchlist.js'

  onMount(refreshWatchlist)
</script>

<h1>Watchlist</h1>

{#if !$watchlist.length}
  <p class="status">Your watchlist is empty.</p>
{:else}
  <div class="grid">
    {#each $watchlist as item (item.title_id)}
      <div class="entry">
        <a href={`#/title/${encodeURIComponent(item.title_id)}`}>
          {#if item.poster}
            <img src={item.poster} alt={item.title} />
          {:else}
            <div class="placeholder">{item.title}</div>
          {/if}
          <span class="title">{item.title}</span>
        </a>
        <button onclick={() => removeFromWatchlist(item.title_id)}>Remove</button>
      </div>
    {/each}
  </div>
{/if}

<style>
  h1 {
    font-size: 1.4rem;
  }
  .status {
    color: #9aa4b2;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 1rem;
  }
  .entry a {
    display: block;
    color: inherit;
    text-decoration: none;
  }
  .entry img,
  .entry .placeholder {
    width: 100%;
    aspect-ratio: 2 / 3;
    object-fit: cover;
    border-radius: 8px;
    background: #1b2130;
  }
  .entry .placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    padding: 0.5rem;
    text-align: center;
    color: #9aa4b2;
    font-size: 0.85rem;
  }
  .title {
    display: block;
    margin: 0.4rem 0;
    font-size: 0.85rem;
  }
  button {
    background: transparent;
    color: #f87171;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.3rem 0.6rem;
    cursor: pointer;
    font-size: 0.8rem;
  }
</style>
