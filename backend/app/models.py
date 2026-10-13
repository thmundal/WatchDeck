from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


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
    short_code: str | None = None
    icon_url: str | None = None
    available: bool = True


class Genre(BaseModel):
    code: str
    name: str


class Offer(BaseModel):
    provider: str
    provider_name: str
    monetization: str = Field(description="FLATRATE, RENT, BUY, FREE, ADS, ...")
    url: str
    play_url: str | None = Field(
        default=None, description="Best-effort deep link straight to the player"
    )
    quality: str | None = None
    price: float | None = None
    currency: str | None = None
    resolved: bool = Field(
        default=False,
        description="True when a custom service's get_url() chose this URL",
    )
    embed: bool = Field(
        default=False,
        description=(
            "True when this offer should play in an embedded player on the title "
            "page instead of navigating to the service"
        ),
    )


class Trailer(BaseModel):
    provider: str = "youtube"
    video_id: str
    embed_url: str
    watch_url: str


class AppSettings(BaseModel):
    provider_priority: list[str] = Field(
        default_factory=list,
        description="Ordered provider technical names to prefer when watching",
    )


class Member(BaseModel):
    """One provider inside a collection plugin.

    A collection is a single `.py` plugin that searches once and fans out to
    several similarly-shaped services. Each member becomes its own provider and
    its own offer, so it can be ranked in Settings → Preferred order. Any extra
    key you put on a member (URL templates, etc.) is kept and handed to the
    plugin's `get_url` as the `member` dict.
    """

    model_config = ConfigDict(extra="allow")

    id: str = Field(description="Provider id; this is what provider_priority refers to")
    name: str = Field(description="Display name on the button")


class CustomService(BaseModel):
    """A streaming service watchdeck knows nothing about from JustWatch.

    Each entry is a template for building a search link, because there is no
    availability data for the service: watchdeck cannot claim a title is on it,
    only offer to look it up.
    """

    id: str = Field(description="Slug used as the provider id and the filename")
    name: str = Field(description="Display name, e.g. 'Example TV'")
    search_url: str = Field(
        description="Search URL template; must contain the {query} placeholder"
    )
    query: str = Field(
        default="{title}",
        description="Query template: {title} and {year} are substituted",
    )
    region: str | None = Field(
        default=None, description="2-letter region code, or null for all regions"
    )
    monetization: str = Field(
        default="CUSTOM",
        description=(
            "Grouping label and offer ranking. Anything other than "
            "FLATRATE/FREE/ADS/RENT/BUY ranks last and is shown under its own "
            "heading, so use a word here to label it (e.g. 'Library', 'Search')"
        ),
    )
    quality: str | None = None
    homepage: str | None = None
    embed: bool = Field(
        default=False,
        description=(
            "Play this service's offers in an embedded player on the title page. "
            "A plugin can set EMBED in code instead; a collection member can "
            "override per member with an 'embed' key"
        ),
    )
    members: list[Member] = Field(
        default_factory=list,
        description=(
            "Collection members, from a plugin's MEMBERS list. When set, each "
            "member becomes its own provider and offer. Python-only."
        ),
    )
    source: Literal["json", "python"] = Field(
        default="json",
        description="'python' when the service is defined by SERVICE in <id>.py; read-only in the UI",
    )


class Season(BaseModel):
    id: str
    title: str
    season_number: int | None = None
    episode_count: int | None = None
    poster: str | None = None


class Episode(BaseModel):
    id: str
    title: str
    season_number: int | None = None
    episode_number: int | None = None
    overview: str | None = None
    runtime_minutes: int | None = None
    offer: Offer | None = None


class MediaEntry(BaseModel):
    entry_id: str
    title: str
    short_description: str | None = None
    poster: str | None = None
    total_episode_count: int | None = None
    season_number: int | None = None
    episode_number: int | None = None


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


class Row(BaseModel):
    id: str
    title: str
    items: list[Title] = []


class BrowsePage(BaseModel):
    items: list[Title] = []
    offset: int = 0
    count: int = 0
    has_more: bool = False
