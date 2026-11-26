<script>
  import { api } from '../api.js'
  import { region } from '../stores/region.js'
  import { settings, loadSettings, saveSettings } from '../stores/settings.js'

  let providers = $state([])
  let priority = $state([])
  let selected = $state('')
  let status = $state('')
  let error = $state('')

  let services = $state([])
  let servicesLoading = $state(true)
  let editing = $state(null)
  let formError = $state('')

  let blank = {
    id: '',
    name: '',
    search_url: '',
    query: '{title}',
    region: '',
    monetization: 'CUSTOM',
    quality: '',
    homepage: '',
  }
  let form = $state({ ...blank })

  // Kept as constants: braces in a plain attribute value are parsed as
  // expressions by Svelte, not as literal text.
  const EXAMPLE_SEARCH_URL = 'https://example.tv/search?q={query}'
  const QUERY_SHAPES = [
    { value: '{title}', label: 'Title only' },
    { value: '{title} {year}', label: 'Title + year' },
    { value: '{title} ({year})', label: 'Title (year)' },
  ]

  function slugify(text) {
    return (text || '')
      .toLowerCase()
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .slice(0, 40)
  }

  function startNew() {
    error = ''
    formError = ''
    editing = null
    form = { ...blank }
  }

  function startEdit(service) {
    error = ''
    formError = ''
    editing = service.id
    form = {
      id: service.id,
      name: service.name,
      search_url: service.search_url,
      query: service.query || '{title}',
      region: service.region || '',
      monetization: service.monetization || 'CUSTOM',
      quality: service.quality || '',
      homepage: service.homepage || '',
    }
  }

  async function loadServices() {
    servicesLoading = true
    try {
      services = await api.customServices()
    } catch (err) {
      formError = 'Could not load custom services.'
      console.error(err)
    } finally {
      servicesLoading = false
    }
  }

  async function saveService() {
    formError = ''
    if (!form.id) {
      form.id = slugify(form.name)
      if (!form.id) {
        formError = 'Name is required, so an id can be derived from it.'
        return
      }
    }
    const payload = {
      id: form.id,
      name: form.name,
      search_url: form.search_url,
      query: form.query || '{title}',
      region: form.region || null,
      monetization: form.monetization || 'CUSTOM',
      quality: form.quality || null,
      homepage: form.homepage || null,
    }
    try {
      if (editing) {
        await api.updateCustomService(editing, payload)
      } else {
        await api.createCustomService(payload)
      }
      startNew()
      await loadServices()
    } catch (err) {
      formError = 'Could not save the service. Check the fields and try again.'
      console.error(err)
    }
  }

  async function removeService(id) {
    formError = ''
    try {
      await api.deleteCustomService(id)
      if (editing === id) startNew()
      await loadServices()
    } catch (err) {
      formError = 'Could not delete the service.'
      console.error(err)
    }
  }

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

  $effect(() => {
    loadServices()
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
    const inList = providers.find((p) => p.id === id)
    if (inList) return inList.name
    const custom = services.find((s) => s.id === id)
    return custom ? custom.name : id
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
      {#each providers.filter((p) => !priority.includes(p.id)) as p (p.id)}
        <option value={p.id}>{p.name}</option>
      {/each}
    </select>
    <button onclick={add} disabled={!selected}>Add</button>
  </div>
</section>

<section class="custom">
  <h2>Custom services</h2>
  <p class="hint">
    Services JustWatch doesn't know about. watchdeck can't confirm they carry a
    title, so it offers a <strong>search link</strong> instead. Each plugin is its
    own folder named after the service id, held in <code>backend/plugins/</code>
    for a source checkout, in the app's data folder for the Windows installer,
    or in the folder set by <code>PLUGINS_DIR</code>. A folder holds a
    <code>service.json</code>; a Python plugin can also define a
    <strong>collection</strong>: one search that fans out to several providers.
    Those show their members here and are edited in their <code>.py</code> file.
  </p>

  {#if servicesLoading}
    <p class="status">Loading…</p>
  {:else}
    {#if services.length}
      <ol class="list">
        {#each services as service (service.id)}
          <li class="item">
            <div class="detail">
              <span class="name">{service.name}</span>
              <span class="meta">
                <code>{service.id}</code>
                {#if service.region}<span class="tag">{service.region}</span>{/if}
                <span class="tag">{service.monetization || 'CUSTOM'}</span>
                {#if service.source === 'python'}<span class="tag code">code</span>{/if}
              </span>
              <span class="url">{service.search_url}</span>
              {#if service.members?.length}
                <ul class="members">
                  {#each service.members as member (member.id)}
                    <li>
                      <span class="name">{member.name}</span>
                      <code>{member.id}</code>
                    </li>
                  {/each}
                </ul>
                <span class="hint small">
                  A collection: one search, {service.members.length} providers. Each member
                  ranks on its own in Preferred order.
                </span>
              {:else if service.source === 'python'}
                <span class="hint small">Defined in <code>{service.id}.py</code>. Edit that file to change it.</span>
              {/if}
            </div>
            <span class="actions">
              <button
                onclick={() => startEdit(service)}
                disabled={service.source === 'python'}
                title="Edit">✎</button>
              <button
                onclick={() => removeService(service.id)}
                disabled={service.source === 'python'}
                title="Remove">✕</button>
            </span>
          </li>
        {/each}
      </ol>
    {:else}
      <p class="hint">No custom services yet.</p>
    {/if}

    <div class="form">
      <h3>{editing ? `Edit ${editing}` : 'Add a service'}</h3>
      {#if formError}<p class="status error">{formError}</p>{/if}

      <div class="grid">
        <label>
          <span>Name</span>
          <input
            type="text"
            bind:value={form.name}
            oninput={(e) => {
              if (!editing) form.id = slugify(e.currentTarget.value)
            }}
            placeholder="Example TV"
          />
        </label>

        <label>
          <span>Id <em>(immutable)</em></span>
          <input
            type="text"
            bind:value={form.id}
            disabled={!!editing}
            placeholder="example-tv"
          />
        </label>

        <label class="wide">
          <span>Search URL <em>(include the &#123;query&#125; placeholder)</em></span>
          <input
            type="text"
            bind:value={form.search_url}
            placeholder={EXAMPLE_SEARCH_URL}
          />
        </label>

        <label>
          <span>Query shape</span>
          <select bind:value={form.query}>
            {#each QUERY_SHAPES as shape (shape.value)}
              <option value={shape.value}>{shape.label}</option>
            {/each}
          </select>
        </label>

        <label>
          <span>Region <em>(blank = all)</em></span>
          <input type="text" bind:value={form.region} placeholder="NO" maxlength="2" />
        </label>

        <label>
          <span>Group label</span>
          <input
            type="text"
            bind:value={form.monetization}
            placeholder="CUSTOM"
          />
        </label>

        <label>
          <span>Quality <em>(optional)</em></span>
          <input type="text" bind:value={form.quality} placeholder="HD" />
        </label>

        <label>
          <span>Homepage <em>(optional)</em></span>
          <input type="text" bind:value={form.homepage} placeholder="https://example.tv" />
        </label>
      </div>

      <div class="form-actions">
        <button class="primary" onclick={saveService}>
          {editing ? 'Save changes' : 'Add service'}
        </button>
        {#if editing}
          <button onclick={startNew}>Cancel</button>
        {/if}
      </div>
    </div>
  {/if}
</section>

<div class="save">
  <button class="primary" onclick={save}>Save order</button>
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
  .custom {
    border-top: 1px solid #2c3547;
    padding-top: 1rem;
  }
  .custom h2 {
    margin-top: 0;
  }
  .custom .item {
    align-items: flex-start;
  }
  .detail {
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
    min-width: 0;
  }
  .meta {
    display: flex;
    gap: 0.4rem;
    align-items: center;
    font-size: 0.8rem;
    color: #6b7280;
  }
  .tag {
    background: #1b2130;
    border: 1px solid #2c3547;
    border-radius: 4px;
    padding: 0.05rem 0.35rem;
    font-size: 0.7rem;
    color: #9aa4b2;
  }
  .tag.code {
    color: #c4b5fd;
    border-color: #4c3f7a;
  }
  .small {
    font-size: 0.75rem;
  }
  .url {
    font-size: 0.8rem;
    color: #9aa4b2;
    word-break: break-all;
  }
  .members {
    list-style: none;
    margin: 0.35rem 0 0;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 0.2rem;
  }
  .members li {
    display: flex;
    align-items: center;
    gap: 0.4rem;
    font-size: 0.8rem;
    padding-left: 0.6rem;
    border-left: 2px solid #2c3547;
  }
  .members .name {
    color: #c4b5fd;
  }
  .members code {
    color: #6b7280;
  }
  .form {
    margin-top: 1rem;
    background: #161a26;
    border: 1px solid #2c3547;
    border-radius: 8px;
    padding: 0.9rem;
  }
  .form h3 {
    margin: 0 0 0.75rem;
    font-size: 0.95rem;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 0.75rem;
  }
  .grid label {
    display: flex;
    flex-direction: column;
    gap: 0.25rem;
    font-size: 0.75rem;
    color: #9aa4b2;
  }
  .grid label em {
    font-style: normal;
    opacity: 0.75;
  }
  .grid input,
  .grid select {
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.4rem 0.5rem;
    font-size: 0.9rem;
  }
  .grid input:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
  .grid .wide {
    grid-column: 1 / -1;
  }
  .form-actions {
    display: flex;
    gap: 0.5rem;
    margin-top: 0.9rem;
  }
  code {
    font-size: 0.8rem;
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
