from __future__ import annotations

from simplejustwatchapi import details as jw_details
from simplejustwatchapi import offers_for_countries as jw_offers
from simplejustwatchapi import popular as jw_popular
from simplejustwatchapi import providers as jw_providers
from simplejustwatchapi import search as jw_search
from simplejustwatchapi.tuples import MediaEntry, Offer as JWOffer

from app.datasources.base import DataSource
from app.models import MediaType, Offer, Provider, Region, Title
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
        quality=offer.presentation_type or None,
        price=offer.price_value,
        currency=offer.price_currency or None,
    )


class JustWatchSource(DataSource):
    name = "justwatch"

    def search(
        self, query: str, region: str, language: str = "en", count: int = 10
    ) -> list[Title]:
        entries = jw_search(query, country=region, language=language, count=count)
        return [_entry_to_title(e) for e in entries]

    def popular(
        self, region: str, language: str = "en", count: int = 20
    ) -> list[Title]:
        entries = jw_popular(country=region, language=language, count=count)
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
                icon_url=p.icon or None,
            )
            for p in packages
        ]

    def regions(self, language: str = "en") -> list[Region]:
        return [Region(code=code, name=name) for code, name in REGIONS.items()]
