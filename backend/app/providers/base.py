from __future__ import annotations

from dataclasses import dataclass, field

from app.models import Offer


@dataclass(frozen=True)
class ProviderAdapter:
    id: str
    name: str
    jw_names: tuple[str, ...]
    homepage: str
    reserved: bool = False
    icon: str | None = field(default=None)

    def matches(self, technical_name: str) -> bool:
        return technical_name in self.jw_names

    def deeplink(self, offer: Offer) -> str:
        return offer.url
