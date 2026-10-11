# watchdeck

A self-hosted, single-user web app that searches movies and shows across your
streaming services and sends you straight to the service that has them — no
scraping, no DRM, no accounts to link.

Change your region at any time from the header; availability updates instantly.

## Features

- Search and browse trending titles by region (default: **NO**)
- Multi-row home curated into Trending, Movies, Shows, per-service and per-genre
  rows
- **Filters** for type (movie/show), streaming service and genre — on the home
  page and on search
- Per-region availability with **"Watch on …" deep links** to Netflix, Disney+,
  Prime Video, Max and YouTube
- Title detail pages with synopsis, artwork and streaming/rent/buy offers
- Local watchlist (stored in SQLite)
- Region switcher with persistent preference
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
`PORT`, `CACHE_TTL_SECONDS`.

## API

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | Health check |
| GET | `/api/regions` | Available regions |
| GET | `/api/genres` | Available genres |
| GET | `/api/providers?region=` | Streaming services available in a region |
| GET | `/api/rows?region=&type=&provider=&genre=` | Home rows (dashboard, or filtered results) |
| GET | `/api/search?q=&region=&type=&provider=&genre=` | Search titles |
| GET | `/api/titles/{id}?region=` | Title details |
| GET | `/api/titles/{id}/offers?region=` | Streaming/rent/buy offers |
| GET | `/api/watchlist` | List watchlist |
| POST | `/api/watchlist` | Add to watchlist |
| DELETE | `/api/watchlist/{id}` | Remove from watchlist |

`type` is `movie` or `show`; `provider` is a provider id (`netflix`,
`disneyplus`, `prime`, `max`); `genre` is a genre code from `/api/genres`.

## Attribution

Availability data by **JustWatch**; metadata and images by **TMDB**. This product
uses the TMDB API but is not endorsed or certified by TMDB. For private,
non-commercial use; requests are cached and rate-limited.
