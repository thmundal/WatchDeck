# Extending watchdeck

Recipes for the things you are most likely to want to change. Each one is the
full set of places that need touching — the app is thin, so a feature is usually
2 backend files, 2 frontend files, and a test.

---

## 1. Add a new streaming service

Two cases, depending on whether JustWatch knows the service.

### If JustWatch knows it (most services)

The provider registry is a static tuple, so this is mostly a declaration.

**Step 1 — find its JustWatch identity.**

```bash
curl -s "http://127.0.0.1:8420/api/providers?region=NO&all=true" | \
  python3 -m json.tool | grep -A2 -i "<service name>"
```

You need the `technical_name` (e.g. `skyshowtime`, `amazonprimevideo`). The
`short_code` (`nfx`, `dnp`) is JustWatch's internal filter code — you want the
technical name.

**Step 2 — register it** in `backend/app/providers/registry.py`:

```python
ProviderAdapter(
    id="skyshowtime",              # our public id; used by the API and filters
    name="SkyShowtime",            # display name in the UI
    jw_names=("skyshowtime",),     # technical_name(s) as they appear on offers
    homepage="https://www.skyshowtime.com",
),
```

Multiple `jw_names` are for aliases — Prime Video, for instance, is known to
JustWatch as both `amazonprimevideo` and `amazon`:

```python
jw_names=("amazonprimevideo", "amazon"),
```

**Step 3 — nothing else.** Registration alone gives you:

- it in `/api/providers`
- it in the FilterBar service dropdown
- it as a `provider=` filter for `/api/browse`, `/api/search`, `/api/rows`
- a row on the home page (`On <Service>`)
- it in the Settings priority picker
- offer picking, because `_priority_matches()` resolves through the registry

**Step 4 — check its deep links.** Browse to something on that service, click
Watch, and see where you land. If JustWatch gives you a landing/detail page
rather than the player, add a rewrite to `backend/app/deeplinks.py`:

```python
_SKYPATTERN = re.compile(
    r"^(?P<base>https?://[^/]*example\.com)/(?:watch/)?(?P<id>[\w-]+)",
    re.IGNORECASE,
)
```

…and hook it into `play_url()`:

```python
if provider == "example":
    m = _SKYPATTERN.match(url)
    if m:
        return f"{m.group('base')}/play/{m.group('id')}"
```

**Optional — known but not yet supported:** use `reserved=True`. The adapter is
still resolvable by id (so priority entries keep working) but `all_providers()`
hides it from the UI. `youtubetv` is set up this way.

**A caveat on `icon`:** `ProviderAdapter.icon` exists but is unused — icons come
from JustWatch's provider packages. If you wire it up, you will also need to add
an icon field to the `Provider` model and render it in `FilterBar.svelte`.

### If JustWatch does *not* know it

Registering in the registry does nothing here: `provider_map()`
(`service.py`) only emits a provider when JustWatch returns a matching
`technical_name`, and every title and offer comes from JustWatch alone. So a
service JustWatch has never heard of needs the **custom services** mechanism
instead — see the next section.

---

## 1b. Custom services (not on JustWatch)

For services JustWatch doesn't index, watchdeck synthesises a **search link**
rather than claimed availability, because it has no data to say the service
carries the title. Each plugin is its own folder, named after the service **id**,
in the plugins directory; the format is documented in
`backend/plugins/README.md`.

```
plugins/
├── example-tv/          <- id "example-tv"
│   └── service.json     <- JSON definition (editable in Settings)
└── example-library/     <- id "example-library"
    └── service.py        <- Python entry script (read-only in Settings)
```

The directory is configurable: set `plugins_dir` (env `PLUGINS_DIR`) in `.env` to
keep your plugins elsewhere — for example a separate, private git repository —
while the repo ships the tracked `README.md` and `*.example` files. Defaults to
`backend/plugins/` when unset. One folder can hold both a `service.json` and a
script that only adds a `get_url` hook.

```jsonc
{
  "id": "example-tv",
  "name": "Example TV",
  "search_url": "https://example.tv/search?q={query}",
  "query": "{title} {year}",
  "region": null,
  "monetization": "CUSTOM",
  "quality": null,
  "homepage": "https://example.tv"
}
```

Key fields:

- `id` — slug and folder name. Optional in the JSON (the folder name wins).
  **Immutable after creation**, because `provider_priority` refers to it.
- `search_url` — must contain `{query}`, must be http(s).
- `query` — placeholders `{title}` and `{year}`; extra whitespace collapses.
- `monetization` — sets both the ranking and the section heading. Anything that
  isn't `FLATRATE`/`FREE`/`ADS`/`RENT`/`BUY` ranks **last**, so custom services
  never hijack the main Watch button unless prioritised, and the value is used as
  the group label (`"Library"` → a **Library** heading).

**Two ways to add them.** Either drop a folder with a `service.json` into the
plugins directory, or use **Settings → Custom services** in the browser, which
reads and writes the same files. Both are picked up live — no restart, no cache
clear (the merge happens after the JustWatch cache read in `service.offers()`).

**Endpoints:** `GET`/`POST /api/custom-services`, `PUT`/`DELETE
/api/custom-services/{id}`. Validation rejects a `search_url` without `{query}`,
non-http(s) URLs, unknown placeholders, non-slug ids, and ids colliding with the
built-in registry.

To extend, see `backend/app/custom_services.py`:
- `validate()` — the rules above
- `offers(title, region)` — builds the `Offer`s
- `providers(region)` — exposes them to the Settings priority list
- `load()` — reads/validates every plugin folder, skipping bad ones with a warning

**Python hooks.** When a template can't produce the right link, add a `.py`
script to the plugin folder (any name; a leading `_` or `.` marks a helper that is
ignored). It can define:

- `get_url(title, region, default_url, service, response)`, which returns the final URL, or `None` to keep the template. It can also take `query` (the searched text, e.g. `The Matrix 1999`) and `search_url` as keyword arguments, so it can filter the service's hits by title and year.
- `FETCH = "json"` or `"text"`, which makes watchdeck request the search URL and pass the body to `get_url` as `response` (`None` if the request failed). Responses are cached, with `FETCH_TTL` as an optional override.
- `SERVICE = {...}`, which defines the service in code and makes it read-only in the UI.

Hooks also run per episode for shows, with `season`, `episode` and `episode_title` as keyword arguments. A hook that resolves a URL beats an unprioritised default; priority still comes first. A failing hook falls back to the template instead of breaking the page. See
`backend/plugins/example-hook/service.py.example` for a worked example.

**Collections.** A plugin can define several providers that share one search API,
instead of copying the script per service. Define `MEMBERS` (a list of
`{"id", "name", ...}` dicts) in the script; watchdeck fetches once and calls
`get_url` once per member, passing that member's dict as the `member` keyword.
Each member becomes its own `Offer` and its own entry in Settings → Preferred
order (by member `id`), while all members inherit the service's `monetization`
so they share one group heading. The collection itself is not a provider. Member
ids are validated as unique slugs that don't shadow a built-in provider.
Collections are Python-only, so they are read-only in the UI. See
`backend/plugins/example-collection/service.py.example`.

**Embedded players.** Set `EMBED = True` in a plugin (or `"embed": True` in
`SERVICE`, or a member's own `"embed"` key) when the service's offers are embed
URLs. Such offers open in a player overlay on the title page instead of
navigating away — see `Offer.embed` in `models.py`, the `openEmbed` store and
`EmbedPlayer.svelte` on the frontend. The overlay has an open-in-new-tab
fallback for services that refuse to be framed.

Note that custom services are deliberately **not** added to `provider_map()` /
`providers()`, so they don't appear in the FilterBar service filter — JustWatch
can't filter by a provider it knows nothing about.

---

## 2. Add a new data source

Implement the `DataSource` ABC and wire it into `service.py`.

`backend/app/datasources/mysource.py`:

```python
from app.datasources.base import DataSource, Filters
from app.models import Offer, Provider, Region, Title


class MySource(DataSource):
    name = "mysource"

    def search(self, query, region, language="en", count=10, filters=None, offset=0):
        ...

    def popular(self, region, language="en", count=20, filters=None, offset=0):
        ...

    def details(self, title_id, region, language="en"):
        ...

    def offers(self, title_id, region, language="en"):
        ...

    def providers(self, region, language="en"):
        ...

    def regions(self, language="en"):
        ...
```

Then in `service.py`:

```python
mysource = MySource()
```

and use it. `TMDBSource` is the reference example, including the idiomatic way
to make a source optional — an `available` property gated on a missing API key,
with every method returning empty rather than raising. Note that TMDB's
`details()` and `offers()` are honest stubs returning `None`/`[]`; if your
source can't do something, stub it and let JustWatch keep handling it.

Note the fallback chain already used for regions:

```python
def regions() -> list[Region]:
    if tmdb.available:
        return [r.model_dump() for r in tmdb.regions()]
    return [r.model_dump() for r in justwatch.regions()]
```

---

## 3. Add a new API endpoint

Three files plus a test.

**Model** — `backend/app/models.py`:

```python
class Thing(BaseModel):
    id: str
    label: str
    count: int | None = None
```

**Service function** — `backend/app/service.py`. Add caching the way everything
else does, keyed on the region so regions never bleed:

```python
def things(title_id: str, region: str) -> list[Thing]:
    key = cache_key("things", region, id=title_id)
    cached = cache_get(key)
    if cached is None:
        cached = [t.model_dump() for t in mysource.things(title_id, region)]
        cache_set(key, cached)
    return [Thing(**t) for t in cached]
```

**Router** — new `backend/app/routers/things.py`, or extend an existing one:

```python
from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Thing

router = APIRouter(prefix="/api", tags=["things"])


@router.get("/titles/{title_id}/things", response_model=list[Thing])
def things(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> list[Thing]:
    return service.things(title_id, region)
```

**Register it** — `backend/app/main.py`, in the `for module in (...)` tuple inside
`create_app()`. Forgetting this is the single most common "my endpoint 404s"
cause; the router is fine, it just was never included.

**Frontend** — `frontend/src/api.js`:

```js
things: (id, region) =>
  request(`/titles/${encodeURIComponent(id)}/things${qs({ region })}`),
```

**Test** — `backend/tests/test_api.py`. Follow the fixture pattern: patch
`service.your_function`, then assert on the JSON shape.

```python
def test_things(client, monkeypatch):
    monkeypatch.setattr(service, "things", lambda tid, region: [Thing(id="x", label="X")])
    assert client.get("/api/titles/tm10/things").json()[0]["label"] == "X"
```

Use `response_model=` on the decorator. It doubles as documentation and it
catches runtime type mismatches that would otherwise reach the browser.

---

## 4. Add a frontend route

**Create** `frontend/src/routes/Foo.svelte`, following the shape of the existing
routes: `$state` for data, a `$effect` that refetches when `$region` or
`$filters` change, `api.js` for transport.

**Wire it** in `frontend/src/App.svelte` — import, add a branch, and add a nav
link:

```svelte
{:else if page === 'foo'}
  <Foo />
```

```svelte
<a href="#/foo" class:active={page === 'foo'}>Foo</a>
```

Parameters come off the parsed hash. `route.segments[1]` is the path segment
(see how `Title` receives its `id`), and `route.params` holds the query string.
Wrap parameterised routes in `{#key}` so changing the parameter actually
re-creates the component:

```svelte
{:else if page === 'title' && route.segments[1]}
  {#key route.segments[1]}
    <Title id={decodeURIComponent(route.segments[1])} />
  {/key}
```

There is no router package and no server-side routing. Hash links like
`#/title/xyz` are built by hand — see `PosterCard.svelte` and `Watchlist.svelte`
for the pattern.

---

## 5. Add a filter

Filters travel through four layers. Add to all of them.

**Store** — `frontend/src/stores/filters.js`:

```js
export const EMPTY_FILTERS = { type: '', provider: '', genre: '', q: '', mine: '' }
```

and include it in `activeFilterCount()`:

```js
return [f.type, f.provider, f.genre, f.q, f.mine].filter(Boolean).length
```

**Filters object** — `backend/app/datasources/base.py`:

```python
@dataclass(frozen=True)
class Filters:
    object_type: str | None = None
    provider: str | None = None
    genre: str | None = None
    mine: str | None = None      # new
```

**Router query param** — `backend/app/routers/browse.py` (and `rows.py` /
`search.py` if it should apply there too):

```python
mine: str | None = Query(default=None, description="Description"),
```

**Resolution** — `backend/app/service.py` `resolve_filters()`:

```python
mine_short = MINE.get(mine) if mine else None
if not (obj or short or selected_genre or mine_short):
    return None
return Filters(object_type=obj, provider=short, genre=selected_genre, mine=mine_short)
```

**Control** — add a `<label><select>` to `FilterBar.svelte`, mirroring the
existing ones:

```svelte
<label>
  <span>Mine</span>
  <select value={$filters.mine} onchange={(e) => filters.set('mine', e.currentTarget.value)}>
    <option value="">All</option>
    {#each options as o (o.value)}
      <option value={o.value}>{o.label}</option>
    {/each}
  </select>
</label>
```

The store's `set(key, value)` helper makes the two-way wiring free. Store raw
values (empty string = unset) and translate to backend codes in
`resolve_filters()`, exactly as `provider` → `short_code` already works.

---

## 6. Add a genre

`backend/app/genres_data.py` is a `code → name` dict using JustWatch's short
codes:

```python
GENRES = {
    ...
    "act": "Action",
    "cmy": "Comedy",
}
```

`/api/genres` reads it directly, and `FilterBar.svelte` populates the dropdown
from that. Nothing else needs changing.

**Note on mystery code:** Genre codes are JustWatch's internal identifiers and
there is no public list. The handful in use were recovered by observing what the
`/browse` response accepts. There is at least one genre (mystery) whose code we
have not identified. If you need it, brute-force by watching which codes a
`GET /api/browse?genre=<code>` request accepts versus which return an error —
see `_safe_row()` in `service.py`, which swallows failures and drops bad rows
silently.

---

## 7. Change offer priority behaviour

`service._pick_offer()` in `backend/app/service.py`. This is the only place
"which service does this play on" is decided; both movies and episodes go
through it.

Adjust the ranking by editing the order maps:

```python
_MONETIZATION_ORDER = {"FLATRATE": 0, "FREE": 1, "ADS": 2, "RENT": 3, "BUY": 4}
_QUALITY_ORDER = {"4K": 0, "HD": 1, "SD": 2}
```

Lower wins. Unknown values fall to 99/9 and sort last. `_priority_matches()`
accepts either an adapter id or a raw technical name — keep that tolerance if
you touch it, since the Settings page round-trips technical names.

---

## 8. Change what the home page shows

`service.rows()` in `backend/app/service.py`. Rows are a list of specs executed
in parallel by a `ThreadPoolExecutor`:

```python
specs = [
    ("trending", "Trending", None),
    ("movies", "Popular Movies", Filters(object_type="MOVIE")),
    ("shows", "Popular Shows", Filters(object_type="SHOW")),
]
```

plus one row per registered provider, plus one per `ROW_GENRES` entry. Add or
remove entries freely; `_safe_row()` means a failing row is dropped rather than
breaking the page, so a bad `Filters` combination will silently vanish — check
`journalctl --user -u watchdeck` if a row you added never appears.

---

## 9. Change the PWA

`frontend/public/manifest.webmanifest` and `frontend/public/sw.js`.

The service worker is intentionally minimal: network-first with a cache
fallback, and it explicitly never caches `/api/`. If you add offline support,
keep that rule — caching `/api` would let users act on stale availability data.
If you change the shell's shape meaningfully, bump `CACHE` in `sw.js` so
existing installs pick up the new version.

Icon sources are `frontend/public/icon.svg` and `icon-maskable.svg`; PNGs were
generated with `rsvg-convert`. Regenerate after changing the SVGs:

```bash
rsvg-convert -w 192 -h 192 icon.svg -o icons/icon-192.png
rsvg-convert -w 512 -h 512 icon.svg -o icons/icon-512.png
rsvg-convert -w 512 -h 512 icon-maskable.svg -o icons/icon-maskable-512.png
rsvg-convert -w 180 -h 180 icon.svg -o icons/apple-touch-icon.png
```

---

## Frontend gotchas

Svelte 5 fails the *build* (not the dev server) on several patterns, and the
warnings are one-liners. Common ones from working on this app:

| Symptom | Cause |
|---|---|
| `Cannot use $props() more than once` | Destructure everything from a single `$props()` call |
| `'javascript:void(0)' is not a valid href` | Use `<button>` for actions, `<a href>` for navigation |
| `<a>` with click handler needs role + keydown + href | Prefer a real `href` and let the browser navigate |
| `Unused CSS selector` | Scoped styles must match something in the template |
| `Could not resolve '../api.js'` | Import path is relative to the component: `routes/` and `lib/components/` differ |
| **`ReferenceError: x is not defined` at runtime, only in the browser** | Writing `{"{query}"}` in text to show placeholder syntax compiles to a JS template literal, so `{query}` becomes an expression. Use HTML entities: `&#123;query&#125;`. The dev/build passes clean because it's a runtime error, not a compile error |

That last one is worth calling out specifically: it fails **only at runtime**, so a clean `npm run build` is not proof the page works. If a page renders blank, check the browser console before assuming the data layer.

Style values that are known-good here: dark palette constants used throughout
are `#0f1420` (app background), `#1b2130` / `#1a2032` (controls), `#2c3547`
(borders), `#3b82f6` / `#2563eb` (accent), `#9aa4b2` (muted text), `#e8ecf1`
(primary text), `#f87171` (error).

---

## Checklist for any feature

```bash
cd backend && ./.venv/bin/python -m pytest   # 21 tests
cd frontend && npm run build                 # also catches a11y/CSS errors
systemctl --user restart watchdeck.service
curl -s http://127.0.0.1:8420/api/health
git tag / git commit
```

After a backend change, restart the service. After a Svelte change, rebuild.
After changing `main.py`, both. If the UI serves something that looks like an
old version, check the `Cache-Control` header on `/` — see the caching section
of [architecture.md](./architecture.md).
