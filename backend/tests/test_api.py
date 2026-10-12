import pytest
from fastapi.testclient import TestClient

from app import prefs, service
from app.datasources.base import Filters
from app.deeplinks import play_url
from app.main import app
from app.models import (
    AppSettings,
    BrowsePage,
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
    monkeypatch.setattr(service, "watch_offer", lambda tid, region: SAMPLE_OFFER)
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
        lambda sid, region: [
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
    monkeypatch.setattr(service, "episodes", lambda sid, region: [])
    assert client.get("/api/titles/tm10/seasons").json() == []
    assert client.get("/api/titles/tm10/seasons/tss1/episodes").json() == []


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
