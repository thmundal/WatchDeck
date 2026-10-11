<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { settings, loadSettings, saveSettings } from '../stores/settings.js'

  let providers = $state([])
  let priority = $state([])
  let selected = $state('')
  let status = $state('')
  let error = $state('')

  let remaining = $derived(
    providers.filter((p) => !priority.includes(p.id)),
  )
  let byId = $derived(Object.fromEntries(providers.map((p) => [p.id, p])))

  async function load(r) {
    error = ''
    try {
      await loadSettings()
      priority = [...$settings.provider_priority]
    } catch {
      priority = []
    }
    try {
      providers = await api.providers(r, true)
    } catch (err) {
      error = 'Could not load providers.'
      console.error(err)
    }
  }

  $effect(() => {
    load($region)
  })

  function add() {
    if (!selected || priority.includes(selected)) return
    priority = [...priority, selected]
    selected = ''
  }

  function remove(id) {
    priority = priority.filter((p) => p !== id)
  }

  function move(index, delta) {
    const next = [...priority]
    const target = index + delta
    if (target < 0 || target >= next.length) return
    ;[next[index], next[target]] = [next[target], next[index]]
    priority = next
  }

  function name(id) {
    return byId[id]?.name || id
  }

  async function save() {
    status = ''
    error = ''
    try {
      await saveSettings({ provider_priority: priority })
      status = 'Saved.'
      setTimeout(() => (status = ''), 2000)
    } catch (err) {
      error = 'Could not save settings.'
      console.error(err)
    }
  }
</script>

<h1>Settings</h1>
<p class="hint">
  Order your services by preference. When you hit <strong>Watch</strong> on a title,
  watchdeck picks the first service in this list that carries it. If none do, it falls
  back to the first available service.
</p>

{#if error}<p class="status error">{error}</p>{/if}

<section>
  <h2>Preferred order</h2>
  {#if priority.length}
    <ol class="list">
      {#each priority as id, i (id)}
        <li class="item">
          <span class="name">{name(id)}</span>
          <span class="actions">
            <button onclick={() => move(i, -1)} disabled={i === 0} title="Move up">↑</button>
            <button onclick={() => move(i, 1)} disabled={i === priority.length - 1} title="Move down">↓</button>
            <button onclick={() => remove(id)} title="Remove">✕</button>
          </span>
        </li>
      {/each}
    </ol>
  {:else}
    <p class="hint">No services ranked yet — watchdeck will just pick the first available service.</p>
  {/if}

  <div class="add">
    <select bind:value={selected}>
      <option value="">Add a service…</option>
      {#each remaining as p (p.id)}
        <option value={p.id}>{p.name}</option>
      {/each}
    </select>
    <button onclick={add} disabled={!selected}>Add</button>
  </div>
</section>

<div class="save">
  <button class="primary" onclick={save}>Save</button>
  {#if status}<span class="status ok">{status}</span>{/if}
</div>

<style>
  h1 {
    font-size: 1.4rem;
    margin: 0 0 0.5rem;
  }
  h2 {
    font-size: 1rem;
    margin: 1.25rem 0 0.75rem;
  }
  .hint {
    color: #9aa4b2;
    font-size: 0.9rem;
    line-height: 1.5;
  }
  .list {
    list-style: none;
    padding: 0;
    margin: 0;
    display: flex;
    flex-direction: column;
    gap: 0.5rem;
  }
  .item {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #1b2130;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.5rem 0.75rem;
  }
  .actions {
    display: flex;
    gap: 0.25rem;
  }
  button {
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.35rem 0.6rem;
    cursor: pointer;
  }
  button:hover:not(:disabled) {
    border-color: #3b82f6;
  }
  button:disabled {
    opacity: 0.4;
    cursor: default;
  }
  .add {
    display: flex;
    gap: 0.5rem;
    margin-top: 0.75rem;
  }
  select {
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.45rem 0.6rem;
    min-width: 220px;
  }
  .save {
    margin-top: 1.5rem;
    display: flex;
    align-items: center;
    gap: 0.75rem;
  }
  .primary {
    background: #2563eb;
    border-color: #2563eb;
    padding: 0.5rem 1.2rem;
  }
  .primary:hover {
    border-color: #3b82f6;
  }
  .status {
    font-size: 0.9rem;
  }
  .ok {
    color: #4ade80;
  }
  .error {
    color: #f87171;
  }
</style>
