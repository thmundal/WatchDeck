<script>
  import { openEmbed } from '../../stores/embed.js'

  const MONETIZATION_LABELS = {
    FLATRATE: 'Stream',
    FREE: 'Free',
    ADS: 'With ads',
    RENT: 'Rent',
    BUY: 'Buy',
    CUSTOM: 'Custom',
  }

  let { offers = [] } = $props()

  let grouped = $derived.by(() => {
    const groups = {}
    for (const offer of offers) {
      const key = offer.monetization || 'OTHER'
      ;(groups[key] ||= []).push(offer)
    }
    const order = ['FLATRATE', 'FREE', 'ADS', 'RENT', 'BUY']
    return order
      .filter((k) => groups[k])
      .map((k) => [k, groups[k]])
      .concat(Object.entries(groups).filter(([k]) => !order.includes(k)))
  })

  // Custom services (fetch_rank gap) are grouped separately with a distinctive colour.
  function label(key) {
    return (
      MONETIZATION_LABELS[key] ||
      key.replace(/[_-]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
    )
  }

  function isCustom(key) {
    return !(key in MONETIZATION_LABELS)
  }

  function price(offer) {
    if (offer.price == null) return ''
    const currency = offer.currency ? `${offer.currency} ` : ''
    return `${currency}${offer.price}`
  }
</script>

{#if offers.length}
  {#each grouped as [monetization, list]}
    <div class="group" class:custom={isCustom(monetization)}>
      <span class="label">{label(monetization)}</span>
      <div class="buttons">
        {#each list as offer, i (offer.provider + i)}
          {#if offer.embed}
            <button
              class="offer embed"
              onclick={() => openEmbed(offer)}
              title={`Play ${offer.provider_name} here`}
            >
              <span class="mark" aria-hidden="true">▶</span>
              <span class="provider">{offer.provider_name}</span>
              {#if price(offer)}<span class="price">{price(offer)}</span>{/if}
              {#if offer.quality}<span class="quality">{offer.quality.replace('_', '')}</span>{/if}
            </button>
          {:else}
            <a class="offer" href={offer.url}>
              <span class="provider">{offer.provider_name}</span>
              {#if price(offer)}<span class="price">{price(offer)}</span>{/if}
              {#if offer.quality}<span class="quality">{offer.quality.replace('_', '')}</span>{/if}
            </a>
          {/if}
        {/each}
      </div>
    </div>
  {/each}
{:else}
  <p class="empty">Not available to stream in this region.</p>
{/if}

<style>
  .group {
    margin-bottom: 1rem;
  }
  .label {
    display: block;
    font-size: 0.75rem;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    color: #9aa4b2;
    margin-bottom: 0.4rem;
  }
  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 0.5rem;
  }
  .offer {
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: #1b2130;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.45rem 0.75rem;
    color: #e8ecf1;
    text-decoration: none;
    font-size: 0.9rem;
  }
  .offer:hover {
    border-color: #3b82f6;
  }
  .offer.embed {
    cursor: pointer;
    font: inherit;
  }
  .offer.embed .mark {
    font-size: 0.7rem;
    color: #93c5fd;
  }
  .offer.embed:hover {
    border-color: #60a5fa;
  }
  .group.custom .label {
    color: #c4b5fd;
  }
  .group.custom .offer {
    background: #1e1b33;
    border-color: #4c3f7a;
    border-style: dashed;
  }
  .group.custom .offer:hover {
    border-color: #8b5cf6;
  }
  .price,
  .quality {
    color: #9aa4b2;
    font-size: 0.8rem;
  }
  .empty {
    color: #9aa4b2;
  }
</style>
