from enum import Enum

from pydantic import BaseModel, Field


class MediaType(str, Enum):
    movie = "movie"
    show = "show"
    other = "other"


class Region(BaseModel):
    code: str = Field(description="ISO 3166-1 alpha-2 country code, e.g. NO")
    name: str


class Provider(BaseModel):
    id: str
    name: str
    technical_name: str | None = None
    icon_url: str | None = None


class Offer(BaseModel):
    provider: str
    provider_name: str
    monetization: str = Field(description="FLATRATE, RENT, BUY, FREE, ADS, ...")
    url: str
    quality: str | None = None
    price: float | None = None
    currency: str | None = None


class Title(BaseModel):
    id: str
    title: str
    media_type: MediaType = MediaType.other
    year: int | None = None
    overview: str | None = None
    poster: str | None = None
    backdrop: str | None = None
    imdb_id: str | None = None
    tmdb_id: str | None = None
    offers: list[Offer] = []


class SearchResult(BaseModel):
    results: list[Title] = []


class WatchlistItem(BaseModel):
    title_id: str
    title: str
    poster: str | None = None
    added_at: str
