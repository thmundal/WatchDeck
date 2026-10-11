import pytest
from fastapi.testclient import TestClient

from app import service
from app.main import app
from app.models import MediaType, Offer, Region, Title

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
    monkeypatch.setattr(service, "popular", lambda region, count=20: [SAMPLE])
    monkeypatch.setattr(service, "search", lambda q, region, count=20: [SAMPLE])
    monkeypatch.setattr(service, "title_details", lambda tid, region: SAMPLE)
    monkeypatch.setattr(service, "offers", lambda tid, region: [SAMPLE_OFFER])
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/api/health").json()["status"] == "ok"


def test_regions(client):
    data = client.get("/api/regions").json()
    assert data[0]["code"] == "NO"


def test_rows(client):
    data = client.get("/api/rows", params={"region": "NO"}).json()
    assert data[0]["title"] == "The Matrix"


def test_search_requires_query(client):
    assert client.get("/api/search").status_code == 422
    data = client.get("/api/search", params={"q": "matrix", "region": "NO"}).json()
    assert len(data) == 1


def test_title_and_offers(client):
    title = client.get("/api/titles/tm10", params={"region": "NO"}).json()
    assert title["id"] == "tm10"
    offers = client.get("/api/titles/tm10/offers", params={"region": "NO"}).json()
    assert offers[0]["provider"] == "netflix"


def test_title_not_found(client, monkeypatch):
    monkeypatch.setattr(service, "title_details", lambda tid, region: None)
    assert client.get("/api/titles/missing").status_code == 404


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
