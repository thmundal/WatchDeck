from abc import ABC, abstractmethod
from dataclasses import dataclass

from app.models import Offer, Provider, Region, Title


@dataclass(frozen=True)
class Filters:
    """Optional filters passed through to a data source."""

    object_type: str | None = None  # "MOVIE" or "SHOW"
    provider: str | None = None  # JustWatch package short code, e.g. "nfx"
    genre: str | None = None  # JustWatch genre code, e.g. "act"


class DataSource(ABC):
    name: str = "base"

    @abstractmethod
    def search(
        self,
        query: str,
        region: str,
        language: str = "en",
        count: int = 10,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]: ...

    @abstractmethod
    def popular(
        self,
        region: str,
        language: str = "en",
        count: int = 20,
        filters: Filters | None = None,
        offset: int = 0,
    ) -> list[Title]: ...

    @abstractmethod
    def details(
        self, title_id: str, region: str, language: str = "en"
    ) -> Title | None: ...

    @abstractmethod
    def offers(
        self, title_id: str, region: str, language: str = "en"
    ) -> list[Offer]: ...

    @abstractmethod
    def providers(
        self, region: str, language: str = "en"
    ) -> list[Provider]: ...

    @abstractmethod
    def regions(self, language: str = "en") -> list[Region]: ...
