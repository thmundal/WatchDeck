<script>
  import { embedOffer, closeEmbed } from '../../stores/embed.js'

  let offer = $derived($embedOffer)
  let url = $derived(offer ? offer.play_url || offer.url : '')

  $effect(() => {
    if (!offer) return
    const onKey = (e) => {
      if (e.key === 'Escape') closeEmbed()
    }
    window.addEventListener('keydown', onKey)
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = previous
    }
  })
</script>

{#if offer}
  <div class="overlay">
    <button class="backdrop" aria-label="Close player" onclick={closeEmbed}></button>
    <div class="player">
      <header>
        <span class="name">{offer.provider_name}</span>
        <span class="spacer"></span>
        <a class="ext" href={url} target="_blank" rel="noopener noreferrer">
          Open in new tab ↗
        </a>
        <button class="close" onclick={closeEmbed} title="Close (Esc)" aria-label="Close">✕</button>
      </header>
      <div class="frame">
        <iframe
          src={url}
          title={`Play on ${offer.provider_name}`}
          allow="autoplay; fullscreen; encrypted-media; picture-in-picture; clipboard-write"
          allowfullscreen
        ></iframe>
      </div>
      <p class="fallback">
        Player not loading? <a href={url} target="_blank" rel="noopener noreferrer">
          Open {offer.provider_name} in a new tab</a>.
      </p>
    </div>
  </div>
{/if}

<style>
  .overlay {
    position: fixed;
    inset: 0;
    z-index: 1000;
    display: grid;
    place-items: center;
    padding: 1rem;
  }
  .backdrop {
    position: absolute;
    inset: 0;
    border: 0;
    padding: 0;
    margin: 0;
    background: rgba(0, 0, 0, 0.75);
    cursor: default;
  }
  .player {
    position: relative;
    z-index: 1;
    width: min(1100px, 100%);
    background: #0f1420;
    border: 1px solid #2c3547;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  }
  header {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.6rem 0.9rem;
    border-bottom: 1px solid #2c3547;
  }
  .name {
    font-weight: 600;
  }
  .spacer {
    flex: 1;
  }
  .ext {
    color: #9aa4b2;
    text-decoration: none;
    font-size: 0.85rem;
    white-space: nowrap;
  }
  .ext:hover {
    color: #e8ecf1;
  }
  .close {
    background: transparent;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.25rem 0.5rem;
    cursor: pointer;
  }
  .close:hover {
    border-color: #3b82f6;
  }
  .frame {
    width: 100%;
    aspect-ratio: 16 / 9;
    background: #000;
  }
  .frame iframe {
    width: 100%;
    height: 100%;
    border: 0;
    display: block;
  }
  .fallback {
    margin: 0;
    padding: 0.5rem 0.9rem;
    color: #9aa4b2;
    font-size: 0.8rem;
  }
  .fallback a {
    color: #60a5fa;
  }
</style>
