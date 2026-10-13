import json

import pytest
from fastapi.testclient import TestClient

from app import custom_services, prefs, service
from app.datasources.base import Filters
from app.deeplinks import play_url
from app.main import app
from app.models import (
    AppSettings,
    BrowsePage,
    CustomService,
    Episode,
    Genre,
    MediaType,
    Offer,
    Provider,
    Region,
    Row,
    Season,
    Title,
    Trailer,
)

SAMPLE = Title(
    id="tm10",
    title="The Matrix",
    media_type=MediaType.movie,
    year=1999,
    poster="https://example.test/poster.jpg",
)

SAMPLE_OFFER = Offer(
    provider="netflix",
    provider_name="Netflix",
    monetization="FLATRATE",
    url="https://www.netflix.com/title/1",
)


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(service, "regions", lambda: [Region(code="NO", name="Norway")])
    monkeypatch.setattr(
        service, "rows", lambda region, filters=None: [Row(id="trending", title="Trending", items=[SAMPLE])]
    )
    monkeypatch.setattr(service, "popular", lambda region, filters=None, count=20: [SAMPLE])
    monkeypatch.setattr(service, "search", lambda q, region, filters=None, count=20: [SAMPLE])
    monkeypatch.setattr(service, "genres", lambda: [Genre(code="act", name="Action")])
    monkeypatch.setattr(
        service,
        "providers",
        lambda region: [Provider(id="netflix", name="Netflix", short_code="nfx")],
    )
    monkeypatch.setattr(
        service,
        "provider_map",
        lambda region: {
            "netflix": Provider(
                id="netflix", name="Netflix", technical_name="netflix", short_code="nfx", available=True
            )
        },
    )
    monkeypatch.setattr(
        service,
        "available_providers",
        lambda region: [Provider(id="netflix", name="Netflix", short_code="nfx")]
        + custom_services.providers(region),
    )
    monkeypatch.setattr(service, "title_details", lambda tid, region: SAMPLE)
    monkeypatch.setattr(service, "offers", lambda tid, region: [SAMPLE_OFFER])
    monkeypatch.setattr(
        service,
        "trailer",
        lambda tid, region: Trailer(
            video_id="abc12345678",
            embed_url="https://www.youtube.com/embed/abc12345678",
            watch_url="https://www.youtube.com/watch?v=abc12345678",
        ),
    )
    monkeypatch.setattr(service, "watch_offer", lambda tid, region, prefer=None: SAMPLE_OFFER)
    monkeypatch.setattr(
        service,
        "browse",
        lambda region, filters=None, count=60, offset=0, query=None: BrowsePage(
            items=[SAMPLE], offset=offset, count=count, has_more=True
        ),
    )
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_regions(client):
    assert client.get("/api/regions").json()[0]["code"] == "NO"


def test_genres(client):
    assert client.get("/api/genres").json()[0] == {"code": "act", "name": "Action"}


def test_providers(client):
    data = client.get("/api/providers", params={"region": "NO"}).json()
    assert data[0]["id"] == "netflix"


def test_rows(client):
    data = client.get("/api/rows", params={"region": "NO"}).json()
    assert data[0]["id"] == "trending"
    assert data[0]["items"][0]["title"] == "The Matrix"


def test_rows_passes_filters(client, monkeypatch):
    captured = {}

    def fake_resolve(region, type=None, provider=None, genre=None):
        captured["args"] = (region, type, provider, genre)
        return Filters(object_type="MOVIE", provider="nfx", genre="act")

    def fake_rows(region, filters=None):
        captured["filters"] = filters
        return [Row(id="results", title="Results", items=[SAMPLE])]

    monkeypatch.setattr(service, "resolve_filters", fake_resolve)
    monkeypatch.setattr(service, "rows", fake_rows)

    resp = client.get(
        "/api/rows", params={"region": "NO", "type": "movie", "provider": "netflix", "genre": "act"}
    )
    assert resp.status_code == 200
    assert captured["filters"].object_type == "MOVIE"
    assert captured["filters"].provider == "nfx"
    assert captured["filters"].genre == "act"


def test_genre_code_detection():
    assert service.genre_code_for("Comedy") == "cmy"
    assert service.genre_code_for("science fiction") == "scf"
    assert service.genre_code_for("Tom Hanks") is None


def test_netflix_deeplink_rewrites_title_to_watch():
    assert (
        play_url("netflix", "https://www.netflix.com/title/81611854")
        == "https://www.netflix.com/watch/81611854"
    )
    assert (
        play_url("netflix", "https://www.netflix.com/no/title/81611854")
        == "https://www.netflix.com/watch/81611854"
    )


def test_deeplink_leaves_unknown_providers_untouched():
    url = "https://play.hbomax.com/video/watch/abc"
    assert play_url("max", url) == url


def test_browse_paginates(client, monkeypatch):
    captured = {}

    def fake_browse(region, filters=None, count=60, offset=0, query=None):
        captured["args"] = (region, count, offset)
        captured["query"] = query
        return BrowsePage(items=[SAMPLE], offset=offset, count=count, has_more=True)

    monkeypatch.setattr(service, "browse", fake_browse)

    data = client.get(
        "/api/browse",
        params={"region": "NO", "provider": "netflix", "count": 40, "offset": 80, "q": "tom hanks"},
    ).json()
    assert data["has_more"] is True
    assert data["items"][0]["title"] == "The Matrix"
    assert captured["args"] == ("NO", 40, 80)
    assert captured["query"] == "tom hanks"


def test_search_requires_query(client):
    assert client.get("/api/search").status_code == 422
    data = client.get("/api/search", params={"q": "matrix", "region": "NO"}).json()
    assert len(data) == 1


def test_title_and_offers(client):
    assert client.get("/api/titles/tm10", params={"region": "NO"}).json()["id"] == "tm10"
    offers = client.get("/api/titles/tm10/offers", params={"region": "NO"}).json()
    assert offers[0]["provider"] == "netflix"


def test_trailer(client):
    data = client.get("/api/titles/tm10/trailer", params={"region": "NO"}).json()
    assert data["provider"] == "youtube"
    assert data["embed_url"].endswith("abc12345678")


def test_watch(client):
    data = client.get("/api/titles/tm10/watch", params={"region": "NO"}).json()
    assert data["provider"] == "netflix"


def test_settings_roundtrip(client, monkeypatch):
    store = {"provider_priority": []}
    monkeypatch.setattr(prefs, "load", lambda: AppSettings.model_validate(store))
    monkeypatch.setattr(
        prefs, "save", lambda s: (store.update(s.model_dump()), s)[1]
    )
    assert client.get("/api/settings").json() == {"provider_priority": []}
    resp = client.put("/api/settings", json={"provider_priority": ["netflix", "max"]})
    assert resp.status_code == 200
    assert client.get("/api/settings").json()["provider_priority"] == ["netflix", "max"]


def test_title_not_found(client, monkeypatch):
    monkeypatch.setattr(service, "title_details", lambda tid, region: None)
    assert client.get("/api/titles/missing").status_code == 404


def test_seasons_and_episodes(client, monkeypatch):
    monkeypatch.setattr(
        service,
        "seasons",
        lambda tid, region: [
            Season(id="tss1", title="Season 1", season_number=1, episode_count=2)
        ],
    )
    monkeypatch.setattr(
        service,
        "episodes",
        lambda tid, sid, region, prefer=None: [
            Episode(
                id="tse1",
                title="Pilot",
                season_number=1,
                episode_number=1,
                overview="A very good start.",
                runtime_minutes=58,
                offer=SAMPLE_OFFER,
            )
        ],
    )

    seasons = client.get("/api/titles/tm10/seasons", params={"region": "NO"}).json()
    assert seasons[0]["id"] == "tss1"
    assert seasons[0]["episode_count"] == 2

    episodes = client.get(
        "/api/titles/tm10/seasons/tss1/episodes", params={"region": "NO"}
    ).json()
    assert len(episodes) == 1
    assert episodes[0]["episode_number"] == 1
    assert episodes[0]["overview"] == "A very good start."
    assert episodes[0]["offer"]["provider"] == "netflix"


def test_seasons_empty_for_movies(client, monkeypatch):
    monkeypatch.setattr(service, "seasons", lambda tid, region: [])
    monkeypatch.setattr(service, "episodes", lambda tid, sid, region, prefer=None: [])
    assert client.get("/api/titles/tm10/seasons").json() == []
    assert client.get("/api/titles/tm10/seasons/tss1/episodes").json() == []


def test_watch_and_episodes_forward_the_provider(client, monkeypatch):
    seen = {}

    def fake_watch(tid, region, prefer=None):
        seen["watch"] = prefer
        return SAMPLE_OFFER

    def fake_episodes(tid, sid, region, prefer=None):
        seen["episodes"] = prefer
        return []

    monkeypatch.setattr(service, "watch_offer", fake_watch)
    monkeypatch.setattr(service, "episodes", fake_episodes)

    client.get("/api/titles/tm10/watch", params={"region": "NO", "provider": "custom-tv"})
    client.get(
        "/api/titles/tm10/seasons/tss1/episodes",
        params={"region": "NO", "provider": "custom-tv"},
    )
    assert seen == {"watch": "custom-tv", "episodes": "custom-tv"}


def test_episodes_use_provider_priority(monkeypatch):
    store = {"provider_priority": ["skyshowtime"]}
    monkeypatch.setattr(prefs, "load", lambda: AppSettings.model_validate(store))

    offers = [
        SAMPLE_OFFER.model_copy(),
        Offer(
            provider="skyshowtime",
            provider_name="SkyShowtime",
            monetization="FLATRATE",
            url="https://www.skyshowtime.com/no/stream/tv/x",
        ),
    ]
    assert service._pick_offer(offers).provider == "skyshowtime"
    assert service._pick_offer([]) is None
    assert service._pick_offer([SAMPLE_OFFER]).provider == "netflix"


def test_pick_offer_prefers_quality_over_stronger_priority():
    offers = [
        SAMPLE_OFFER.model_copy(),
        Offer(
            provider="netflix",
            provider_name="Netflix",
            monetization="FLATRATE",
            url="https://www.netflix.com/title/1",
            quality="4K",
        ),
    ]
    assert service._pick_offer(offers).quality == "4K"


def test_watchlist_flow(client):
    assert client.get("/api/watchlist").json() == []
    created = client.post(
        "/api/watchlist",
        json={"title_id": "tm10", "title": "The Matrix", "poster": "p.jpg"},
    )
    assert created.status_code == 201
    assert len(client.get("/api/watchlist").json()) == 1
    assert client.delete("/api/watchlist/tm10").status_code == 204
    assert client.get("/api/watchlist").json() == []


CUSTOM = CustomService(
    id="example-tv",
    name="Example TV",
    search_url="https://example.tv/search?q={query}",
)


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def no_cache(monkeypatch):
    """Stop service.offers from reading/writing the shared SQLite cache."""
    monkeypatch.setattr(service, "cache_get", lambda key: None)
    monkeypatch.setattr(service, "cache_set", lambda key, value: None)
    monkeypatch.setattr(
        service,
        "title_details",
        lambda tid, region: Title(id="tm10", title="The Matrix", year=1999),
    )
    monkeypatch.setattr(service.justwatch, "offers", lambda tid, region: [SAMPLE_OFFER.model_copy()])
    monkeypatch.setattr(
        prefs, "load", lambda: AppSettings(provider_priority=[])
    )


def _service(**updates) -> CustomService:
    return CUSTOM.model_copy(update=updates)


def test_offers_merge_custom_services(services_dir, no_cache):
    custom_services.write(CUSTOM)
    merged = service.offers("tm10", "NO")
    assert [o.provider for o in merged] == ["netflix", "example-tv"]
    assert merged[1].url == "https://example.tv/search?q=The+Matrix"


def test_custom_service_wins_when_prioritised(services_dir, no_cache, monkeypatch):
    custom_services.write(CUSTOM)
    monkeypatch.setattr(
        prefs, "load", lambda: AppSettings(provider_priority=["example-tv"])
    )
    assert service.watch_offer("tm10", "NO").provider == "example-tv"


def test_custom_service_loses_to_real_offer_without_priority(services_dir, no_cache):
    custom_services.write(CUSTOM)
    assert service.watch_offer("tm10", "NO").provider == "netflix"


def test_custom_service_ranks_below_every_known_monetization(services_dir, no_cache):
    custom_services.write(CUSTOM)
    for monetization in ("FLATRATE", "FREE", "ADS", "RENT", "BUY"):
        offers = [
            Offer(
                provider=monetization,
                provider_name=monetization,
                monetization=monetization,
                url=f"https://{monetization}.test",
            ),
            *custom_services.offers(
                Title(id="x", title="The Matrix", year=1999), "NO"
            ),
        ]
        assert service._pick_offer(offers).provider == monetization


def test_custom_service_region_gate(services_dir, no_cache):
    custom_services.write(_service(region="SE"))
    assert [o.provider for o in service.offers("tm10", "NO")] == ["netflix"]
    assert [o.provider for o in service.offers("tm10", "SE")] == [
        "netflix",
        "example-tv",
    ]


def test_custom_query_templates_are_encoded():
    service_only = CUSTOM.model_copy(update={"query": "{title}"})
    both = CUSTOM.model_copy(update={"query": "{title} {year}"})
    matrix = Title(id="x", title="The Matrix", year=1999)
    undated = Title(id="x", title="Untitled: A Movie")

    assert custom_services._build_query(service_only, matrix) == "The+Matrix"
    assert custom_services._build_query(both, matrix) == "The+Matrix+1999"
    # no year must not leave a dangling space or a stray %20
    assert custom_services._build_query(both, undated) == "Untitled%3A+A+Movie"

    assert custom_services._offer_for(both, matrix).url == (
        "https://example.tv/search?q=The+Matrix+1999"
    )


def test_custom_validation_rejects_bad_definitions():
    for bad in (
        CUSTOM.model_copy(update={"id": "Bad Id"}),
        CUSTOM.model_copy(update={"name": ""}),
        CUSTOM.model_copy(update={"search_url": "https://example.tv/s?q="}),
        CUSTOM.model_copy(update={"search_url": "ftp://example.tv/s?q={query}"}),
        CUSTOM.model_copy(
            update={"search_url": "https://e.tv/s?q={query}&x={oops}"}
        ),
        CUSTOM.model_copy(update={"query": "{title} {nope}"}),
        CUSTOM.model_copy(update={"region": "norway"}),
        CUSTOM.model_copy(update={"id": "netflix"}),
    ):
        with pytest.raises(ValueError):
            custom_services.validate(bad)


def test_custom_services_only_in_available_providers(client, services_dir):
    custom_services.write(CUSTOM)
    listed = [p["id"] for p in client.get("/api/providers", params={"region": "NO"}).json()]
    available = [
        p["id"]
        for p in client.get("/api/providers", params={"region": "NO", "all": "true"}).json()
    ]
    assert "example-tv" not in listed
    assert "example-tv" in available
def test_custom_services_crud_endpoints(client, services_dir):
    empty = client.get("/api/custom-services").json()
    assert empty == []

    created = client.post("/api/custom-services", json=CUSTOM.model_dump())
    assert created.status_code == 201
    assert (services_dir / "example-tv" / "service.json").exists()

    duplicate = client.post("/api/custom-services", json=CUSTOM.model_dump())
    assert duplicate.status_code == 409

    listed = client.get("/api/custom-services").json()
    assert [s["name"] for s in listed] == ["Example TV"]

    # id is immutable, everything else is editable
    renamed = client.put(
        "/api/custom-services/example-tv",
        json=CUSTOM.model_copy(update={"name": "Example TV+"}).model_dump(),
    )
    assert renamed.json()["name"] == "Example TV+"

    re_ided = client.put(
        "/api/custom-services/example-tv",
        json=CUSTOM.model_copy(update={"id": "other-id"}).model_dump(),
    )
    assert re_ided.status_code == 422

    missing = client.put(
        "/api/custom-services/nope", json=CUSTOM.model_dump()
    )
    assert missing.status_code == 404

    bad = client.post(
        "/api/custom-services",
        json=CUSTOM.model_copy(update={"id": "ok", "search_url": "https://x.tv/?q=1"}).model_dump(),
    )
    assert bad.status_code == 422

    assert client.delete("/api/custom-services/example-tv").status_code == 204
    assert client.get("/api/custom-services").json() == []
    assert client.delete("/api/custom-services/example-tv").status_code == 404


def test_custom_services_skip_malformed_files(client, services_dir):
    broken = services_dir / "broken"
    broken.mkdir()
    (broken / "service.json").write_text("{ not json", "utf-8")
    bad_shape = services_dir / "bad-shape"
    bad_shape.mkdir()
    (bad_shape / "service.json").write_text('{"id": "x"}', "utf-8")
    good = services_dir / "example-tv"
    good.mkdir()
    (good / "service.json").write_text(json.dumps(CUSTOM.model_dump()), "utf-8")
    names = [s["name"] for s in client.get("/api/custom-services").json()]
    assert names == ["Example TV"]
