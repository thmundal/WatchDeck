from abc import ABC, abstractmethod

from app.models import Offer, Provider, Region, Title


class DataSource(ABC):
    name: str = "base"

    @abstractmethod
    def search(
        self, query: str, region: str, language: str = "en", count: int = 10
    ) -> list[Title]: ...

    @abstractmethod
    def popular(
        self, region: str, language: str = "en", count: int = 20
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
