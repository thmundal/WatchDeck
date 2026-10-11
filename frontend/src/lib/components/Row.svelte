<script>
  import PosterCard from './PosterCard.svelte'

  let { title, items = [] } = $props()
</script>

{#if items.length}
  <section class="row">
    <h2>{title}</h2>
    <div class="scroll">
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
  .scroll {
    display: flex;
    gap: 0.9rem;
    overflow-x: auto;
    padding-bottom: 0.5rem;
  }
  .scroll :global(.card) {
    flex: 0 0 130px;
    width: 130px;
  }
</style>
