# Architecture

How watchdeck is put together, and the constraints that shaped it.

## Shape of the thing

```
watchdeck/
├── backend/                  FastAPI app (Python)
│   ├── app/
│   │   ├── main.py           app factory, router wiring, cache headers
│   │   ├── config.py         settings from .env (pydantic-settings)
│   │   ├── cache.py          SQLite cache + watchlist store
│   │   ├── prefs.py          user preferences (JSON file)
│   │   ├── models.py         pydantic response models
│   │   ├── service.py        orchestration: everything above the data sources
│   │   ├── deeplinks.py      per-provider URL rewrites to reach the player
│   │   ├── genres_data.py    genre code → name
│   │   ├── regions_data.py   fallback region list
│   │   ├── datasources/      data source adapters (base, justwatch, tmdb, youtube)
│   │   ├── providers/        provider registry (base, registry)
│   │   └── routers/          one module per endpoint group
│   └── tests/test_api.py     21 API tests
├── frontend/                 Svelte 5 SPA
│   └── src/
│       ├── App.svelte        hash router + shell
│       ├── api.js            fetch wrapper
│       ├── app.css
│       ├── routes/           Home, Search, Title, Watchlist, Settings
│       ├── lib/components/   FilterBar, PosterCard, Row, RegionPicker,
│       │                     ProviderButtons, SeasonEpisodes
│       └── stores/           region, filters, settings, watchlist
├── public assets (frontend/public)
│   ├── manifest.webmanifest, sw.js, icons/
├── deploy/watchdeck.service  systemd user unit
└── scripts/                  setup.sh, dev.sh
```

The backend serves the built SPA itself. There is no separate web server, no
container, and no build step on the server: `npm run build` emits
`frontend/dist`, and FastAPI mounts it at `/`.

## Request flow

```
browser ──GET /api/browse──> FastAPI router ──> service.browse()
                                                   │
                                                   ├─> cache_get(key)   ── SQLite
                                                   └─> JustWatchSource.popular()
                                                          │
                                                          └─> simplejustwatchapi
                                                               └─> POST apis.justwatch.com/graphql
```

Cache keys are built by `cache_key(endpoint, region, **params)` and always
include the region, so regions never bleed into each other. TTL defaults to
6 hours (`CACHE_TTL_SECONDS`); expiry is checked on read, so stale rows are
simply ignored rather than evicted.

Two things to know about caching:

- **It is process-global and in-memory-plus-disk.** A single `threading.Lock`
  serialises all access. Fine for one user; it is the first thing to change if
  this ever became multi-process.
- **Preferences are not cached and not in SQLite.** `prefs.load()` reads
  `backend/settings.json` on every `_pick_offer()` call. Harmless at this scale,
  but worth knowing if offer picking ever gets hot.

## Data sources

`datasources/base.py` defines the `DataSource` ABC: `search`, `popular`,
`details`, `offers`, `providers`, `regions`.

| Source | Role |
|---|---|
| `justwatch.py` | **Primary.** Availability, offers, genres, seasons, episodes |
| `tmdb.py` | Optional. Metadata and a richer region list when `TMDB_API_KEY` is set. `details()` and `offers()` are deliberately stubbed |
| `youtube.py` | Trailers only, by scraping YouTube search results for the first `videoId` |

`service.py` wires them together. Note the fallback pattern in `regions()`:
try TMDB, fall back to JustWatch, fall back to the static list in
`regions_data.py`.

### JustWatch specifics

Availability comes from
[`simple-justwatch-python-api`](https://pypi.org/project/simple-justwatch-python-api/)
pinned at `1.4.0`. Three things matter:

1. **It is unofficial and keyless.** It talks to a private GraphQL endpoint.
   JustWatch has introspection disabled, so there is no schema to read — the
   library's `query.py` request constants are effectively the only spec.
2. **For search and browse we call it semi-directly.** The library's built-in
   functions don't expose genre filters, `offset` pagination, or season queries
   in the shape we need, so `justwatch.py` uses the library's own
   `prepare_*_request()` helpers to build the body and then calls the private
   `_jw._post_to_jw_graphql_api()` directly. That is a private function, so this
   is the single most likely place to break on a library upgrade.
3. **Offer URLs are usually already deep links.** JustWatch's `standardWebURL`
   generally points at the player, or at an episode-specific page. See
   [Deep links](#deep-links).

Genre and provider filters use **JustWatch's internal short codes**, not our
own ids. `act` = action, `cmy` = comedy, `nfx` = Netflix, and so on.
`resolve_filters()` in `service.py` is the translation layer between the two,
and it holds the only place the mapping lives.

## Providers

`providers/registry.py` is a tuple of `ProviderAdapter` records. This is the
app's *presentation* view of a streaming service: our own `id`, a display
`name`, the JustWatch `jw_names` it corresponds to, and a homepage.

```
Market (JustWatch)            Our registry
─────────────────────────     ──────────────────────
package technical_name  ──▶   ProviderAdapter.id
  "skyshowtime"                "skyshowtime"
  "netflix"                    "netflix"
package short_code      ──▶   internal only: filter resolution
  "nfx", "dnp"                 never leaves the backend
```

Two namespaces are deliberately kept apart:

- `ProviderAdapter.id` — used by the public API (`provider=netflix`), the filter
  dropdown, and `/api/providers`.
- JustWatch `technical_name` — what appear on `Offer.provider`, and what the
  Settings page stores in `provider_priority`.

`_priority_matches()` accepts *either*, so a priority entry of `"netflix"` works
whether the user meant the adapter id or the raw technical name. That tolerance
is intentional: `/api/providers?all=true` returns technical names as ids, which
is what the Settings page feeds back.

### Custom services

For services JustWatch doesn't know about, watchdeck has a second, separate
mechanism: `backend/app/custom_services.py`, which reads one folder per plugin out of
the configured plugins directory (`plugins_dir`, defaulting to `backend/plugins/`;
override with `PLUGINS_DIR` to keep plugins outside the repo). A folder is named
after the service id and holds a `service.json` and/or a Python entry script (any
`.py` defining `SERVICE` or `get_url`; `_`/`.`-prefixed files are helpers). Each
plugin yields a synthesised `Offer` whose URL is a **search link** — watchdeck has
no availability data for these, so it can only offer to look the title up, not
claim it's there.

They hook in at exactly two places:

- `service.offers()` appends custom offers to the JustWatch ones, **after** the
  cache read, so adding or editing a plugin takes effect immediately.
- `service.available_providers()` appends custom `Provider`s so they can be added
  to the priority list in Settings.

They are deliberately *not* in `provider_map()` / `providers()`, because the
FilterBar service filter maps ids to JustWatch short codes and JustWatch cannot
filter by a provider it knows nothing about.

Ranking: any `monetization` that isn't `FLATRATE`/`FREE`/`ADS`/`RENT`/`BUY`
scores `99` in `_MONETIZATION_ORDER`, so custom offers sort **last** and only
take over the main Watch button when explicitly prioritised. The same value is
used as the section heading in the UI, so `"monetization": "Library"` renders a
distinct **Library** group. See `backend/plugins/README.md` for the plugin
format, and `docs/extending.md` §1b for how to extend this.

A **collection** is one plugin that yields many offers: if its module defines
`MEMBERS`, `custom_services.offers()` emits one `Offer` per member (each with the
member's `id`/`name`) from a single search and `FETCH`, and `providers()` exposes
the members, not the collection, to the priority list. The per-member hook gets a
`member` dict. Members share the service's `monetization`, so they group together
while ranking individually.

An offer can also be **embedded**: a plugin's `EMBED` flag (or a member's
`"embed"` key) sets `Offer.embed`, meaning the frontend plays it in an overlay
iframe on the title page rather than navigating. This keeps the session in-origin
(so it also stays inside the PWA scope). `EmbedPlayer.svelte`, driven by the
`embed` store, renders the overlay; the buttons in `Title.svelte`,
`ProviderButtons.svelte` and `SeasonEpisodes.svelte` call `openEmbed(offer)` for
embed offers and stay as links otherwise.

## Offer picking

`service._pick_offer(available)` is the single decision point for "which service
does this play on", shared by movie watching and by every episode:

1. Walk `prefs.load().provider_priority` in order.
2. For each entry, collect offers whose provider matches — by exact technical
   name, or via `adapter_for_jw_name()`.
3. First entry with matches wins; among its candidates, rank by monetization
   (`FLATRATE` < `FREE` < `ADS` < `RENT` < `BUY`) then quality
   (`4K` < `HD` < `SD`).
4. No priority list, or no matches — just take the best offer overall.

`watch_offer()` calls it for a title; `episodes()` calls it per episode. Because
it is per-episode, a show split across services (Season 1 on one, Season 2 on
another) resolves correctly row by row.

Both accept an optional `prefer` provider id (`?provider=` on
`/titles/{id}/watch` and `.../episodes`). When set — and the provider has an
offer — it is used ahead of the priority list, so the title page's picker can
override the choice for one show without touching the global settings. If the
preferred provider has no offer for a given episode, that episode falls back to
the normal priority pick, so nothing becomes unplayable.

## Deep links

`deeplinks.play_url(provider, url)` returns a URL that lands in the player
rather than a landing page. Most providers need nothing, because JustWatch's
offer URL is already specific. The one rewrite we need is Netflix, which serves
`/title/{id}` and must be rewritten to `/watch/{id}`.

When adding a provider, check its offer URLs first — if JustWatch hands you a
detail page, add a pattern here. Patterns are regexes anchored with named
groups and are case-insensitive; they must be conservative, because a bad
rewrite silently produces a broken link.

Known limitation: some services return a **season-level** URL for episode
offers rather than an episode-level one. SkyShowtime does this
(`…/seasons/1` for every episode of that season). The link still works, but you
land on the season and pick the episode there. Nothing can be done about it:
the episode-specific URL simply isn't in the data.

## Frontend

Svelte 5 with runes (`$state`, `$derived`, `$props`, `$effect`). No router
package — `App.svelte` parses `location.hash` into `{segments, params}` and
re-parses on `hashchange`. Routes are `#/`, `#/watchlist`, `#/settings`,
`#/search`, `#/title/{id}`.

Five stores back the UI:

| Store | Backing |
|---|---|
| `region` | `localStorage` (`watchdeck.region`), drives every request |
| `filters` | in-memory writable; `{type, provider, genre, q}` |
| `settings` | `/api/settings` round-trip |
| `watchlist` | `/api/watchlist` |
| `embed` | in-memory; the offer currently playing in the `EmbedPlayer` overlay |

`api.js` is the only place that talks to the network; it wraps `fetch` and
throws on non-2xx.

`Title.svelte` keeps a per-title `preferredProvider` (null = priority order).
A small icon beside the main watch button opens `ProviderPicker.svelte` — a
searchable list of the services that have the title — and the choice is passed
to `?provider=` on the watch and episodes fetches (see Offer picking).

Data loading follows one pattern: a `$effect` reacts to `$region` / `$filters`
and refetches. `Home.svelte` is the interesting one, because it switches between
two modes — curated rows (`/api/rows`) when no filter is active, and a paginated
grid (`/api/browse`) when one is — and uses an `IntersectionObserver` sentinel
with a 500px `rootMargin` to fetch the next 60 items.

## What watchdeck deliberately does not do

These are constraints, not to-dos. Each one has been verified against the
services involved.

**No embedding of provider content.** Streaming services send
`X-Frame-Options: DENY` or CSP `frame-ancestors 'none'`, which your browser
enforces locally — it will not paint the frame. Verified: Netflix, SkyShowtime,
Apple TV+ all return `DENY`/`sameorigin`, and none of them vary the header on
request headers, so origin/referer spoofing changes nothing.

**No DRM.** Playback is Widevine-protected and licenses are origin-bound, so
proxying the content through watchdeck cannot obtain a license either. This is
why watchdeck is an *availability aggregator* that hands off to the service
rather than a player.

**No provider accounts.** watchdeck never holds credentials, and does not need
to. It surfaces what each service carries and links out.

**No reverse-proxy header stripping.** Technically possible, pointless in
practice, and it would put the user's streaming account at risk.

**The PWA origin bar.** When an *installed* PWA window navigates to another
origin, the browser injects a persistent bar showing that origin — an
anti-spoofing measure, since a PWA window normally has no address bar. It is not
ordinary browser chrome: F11/fullscreen does not dismiss it, `window.resizeTo()`
is ignored for top-level windows, and CSS cannot draw outside the viewport. The
only real avoidance is to not navigate the PWA window — i.e. use watchdeck in a
normal browser tab, which is why the watch links are plain same-tab anchors.

## PWA and caching

`frontend/public/manifest.webmanifest` makes watchdeck installable
(`display: standalone`, scope `/`), and `public/sw.js` is a deliberately minimal
network-first service worker that **never** caches `/api/`. It exists to satisfy
the installability requirement and to give a working offline shell; it is not a
caching strategy in itself.

The real cache control lives in the middleware in `main.py`:

| Path | `Cache-Control` |
|---|---|
| `/assets/*` (content-hashed) | `public, max-age=31536000, immutable` |
| `/` and `*.html` | `no-store` |
| `/api/*` | unchanged |

Before this was added the backend sent no cache headers at all, and browsers
heuristically cached `index.html` — which meant a rebuild could leave a user
permanently stuck on the *previous* bundle, since `index.html` is what names the
current assets. If you ever see the app serve a stale UI after a deploy, check
this header first.

## Configuration

`.env` is read from the repo root or `backend/` (see `config.py`).

| Variable | Default | Notes |
|---|---|---|
| `TMDB_API_KEY` | empty | Optional. Without it: JustWatch-only data |
| `DEFAULT_REGION` | `NO` | ISO 3166-1 alpha-2 |
| `HOST` / `PORT` | `127.0.0.1` / `8420` | Localhost-only by design |
| `CACHE_TTL_SECONDS` | `21600` (6h) | |
| `DB_PATH`, `FRONTEND_DIST` | `backend/watchdeck.db`, `frontend/dist` | |
| `HTTP_TIMEOUT_SECONDS` | `15.0` | |

Localhost-only binding is intentional: there is no authentication, because it is
a single-user tool.

## Deploying

```bash
cd frontend && npm run build
systemctl --user restart watchdeck.service
curl -s http://127.0.0.1:8420/api/health
```

Backend changes need the restart; Svelte changes need the rebuild. Both are
needed for anything in `main.py`. Because `index.html` is `no-store`, a hard
refresh is not required to pick up a new bundle — though the installed PWA may
hold onto the old service worker session until it is reopened.

## Tests

```bash
cd backend && ./.venv/bin/python -m pytest
```

21 tests. The `client` fixture monkeypatches every `service.*` function the
routers touch, so tests never reach the network. When adding an endpoint, mirror
that: monkeypatch the service function, then assert on the JSON shape. Tests
that need real behaviour (offer priority, deeplink rewrites, genre-code
detection) test the pure functions directly instead.
