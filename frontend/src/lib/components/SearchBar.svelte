<script>
  let { value = '', placeholder = 'Search movies and shows…', onsubmit } = $props()

  let text = $state(value)

  $effect(() => {
    text = value
  })

  function submit(event) {
    event.preventDefault()
    if (onsubmit) onsubmit(text.trim())
  }
</script>

<form class="search" onsubmit={submit}>
  <input
    type="text"
    bind:value={text}
    {placeholder}
    aria-label="Search"
  />
  <button type="submit">Search</button>
</form>

<style>
  .search {
    display: flex;
    gap: 0.5rem;
  }
  input {
    flex: 1;
    background: #1b2130;
    color: #e8ecf1;
    border: 1px solid #2c3547;
    border-radius: 6px;
    padding: 0.5rem 0.7rem;
    font-size: 0.95rem;
  }
  button {
    background: #3b82f6;
    color: white;
    border: none;
    border-radius: 6px;
    padding: 0.5rem 0.9rem;
    cursor: pointer;
    font-size: 0.95rem;
  }
  button:hover {
    background: #2f6fd0;
  }
</style>
