from __future__ import annotations

import httpx2

from app.config import get_settings
from app.datasources.base import DataSource, Filters
from app.models import MediaType, Offer, Provider, Region, Title
from app.regions_data import REGIONS

TMDB_API = "https://api.themoviedb.org/3"
TMDB_IMAGE = "https://image.tmdb.org/t/p/w500"


class TMDBSource(DataSource):
    name = "tmdb"

    def __init__(self) -> None:
        self.api_key = get_settings().tmdb_api_key
        self.timeout = get_settings().http_timeout_seconds

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def _get(self, path: str, **params) -> dict:
        params.setdefault("language", "en-US")
        resp = httpx2.get(
            f"{TMDB_API}{path}",
            params=params,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Accept": "application/json",
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    def search(
        self,
        query: str,
        region: str,
        language: str = "en",
        count: int = 10,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]:
        if not self.available:
            return []
        data = self._get("/search/multi", query=query, include_adult=True)
        return [self._to_title(r) for r in data.get("results", [])[:count]]

    def popular(
        self,
        region: str,
        language: str = "en",
        count: int = 20,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]:
        if not self.available:
            return []
        data = self._get("/trending/all/week")
        return [self._to_title(r) for r in data.get("results", [])[:count]]

    def details(
        self, title_id: str, region: str, language: str = "en"
    ) -> Title | None:
        if not self.available:
            return None
        return None

    def offers(
        self, title_id: str, region: str, language: str = "en"
    ) -> list[Offer]:
        return []

    def providers(
        self, region: str, language: str = "en"
    ) -> list[Provider]:
        if not self.available:
            return []
        data = self._get("/watch/providers/movie", watch_region=region)
        return [
            Provider(
                id=str(p["provider_id"]),
                name=p["provider_name"],
                icon_url=TMDB_IMAGE + p["logo_path"] if p.get("logo_path") else None,
            )
            for p in data.get("results", [])
        ]

    def regions(self, language: str = "en") -> list[Region]:
        if self.available:
            try:
                data = self._get("/watch/providers/regions")
                return [
                    Region(code=r["iso_3166_1"], name=r["english_name"])
                    for r in data.get("results", [])
                ]
            except Exception:
                pass
        return [Region(code=code, name=name) for code, name in REGIONS.items()]

    def _to_title(self, r: dict) -> Title:
        media_type = {
            "movie": MediaType.movie,
            "tv": MediaType.show,
        }.get(r.get("media_type", ""), MediaType.other)
        year = None
        if r.get("release_date"):
            year = int(r["release_date"][:4] or 0) or None
        elif r.get("first_air_date"):
            year = int(r["first_air_date"][:4] or 0) or None
        poster = r.get("poster_path")
        backdrop = r.get("backdrop_path")
        return Title(
            id=f"tmdb:{r.get('id')}",
            title=r.get("title") or r.get("name") or "",
            media_type=media_type,
            year=year,
            overview=r.get("overview") or None,
            poster=TMDB_IMAGE + poster if poster else None,
            backdrop=TMDB_IMAGE + backdrop if backdrop else None,
            tmdb_id=str(r.get("id")) if r.get("id") else None,
        )
