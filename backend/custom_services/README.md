# Custom services

Each `.json` file in this directory defines **one** streaming service that
JustWatch doesn't know about. Files are read on every request, so you can add
or edit them live without restarting anything.

The service page (Settings → Custom services) reads and writes the `.json` files, so you can manage them either way. Editing a file by hand works; the
browser just shows what it finds.

## Format

One service per file, named `<id>.json`:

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
| `id` | yes | Lowercase slug (`a-z`, `0-9`, `-`). Also the filename. **Immutable after creation** — `provider_priority` refers to it |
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

## Python hooks (when the template isn't enough)

Some services need the final URL worked out, not just a search link. For those,
add a `<id>.py` file next to `<id>.json`. The filename must match the id.

A `.py` file can provide any of these:

| Name | Purpose |
|---|---|
| `get_url(title, region, default_url, service, response)` | Returns the URL to open. `None` keeps the template. |
| `FETCH = "json"` or `"text"` | Makes watchdeck request the search URL and pass the body to `get_url` as `response`. Omit it and no request is made. |
| `FETCH_TTL = 3600` | Seconds to cache the search response. Defaults to `CACHE_TTL_SECONDS`. |
| `get_url(..., query=..., search_url=...)` | Keyword context: `query` is the searched text before encoding (`"The Matrix 1999"`), `search_url` is the template. Declare them as parameters, or take `**ctx`. |
| `SERVICE = {...}` | Defines the whole service in code, with the same fields as the JSON. Read-only in the UI. |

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

Copy `example-hook.py.example` to start. Hooks reload when the file changes, so no
restart is needed.

Hooks are your own code and run with the server's permissions. Failures are
contained. If `get_url` raises, returns a non-URL, or the file has a syntax error,
watchdeck logs it and uses the template link, so the title page still loads.

A slow search response slows the title page. The request timeout is
`HTTP_TIMEOUT_SECONDS` (15s by default).

## Caveats

These are **search links**, not confirmed availability. watchdeck has no data
for these services, so it can't claim a title is on them — it only offers to go
look. Nothing is scraped: the search URL is built here, and your browser opens
it when you click.

Custom services don't appear in the Home→Browse *service* filter, because
JustWatch can't filter by a provider it knows nothing about.
