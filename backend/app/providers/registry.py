from __future__ import annotations

from app.providers.base import ProviderAdapter

PROVIDERS: tuple[ProviderAdapter, ...] = (
    ProviderAdapter(
        id="netflix",
        name="Netflix",
        jw_names=("netflix",),
        homepage="https://www.netflix.com",
    ),
    ProviderAdapter(
        id="disneyplus",
        name="Disney+",
        jw_names=("disneyplus",),
        homepage="https://www.disneyplus.com",
    ),
    ProviderAdapter(
        id="prime",
        name="Prime Video",
        jw_names=("amazonprimevideo", "amazon"),
        homepage="https://www.primevideo.com",
    ),
    ProviderAdapter(
        id="max",
        name="Max",
        jw_names=("max", "hbo"),
        homepage="https://www.max.com",
    ),
    ProviderAdapter(
        id="youtube",
        name="YouTube",
        jw_names=("youtube",),
        homepage="https://www.youtube.com",
    ),
    ProviderAdapter(
        id="youtubetv",
        name="YouTube TV",
        jw_names=(),
        homepage="https://tv.youtube.com",
        reserved=True,
    ),
)

_BY_ID = {p.id: p for p in PROVIDERS}


def all_providers() -> tuple[ProviderAdapter, ...]:
    return tuple(p for p in PROVIDERS if not p.reserved)


def get_provider(provider_id: str) -> ProviderAdapter | None:
    return _BY_ID.get(provider_id)


def adapter_for_jw_name(technical_name: str) -> ProviderAdapter | None:
    for provider in PROVIDERS:
        if provider.matches(technical_name):
            return provider
    return None
