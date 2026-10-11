<script>
  let { item } = $props()
</script>

<a class="card" href={`#/title/${encodeURIComponent(item.id)}`}>
  <div class="poster">
    {#if item.poster}
      <img src={item.poster} alt={item.title} loading="lazy" />
    {:else}
      <div class="placeholder">{item.title}</div>
    {/if}
  </div>
  <div class="meta">
    <span class="title">{item.title}</span>
    {#if item.year}<span class="year">{item.year}</span>{/if}
  </div>
</a>

<style>
  .card {
    display: block;
    width: 100%;
    text-decoration: none;
    color: inherit;
  }
  .poster {
    width: 100%;
    aspect-ratio: 2 / 3;
    border-radius: 8px;
    overflow: hidden;
    background: #1b2130;
  }
  .poster img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
  }
  .placeholder {
    display: flex;
    align-items: center;
    justify-content: center;
    height: 100%;
    padding: 0.5rem;
    text-align: center;
    font-size: 0.8rem;
    color: #9aa4b2;
  }
  .meta {
    margin-top: 0.4rem;
    font-size: 0.8rem;
    display: flex;
    justify-content: space-between;
    gap: 0.4rem;
  }
  .title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .year {
    color: #9aa4b2;
  }
</style>
