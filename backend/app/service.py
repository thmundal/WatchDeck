from __future__ import annotations

from app.cache import cache_get, cache_key, cache_set
from app.datasources.justwatch import JustWatchSource
from app.datasources.tmdb import TMDBSource
from app.models import Offer, Provider, Region, Title

justwatch = JustWatchSource()
tmdb = TMDBSource()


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


def search(query: str, region: str, count: int = 20) -> list[Title]:
    key = cache_key("search", region, q=query.lower(), count=count)
    cached = cache_get(key)
    if cached is None:
        cached = [t.model_dump() for t in justwatch.search(query, region, count=count)]
        cache_set(key, cached)
    return [Title(**t) for t in cached]


def popular(region: str, count: int = 20) -> list[Title]:
    key = cache_key("popular", region, count=count)
    cached = cache_get(key)
    if cached is None:
        cached = [t.model_dump() for t in justwatch.popular(region, count=count)]
        cache_set(key, cached)
    return [Title(**t) for t in cached]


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


def providers(region: str) -> list[Provider]:
    key = cache_key("providers", region)
    cached = cache_get(key)
    if cached is None:
        cached = [p.model_dump() for p in justwatch.providers(region)]
        cache_set(key, cached)
    return [Provider(**p) for p in cached]
