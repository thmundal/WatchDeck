from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

from app import prefs
from app.cache import cache_get, cache_key, cache_set
from app.datasources.base import Filters
from app.datasources.justwatch import JustWatchSource
from app.datasources.tmdb import TMDBSource
from app.datasources.youtube import YouTubeTrailerSource
from app.genres_data import GENRES
from app.models import BrowsePage, Genre, Offer, Provider, Region, Row, Season, Title, Trailer, Episode
from app.providers.registry import all_providers, get_provider

logger = logging.getLogger(__name__)

justwatch = JustWatchSource()
tmdb = TMDBSource()
youtube = YouTubeTrailerSource()

# Genres shown as home rows (beyond these, use the genre filter).
ROW_GENRES = ("act", "cmy", "drm", "trl", "rma", "doc", "hrr", "fnt")
MAX_WORKERS = 6


def regions() -> list[Region]:
    def build() -> list[dict]:
        if tmdb.available:
            return [r.model_dump() for r in tmdb.regions()]
        return [r.model_dump() for r in justwatch.regions()]

    key = cache_key("regions", "-")
    cached = cache_get(key)
    if cached is None:
        cached = build()
        cache_set(key, cached)
    return [Region(**r) for r in cached]


def genres() -> list[Genre]:
    return [Genre(code=code, name=name) for code, name in GENRES.items()]


def provider_map(region: str) -> dict[str, Provider]:
    packages = justwatch.providers(region)
    by_tech = {p.technical_name: p for p in packages}
    result: dict[str, Provider] = {}
    for adapter in all_providers():
        for tech in adapter.jw_names:
            package = by_tech.get(tech)
            if package is not None:
                result[adapter.id] = Provider(
                    id=adapter.id,
                    name=adapter.name,
                    technical_name=tech,
                    short_code=package.short_code,
                    icon_url=package.icon_url,
                    available=True,
                )
                break
    return result


def providers(region: str) -> list[Provider]:
    return list(provider_map(region).values())


def available_providers(region: str) -> list[Provider]:
    """All providers JustWatch knows for a region (used by the settings page)."""
    key = cache_key("providers-all", region)
    cached = cache_get(key)
    if cached is None:
        cached = [p.model_dump() for p in justwatch.providers(region)]
        cache_set(key, cached)
    return [Provider(**p) for p in cached]


def resolve_filters(
    region: str,
    object_type: str | None = None,
    provider: str | None = None,
    genre: str | None = None,
) -> Filters | None:
    obj = None
    if object_type and object_type.upper() in ("MOVIE", "SHOW"):
        obj = object_type.upper()
    short = None
    if provider:
        package = provider_map(region).get(provider)
        short = package.short_code if package else None
    selected_genre = genre if genre in GENRES else None
    if not (obj or short or selected_genre):
        return None
    return Filters(object_type=obj, provider=short, genre=selected_genre)


def _search_dict(
    query: str, region: str, filters: Filters | None, count: int, offset: int = 0
) -> list[dict]:
    key = cache_key(
        "search",
        region,
        q=query.lower(),
        count=count,
        offset=offset,
        t=filters.object_type if filters else None,
        p=filters.provider if filters else None,
        g=filters.genre if filters else None,
    )
    cached = cache_get(key)
    if cached is None:
        cached = [
            t.model_dump()
            for t in justwatch.search(
                query, region, count=count, filters=filters, offset=offset
            )
        ]
        cache_set(key, cached)
    return cached


def search(
    query: str,
    region: str,
    filters: Filters | None = None,
    count: int = 20,
    offset: int = 0,
) -> list[Title]:
    return [Title(**t) for t in _search_dict(query, region, filters, count, offset)]


def _popular_dict(
    region: str, filters: Filters | None, count: int, offset: int = 0
) -> list[dict]:
    key = cache_key(
        "popular",
        region,
        count=count,
        offset=offset,
        t=filters.object_type if filters else None,
        p=filters.provider if filters else None,
        g=filters.genre if filters else None,
    )
    cached = cache_get(key)
    if cached is None:
        cached = [
            t.model_dump()
            for t in justwatch.popular(
                region, count=count, filters=filters, offset=offset
            )
        ]
        cache_set(key, cached)
    return cached


def popular(
    region: str, filters: Filters | None = None, count: int = 20, offset: int = 0
) -> list[Title]:
    return [Title(**t) for t in _popular_dict(region, filters, count, offset)]


def browse(
    region: str,
    filters: Filters | None = None,
    count: int = 60,
    offset: int = 0,
    query: str | None = None,
) -> BrowsePage:
    text = (query or "").strip()
    if text:
        genre_code = genre_code_for(text)
        if genre_code:
            raw = _popular_dict(
                region, _with_genre(filters, genre_code), count + 1, offset
            )
        else:
            raw = _search_dict(text, region, filters, count + 1, offset)
    else:
        raw = _popular_dict(region, filters, count + 1, offset)
    # The extra item tells us whether another page exists.
    has_more = len(raw) > count
    items = [Title(**t) for t in raw[:count]]
    return BrowsePage(items=items, offset=offset, count=count, has_more=has_more)


_GENRE_BY_NAME = {name.lower(): code for code, name in GENRES.items()}


def genre_code_for(text: str) -> str | None:
    return _GENRE_BY_NAME.get(text.strip().lower())


def _with_genre(filters: Filters | None, code: str) -> Filters:
    return Filters(
        object_type=filters.object_type if filters else None,
        provider=filters.provider if filters else None,
        genre=code,
    )


def _safe_row(row_id: str, title: str, region: str, filters: Filters | None) -> Row | None:
    try:
        items = popular(region, filters=filters)
    except Exception as exc:  # noqa: BLE001 - one bad row shouldn't break the page
        logger.warning("Row %s failed: %s", row_id, exc)
        return None
    if not items:
        return None
    return Row(id=row_id, title=title, items=items)


def rows(region: str, filters: Filters | None = None) -> list[Row]:
    if filters and (filters.object_type or filters.provider or filters.genre):
        row = _safe_row("results", "Results", region, filters)
        return [row] if row else []

    specs: list[tuple[str, str, Filters | None]] = [
        ("trending", "Trending", None),
        ("movies", "Popular Movies", Filters(object_type="MOVIE")),
        ("shows", "Popular Shows", Filters(object_type="SHOW")),
    ]

    for provider in providers(region):
        if provider.short_code:
            specs.append(
                (
                    f"provider-{provider.id}",
                    f"On {provider.name}",
                    Filters(provider=provider.short_code),
                )
            )

    for code in ROW_GENRES:
        name = GENRES.get(code)
        if name:
            specs.append((f"genre-{code}", name, Filters(genre=code)))

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as pool:
        results = list(
            pool.map(
                lambda spec: _safe_row(spec[0], spec[1], region, spec[2]),
                specs,
            )
        )
    return [row for row in results if row is not None]


def title_details(title_id: str, region: str) -> Title | None:
    key = cache_key("title", region, id=title_id)
    cached = cache_get(key)
    if cached is not None:
        return Title(**cached)
    title = justwatch.details(title_id, region)
    if title is not None:
        cache_set(key, title.model_dump())
    return title


def offers(title_id: str, region: str) -> list[Offer]:
    key = cache_key("offers", region, id=title_id)
    cached = cache_get(key)
    if cached is None:
        cached = [o.model_dump() for o in justwatch.offers(title_id, region)]
        cache_set(key, cached)
    return [Offer(**o) for o in cached]


def trailer(title_id: str, region: str) -> Trailer | None:
    key = cache_key("trailer", region, id=title_id)
    cached = cache_get(key)
    if cached is not None:
        return Trailer(**cached) if cached else None
    title = title_details(title_id, region)
    result = youtube.search(title.title, title.year) if title is not None else None
    cache_set(key, result.model_dump() if result else {})
    return result


def seasons(title_id: str, region: str) -> list[Season]:
    key = cache_key("seasons", region, id=title_id)
    cached = cache_get(key)
    if cached is None:
        cached = [s.model_dump() for s in justwatch.seasons(title_id, region)]
        cache_set(key, cached)
    return [Season(**s) for s in cached]


def episodes(season_id: str, region: str) -> list[Episode]:
    key = cache_key("episodes", region, id=season_id)
    cached = cache_get(key)
    if cached is None:
        raw = justwatch.episodes(season_id, region)
        built = []
        for item in raw:
            available = item.pop("offers", [])
            built.append(Episode(offer=_pick_offer(available), **item))
        cached = [e.model_dump() for e in built]
        cache_set(key, cached)
    return [Episode(**e) for e in cached]


_MONETIZATION_ORDER = {"FLATRATE": 0, "FREE": 1, "ADS": 2, "RENT": 3, "BUY": 4}
_QUALITY_ORDER = {"4K": 0, "HD": 1, "SD": 2}


def _offer_rank(offer: Offer) -> tuple[int, int]:
    return (
        _MONETIZATION_ORDER.get(offer.monetization, 99),
        _QUALITY_ORDER.get((offer.quality or "").upper(), 9),
    )


def _best_offer(candidates: list[Offer]) -> Offer | None:
    return min(candidates, key=_offer_rank) if candidates else None


def _priority_matches(entry: str, provider: str) -> bool:
    if entry == provider:
        return True
    adapter = get_provider(entry)
    return adapter is not None and adapter.matches(provider)


def _pick_offer(available: list[Offer]) -> Offer | None:
    """Pick the best offer from a list, honouring the user's provider priority."""
    if not available:
        return None
    for entry in prefs.load().provider_priority:
        candidates = [o for o in available if _priority_matches(entry, o.provider)]
        if candidates:
            return _best_offer(candidates)
    return _best_offer(available)


def watch_offer(title_id: str, region: str) -> Offer | None:
    """Pick the best offer for a title, honouring the user's provider priority list."""
    return _pick_offer(offers(title_id, region))
