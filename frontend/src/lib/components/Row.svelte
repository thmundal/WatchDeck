<script>
  import PosterCard from './PosterCard.svelte'

  let { title, items = [] } = $props()
</script>

{#if items.length}
  <section class="row">
    <h2>{title}</h2>
    <div class="grid">
      {#each items as item (item.id)}
        <PosterCard {item} />
      {/each}
    </div>
  </section>
{/if}

<style>
  .row {
    margin: 1.5rem 0;
  }
  h2 {
    font-size: 1.1rem;
    margin: 0 0 0.75rem;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 1rem;
  }
</style>
