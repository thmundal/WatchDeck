# watchdeck

A self-hosted, single-user web app that searches movies and shows across your
streaming services and sends you straight to the service that has them — no
scraping, no DRM, no accounts to link.

Change your region at any time from the header; availability updates instantly.

## Features

- Search and browse trending titles by region (default: **NO**)
- Free-text search across titles, actors, directors and genres
- Multi-row home curated into Trending, Movies, Shows, per-service and per-genre
  rows
- **Filters** for type (movie/show), streaming service and genre — on the home
  page and on search
- Per-region availability with **"Watch on …" deep links** to Netflix, Disney+,
  Prime Video, Max and YouTube
- Title detail pages with synopsis, artwork, trailer and streaming/rent/buy
  offers
- **Seasons and episodes** with per-episode play targets
- Local watchlist (stored in SQLite)
- Region switcher with persistent preference
- Provider priority ordering for which service you get sent to
- **Custom services** for providers JustWatch doesn't cover
- Installable PWA
- Native single-process deployment, no containers

## Stack

- **Backend:** FastAPI + SQLite (Python 3.11+)
- **Frontend:** Svelte 5 + Vite (SPA)
- **Data:** [JustWatch](https://www.justwatch.com) (unofficial, keyless) +
  [TMDB](https://www.themoviedb.org) (optional free key for metadata/regions)

## Setup

```bash
bash scripts/setup.sh
```

Then edit `.env` and optionally set `TMDB_API_KEY` (free:
https://www.themoviedb.org/settings/api). Without it, watchdeck runs on
JustWatch data alone.

## Development

```bash
bash scripts/dev.sh
```

- Backend: http://127.0.0.1:8420 (reload)
- Frontend: http://127.0.0.1:5173 (proxies `/api` to the backend)

## Production

```bash
cd frontend && npm run build      # emit frontend/dist
```

FastAPI serves `frontend/dist` automatically at http://127.0.0.1:8420.

### systemd

```bash
cp deploy/watchdeck.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now watchdeck.service
```

## Tests

```bash
cd backend && ./.venv/bin/python -m pytest
```

## Configuration

See `.env.example`. Key options: `TMDB_API_KEY`, `DEFAULT_REGION`, `HOST`,
`PORT`, `CACHE_TTL_SECONDS`, `PLUGINS_DIR`.

**Custom services** are plugins: each is its own folder named after the service
id, in the plugins directory (`backend/plugins/` by default), for providers
JustWatch doesn't index. A folder holds a `service.json`, or a Python script
(any name) defining `SERVICE`, or both. Add them by hand there, or in
Settings → Custom services. Set `PLUGINS_DIR` to keep them in a separate
directory or git repository. A Python plugin can also run a `get_url` hook, define
a **collection** (`MEMBERS`) that fans one search out to several similar services,
or set `EMBED = True` to play a service's offers in a built-in player overlay. See
`backend/plugins/README.md` for the format.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/regions` | Available regions |
| GET | `/api/genres` | Available genres |
| GET | `/api/providers?region=&all=` | Streaming services; `all=true` for every provider in the region |
| GET | `/api/rows?region=&type=&provider=&genre=` | Home rows (dashboard, or filtered results) |
| GET | `/api/search?q=&region=&type=&provider=&genre=` | Search titles |
| GET | `/api/browse?region=&q=&type=&provider=&genre=&count=&offset=` | Paginated browsing with free-text search |
| GET | `/api/titles/{id}?region=` | Title details |
| GET | `/api/titles/{id}/offers?region=` | Streaming/rent/buy offers |
| GET | `/api/titles/{id}/trailer?region=` | YouTube trailer |
| GET | `/api/titles/{id}/watch?region=` | Best offer by your provider priority |
| GET | `/api/titles/{id}/seasons?region=` | Seasons of a show |
| GET | `/api/titles/{id}/seasons/{season_id}/episodes?region=` | Episodes of a season, each with its play target |
| GET | `/api/settings` | Provider priority ordering |
| PUT | `/api/settings` | Save provider priority ordering |
| GET | `/api/custom-services` | Custom services (JustWatch-external) |
| POST | `/api/custom-services` | Create a custom service |
| PUT | `/api/custom-services/{id}` | Update a custom service |
| DELETE | `/api/custom-services/{id}` | Delete a custom service |
| GET | `/api/watchlist` | List watchlist |
| POST | `/api/watchlist` | Add to watchlist |
| DELETE | `/api/watchlist/{id}` | Remove from watchlist |

`type` is `movie` or `show`; `provider` is a provider id (`netflix`,
`disneyplus`, `prime`, `max`); `genre` is a genre code from `/api/genres`.

## Documentation

- [`docs/architecture.md`](docs/architecture.md) — how the app is put together:
  request flow, data sources, caching, deep links, and the constraints
  (no embedding, no DRM, the PWA origin bar) that shaped the design.
- [`docs/extending.md`](docs/extending.md) — recipes: adding a streaming
  service, a data source, an API endpoint, a frontend route, or a filter, plus
  Svelte 5 gotchas.
- [`backend/plugins/README.md`](backend/plugins/README.md) — the
  plugin format, for services JustWatch doesn't know about.

## Attribution

Availability data by **JustWatch**; metadata and images by **TMDB**. This product
uses the TMDB API but is not endorsed or certified by TMDB. For private,
non-commercial use; requests are cached and rate-limited.
