<script>
  let { providers = [], selected = null, open = false, onSelect, onClose } = $props()

  let query = $state('')
  let searchEl = $state(null)

  let filtered = $derived(
    providers.filter((p) => p.name.toLowerCase().includes(query.trim().toLowerCase())),
  )

  $effect(() => {
    if (!open) return
    query = ''
    const onKey = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKey)
    const previous = document.body.style.overflow
    document.body.style.overflow = 'hidden'
    return () => {
      window.removeEventListener('keydown', onKey)
      document.body.style.overflow = previous
    }
  })

  $effect(() => {
    if (open && searchEl) searchEl.focus()
  })
</script>

{#if open}
  <div class="overlay">
    <button class="backdrop" aria-label="Close" onclick={onClose}></button>
    <div class="dialog" role="dialog" aria-modal="true" aria-label="Choose a service">
      <header>
        <h3>Play episodes on</h3>
        <button class="close" onclick={onClose} title="Close (Esc)" aria-label="Close">✕</button>
      </header>

      <div class="search-wrap">
        <span class="icon" aria-hidden="true">⌕</span>
        <input
          bind:this={searchEl}
          class="search"
          type="search"
          placeholder="Search services…"
          bind:value={query}
          onkeydown={(e) => {
            if (e.key === 'Enter' && filtered.length) onSelect(filtered[0].id)
          }}
        />
      </div>

      <ul class="list">
        {#if !query.trim() && selected !== null}
          <li>
            <button class="item" onclick={() => onSelect(null)}>
              <span class="name">Automatic</span>
              <span class="sub">Use your priority order</span>
            </button>
          </li>
        {/if}
        {#each filtered as p (p.id)}
          <li>
            <button
              class="item"
              class:active={selected === p.id}
              onclick={() => onSelect(p.id)}
            >
              <span class="name">{p.name}</span>
            </button>
          </li>
        {:else}
          <li class="empty">No services match.</li>
        {/each}
      </ul>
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
  .dialog {
    position: relative;
    z-index: 1;
    width: min(420px, 100%);
    max-height: min(560px, 90vh);
    display: flex;
    flex-direction: column;
    background: #0f1420;
    border: 1px solid #2c3547;
    border-radius: 10px;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
  }
  header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    padding: 0.75rem 0.9rem;
    border-bottom: 1px solid #2c3547;
  }
  h3 {
    margin: 0;
    font-size: 1rem;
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
  .search-wrap {
    position: relative;
    padding: 0.6rem 0.9rem 0.3rem;
  }
  .search-wrap .icon {
    position: absolute;
    left: 1.4rem;
    top: 50%;
    transform: translateY(-35%);
    color: #6b7280;
    pointer-events: none;
  }
  .search {
    width: 100%;
    box-sizing: border-box;
    background: #1a2032;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.5rem 0.75rem 0.5rem 2rem;
    font: inherit;
  }
  .search:focus-visible {
    outline: 2px solid #3b82f6;
    outline-offset: 1px;
    border-color: #3b82f6;
  }
  .list {
    list-style: none;
    margin: 0;
    padding: 0.4rem 0.5rem 0.6rem;
    overflow-y: auto;
  }
  .item {
    width: 100%;
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 0.75rem;
    text-align: left;
    background: transparent;
    color: #e8ecf1;
    border: 0;
    border-radius: 6px;
    padding: 0.55rem 0.6rem;
    cursor: pointer;
    font: inherit;
  }
  .item:hover {
    background: #171b28;
  }
  .item.active {
    background: #1e2a44;
    box-shadow: inset 0 0 0 1px #3b82f6;
  }
  .name {
    font-weight: 600;
  }
  .sub {
    color: #9aa4b2;
    font-size: 0.8rem;
    white-space: nowrap;
  }
  .empty {
    color: #9aa4b2;
    padding: 0.75rem 0.6rem;
    font-size: 0.9rem;
  }
</style>
