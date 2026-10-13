# Plugins (custom services)

Each **folder** in the plugins directory is one plugin, defining **one**
streaming service (or, with a collection, a group of them) that JustWatch
doesn't know about. Folders are read on every request, so you can add or edit
plugins live without restarting anything.

A plugin folder is named after the service **id** and holds its definition —
either a `service.json`, or a Python script (any name) that defines `SERVICE`.
You can also mix them: a folder with a `service.json` plus a script that only
defines a `get_url` hook.

```
plugins/
├── example-tv/          <- id "example-tv"
│   └── service.json     <- JSON definition (also editable in Settings)
└── example-library/     <- id "example-library"
    └── service.py       <- Python definition (read-only in Settings)
```

The service page (Settings → Custom services) reads and writes the
`service.json` files, so you can manage JSON services either way. Editing a file
by hand works; the browser just shows what it finds.

## Where the plugins live

By default they live in this directory, `backend/plugins/`. Because the plugins
are yours, watchdeck lets you keep them somewhere else — e.g. in a separate,
private git repository — and point at that directory instead:

```
# .env (read by the app and by deploy/watchdeck.service)
PLUGINS_DIR=/path/to/watchdeck-plugins
```

That is the `plugins_dir` setting (`backend/app/config.py`). If it is unset,
watchdeck falls back to this directory. Your plugins (`service.json`, `*.py`) are
gitignored either way; the `README.md` and `*.example` files here are tracked
documentation. Only folders directly under the plugins directory are scanned; a
folder whose name starts with `.` or `_` is ignored.

## Format

A JSON plugin is `<id>/service.json`:

```jsonc
{
  "id": "example-tv",
  "name": "Example TV",
  "search_url": "https://example.tv/search?q={query}",
  "query": "{title}",
  "region": null,
  "monetization": "CUSTOM",
  "quality": null,
  "homepage": "https://example.tv"
}
```

| Field | Required | Meaning |
|---|---|---|
| `id` | no | Lowercase slug (`a-z`, `0-9`, `-`). Must match the folder name if given. **Immutable after creation** — `provider_priority` refers to it |
| `name` | yes | Display name on the button |
| `search_url` | yes | Must contain `{query}` and be `http://`/`https://` |
| `query` | no (default `{title}`) | How the search terms are built. Placeholders: `{title}`, `{year}` |
| `region` | no | 2-letter code (`NO`), or `null` for every region |
| `monetization` | no (default `CUSTOM`) | See below |
| `quality` | no | Shown as a tag on the button, e.g. `HD` |
| `homepage` | no | Unused today; handy as a note |

`{query}` is the URL-encoded result of the `query` template, so with
`"query": "{title} {year}"` a title of *Severance* (2022) gives
`https://example.tv/search?q=Severance+2022`. Extra whitespace is collapsed, so
a title with no year doesn't leave a dangling space.

## What `monetization` does

It sets both **where the offer ranks** and **what the group heading says**.

- Anything that isn't `FLATRATE`, `FREE`, `ADS`, `RENT` or `BUY` **ranks last**,
  so custom services never take over the main *Watch* button unless you
  explicitly put them first in Settings → Preferred order.
- The value is also used as the heading for the group of buttons. Known values
  render as *Stream*, *Free*, *With ads*, *Rent*, *Buy*; anything else is
  humanised, so `"monetization": "Library"` shows a **Library** heading and
  `"monetization": "my shelf"` shows **My Shelf**.

**To change the heading word**, set `monetization` to the word you want:

```jsonc
"monetization": "Library"
```

Keep it away from `FLATRATE` etc. unless you want the service treated as a real
streaming option competing with Netflix and friends.

## Python plugins (when the template isn't enough)

Some services need the final URL worked out, not just a search link. For those,
put a `.py` script in the plugin folder, next to `service.json` (or instead of
it). The script name is yours to choose; watchdeck uses the one that defines
`SERVICE`, else the one that defines `get_url`. Files whose names start with `_`
or `.` are ignored, so you can keep helper modules beside the entry script.

A plugin script can provide any of these:

| Name | Purpose |
|---|---|
| `get_url(title, region, default_url, service, response)` | Returns the URL to open. `None` keeps the template. |
| `FETCH = "json"` or `"text"` | Makes watchdeck request the search URL and pass the body to `get_url` as `response`. Omit it and no request is made. |
| `FETCH_TTL = 3600` | Seconds to cache the search response. Defaults to `CACHE_TTL_SECONDS`. |
| `EMBED = True` | Play this service's offers in an embedded player on the title page instead of opening the service. A collection member can override it with its own `"embed"` key. |
| `get_url(..., query=..., search_url=...)` | Keyword context: `query` is the searched text before encoding (`"The Matrix 1999"`), `search_url` is the template. Declare them as parameters, or take `**ctx`. |
| `SERVICE = {...}` | Defines the whole service in code, with the same fields as the JSON (omit `id`; the folder name is the id). Read-only in the UI. |

Everything a hook can use:

| Value | Where | Example |
|---|---|---|
| title | positional 1 | `title.title`, `title.year`, `title.id`, `title.media_type`, `title.imdb_id`, `title.tmdb_id` |
| region | positional 2 | `"NO"` |
| default_url | positional 3 | the search URL with the query encoded |
| service | positional 4 | `service.id`, `service.name`, `service.query` |
| response | positional 5, only with `FETCH` | parsed JSON or text, or `None` if the request failed |
| query | keyword | `"The Matrix 1999"`, the searched text, unencoded |
| search_url | keyword | `"https://x.tv/search?q={query}"` |
| season | keyword | season number for an episode, else `None` |
| episode | keyword | episode number for an episode, else `None` |
| episode_title | keyword | episode title for an episode, else `None` |

Keyword values are passed only to hooks that name them, or take `**ctx`, so
existing hooks are unaffected.

**Episodes.** Each episode in a show's episode list gets its own lookup. The
hook is called with the **show** as `title`, and `season`, `episode` and
`episode_title` set for that episode. Movies and show-level lookups get `None`.
Search responses are cached per search URL, so the lookups for one season share
one request. Declare the keywords with defaults (`season=None`) if the same hook
also serves movies.

**Choosing the link.** When a service is not in the user's priority list, a
custom service whose hook returns a specific URL (not the search link) is
preferred over the default. Priority always comes first.

`response` is the parsed JSON (`FETCH = "json"`) or the raw body (`FETCH = "text"`)
from `default_url`, which is the search URL with the title filled in. If the request
fails, `response` is `None`, so handle that case. Cached responses are reused for
the TTL, and failures are not cached, so the next page view retries.

Copy `example-hook/service.py.example` into a plugin folder to start. Hooks reload
when the file changes, so no restart is needed.

Hooks are your own code and run with the server's permissions. Failures are
contained. If `get_url` raises, returns a non-URL, or the file has a syntax error,
watchdeck logs it and uses the template link, so the title page still loads.

A slow search response slows the title page. The request timeout is
`HTTP_TIMEOUT_SECONDS` (15s by default).

## Collections (many services from one plugin)

When several services share the **same search API** and differ only in how they
build their links, don't copy the plugin N times. Write one script that defines
`MEMBERS`: watchdeck searches once, then calls `get_url` once per member with a
`member` keyword argument.

```python
SERVICE = {
    "name": "Example Library",
    "search_url": "https://library.example.com/api/search?q={query}",
    "query": "{title}",
    "monetization": "Library",          # shared heading for every member
}
FETCH = "json"

MEMBERS = [
    {"id": "example-one", "name": "Example One",
     "movie_url": "https://one.example.com/{kind}/{id}",
     "show_url":  "https://one.example.com/{kind}/{id}/{season}/{episode}"},
    {"id": "example-two", "name": "Example Two",
     "movie_url": "https://two.example.com/embed/{kind}/{id}",
     "show_url":  "https://two.example.com/embed/{kind}/{id}/{season}/{episode}"},
]

def get_url(title, region, default_url, service, response, member,
            season=None, episode=None, episode_title=None):
    if response is None:
        return None
    for hit in response["results"]:
        if hit["title"].lower() != title.title.lower():
            continue
        kind = "tv" if hit.get("media_type") == "tv" else "movie"
        template = member["show_url"] if episode is not None else member["movie_url"]
        return template.format(kind=kind, id=hit["id"], season=season, episode=episode)
    return None
```

Copy `example-collection/service.py.example` into a plugin folder to start.

- Each member becomes **its own provider and its own offer**, so it appears on
  its own in the buttons and can be ranked separately in Settings → Preferred
  order (by member `id`). The collection itself is not a provider.
- `SERVICE` holds the shared search (`search_url`, `query`) and the shared
  `monetization`, so every member shows under the **same group heading**.
- `get_url` receives `member`: a plain dict of that member's entry, exactly as
  you wrote it in `MEMBERS`, plus nothing else. Put any per-service data you
  need in the member dict (URL templates above) and read it as `member["..."]`.
- A member's key order does not matter. If `get_url` returns `None` (or the
  search failed), that member falls back to the shared search link on its own —
  other members are unaffected.
- The whole collection is Python-defined, so it is read-only in the UI: edit the
  script. Members must be lowercase slugs and unique (no clash with built-in
  providers or with each other).

If you already added the same services as separate plugins, delete those folders
when you move to a collection, or the provider ids will appear twice in Settings.

Everything from the hook section above still applies inside `get_url`:
`FETCH`/`FETCH_TTL`, the positional arguments, and the `query`, `search_url`,
`season`, `episode`, `episode_title` keyword context.

## Embedded players

Some custom services hand you an **embed** URL — a page built to sit inside an
iframe. Add `EMBED = True` to the plugin and watchdeck opens those offers in a
player overlay on the title page instead of navigating to the service:

```python
SERVICE = {..., "embed": True}   # same thing, set in SERVICE instead
```

```python
EMBED = True                     # set in the script, applies to the whole service
```

- Precedence: a collection member's own `"embed"` key wins, then the plugin's
  `EMBED`, then the service's `embed` field. So you can turn embedding off for
  one member:

  ```python
  EMBED = True
  MEMBERS = [
      {"id": "example-one", "name": "Example One"},               # embedded
      {"id": "example-two", "name": "Example Two", "embed": False},  # opens the site
  ]
  ```

- It follows the offer everywhere: the main **Play** button, the button list,
  and each episode (episode offers embed too).
- The overlay keeps the player inside watchdeck (and inside the PWA's scope), has
  an **open in new tab** fallback, and closes on Esc or a backdrop click.
- The iframe is not sandboxed, so the player can run scripts and open its own
  pop-ups. The embedded site must allow framing; if a service refuses
  (`X-Frame-Options: DENY`), the player stays blank — use the new-tab fallback.

## Caveats

These are **search links**, not confirmed availability. watchdeck has no data
for these services, so it can't claim a title is on them — it only offers to go
look. Nothing is scraped: the search URL is built here, and your browser opens
it when you click.

Custom services don't appear in the Home→Browse *service* filter, because
JustWatch can't filter by a provider it knows nothing about.
