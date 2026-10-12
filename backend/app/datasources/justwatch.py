from __future__ import annotations

from simplejustwatchapi import details as jw_details
from simplejustwatchapi import justwatch as jw
from simplejustwatchapi import offers_for_countries as jw_offers
from simplejustwatchapi import providers as jw_providers
from simplejustwatchapi.query import (
    parse_popular_response,
    parse_search_response,
    prepare_popular_request,
    prepare_search_request,
)
from simplejustwatchapi.tuples import MediaEntry, Offer as JWOffer

from app.datasources.base import DataSource, Filters
from app.deeplinks import play_url
from app.models import MediaType, Offer, Provider, Region, Season, Title
from app.regions_data import REGIONS


def _media_type(object_type: str) -> MediaType:
    return {
        "MOVIE": MediaType.movie,
        "SHOW": MediaType.show,
    }.get((object_type or "").upper(), MediaType.other)


def _entry_to_title(entry: MediaEntry, with_offers: bool = False) -> Title:
    backdrop = entry.backdrops[0] if entry.backdrops else None
    return Title(
        id=entry.entry_id,
        title=entry.title,
        media_type=_media_type(entry.object_type),
        year=entry.release_year or None,
        overview=entry.short_description or None,
        poster=entry.poster,
        backdrop=backdrop,
        imdb_id=entry.imdb_id,
        tmdb_id=entry.tmdb_id,
        offers=[_offer_to_model(o) for o in entry.offers] if with_offers else [],
    )


def _offer_to_model(offer: JWOffer) -> Offer:
    package = offer.package
    return Offer(
        provider=package.technical_name,
        provider_name=package.name,
        monetization=offer.monetization_type,
        url=offer.url,
        play_url=play_url(package.technical_name, offer.url),
        quality=offer.presentation_type or None,
        price=offer.price_value,
        currency=offer.price_currency or None,
    )


def _object_types(filters: Filters | None) -> list[str] | None:
    if filters and filters.object_type:
        return [filters.object_type.upper()]
    return None


class JustWatchSource(DataSource):
    name = "justwatch"

    def search(
        self,
        query: str,
        region: str,
        language: str = "en",
        count: int = 10,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]:
        request = prepare_search_request(
            title=query,
            country=region,
            language=language,
            count=count,
            best_only=True,
            offset=offset,
            providers=[filters.provider] if filters and filters.provider else None,
            min_release_year=None,
            max_release_year=None,
            object_types=_object_types(filters),
        )
        if filters and filters.genre:
            request["variables"]["searchTitlesFilter"]["genres"] = [filters.genre]
        entries = parse_search_response(jw._post_to_jw_graphql_api(request))
        return [_entry_to_title(e) for e in entries]

    def popular(
        self,
        region: str,
        language: str = "en",
        count: int = 20,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]:
        request = prepare_popular_request(
            country=region,
            language=language,
            count=count,
            best_only=True,
            offset=offset,
            providers=[filters.provider] if filters and filters.provider else None,
            min_release_year=None,
            max_release_year=None,
            object_types=_object_types(filters),
        )
        if filters and filters.genre:
            request["variables"]["popularTitlesFilter"]["genres"] = [filters.genre]
        entries = parse_popular_response(jw._post_to_jw_graphql_api(request))
        return [_entry_to_title(e) for e in entries]

    def details(
        self, title_id: str, region: str, language: str = "en"
    ) -> Title | None:
        try:
            entry = jw_details(title_id, country=region, language=language)
        except Exception:
            return None
        return _entry_to_title(entry, with_offers=True)

    def offers(
        self, title_id: str, region: str, language: str = "en"
    ) -> list[Offer]:
        result = jw_offers(title_id, {region}, language=language)
        return [_offer_to_model(o) for o in result.get(region, [])]

    def providers(
        self, region: str, language: str = "en"
    ) -> list[Provider]:
        packages = jw_providers(region)
        return [
            Provider(
                id=p.technical_name,
                name=p.name,
                technical_name=p.technical_name,
                short_code=p.short_name or None,
                icon_url=p.icon or None,
            )
            for p in packages
        ]

    def providers(
        self, region: str, language: str = "en"
    ) -> list[Provider]:
        packages = jw_providers(region)
        return [
            Provider(
                id=p.technical_name,
                name=p.name,
                technical_name=p.technical_name,
                short_code=p.short_name or None,
                icon_url=p.icon or None,
            )
            for p in packages
        ]

    def seasons(
        self, title_id: str, region: str, language: str = "en"
    ) -> list[Season]:
        try:
            entries = jw.seasons(title_id, country=region, language=language)
        except Exception:
            return []
        return [
            Season(
                id=s.entry_id,
                title=s.title or f"Season {s.season_number or '?'}",
                season_number=s.season_number,
                episode_count=s.total_episode_count,
                poster=s.poster,
            )
            for s in entries
        ]

    def episodes(
        self, season_id: str, region: str, language: str = "en"
    ) -> list[dict]:
        """Raw episode dicts, including offers, for the caller to enrich."""
        try:
            entries = jw.episodes(season_id, country=region, language=language)
        except Exception:
            return []
        return [
            {
                "id": e.episode_id,
                "title": e.title or f"Episode {e.episode_number or '?'}",
                "season_number": e.season_number,
                "episode_number": e.episode_number,
                "overview": e.short_description or None,
                "runtime_minutes": e.runtime_minutes,
                "offers": [_offer_to_model(o) for o in e.offers],
            }
            for e in entries
        ]

    def regions(self, language: str = "en") -> list[Region]:
        return [Region(code=code, name=name) for code, name in REGIONS.items()]
