from types import SimpleNamespace

import pytest

from app import cache


@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    db = tmp_path / "test.db"
    settings = SimpleNamespace(db_path=db, cache_ttl_seconds=3600)
    monkeypatch.setattr(cache, "get_settings", lambda: settings)
    cache.init_db()
    return db


def test_cache_key_is_order_independent():
    a = cache.cache_key("search", "NO", q="matrix", count=5)
    b = cache.cache_key("search", "NO", count=5, q="matrix")
    assert a == b


def test_cache_roundtrip(temp_db):
    cache.cache_set("k", {"value": 42})
    assert cache.cache_get("k") == {"value": 42}
    assert cache.cache_get("missing") is None


def test_watchlist_roundtrip(temp_db):
    assert cache.watchlist_all() == []
    item = cache.watchlist_add("tm1", "The Matrix", "poster.jpg")
    assert item["title_id"] == "tm1"
    assert len(cache.watchlist_all()) == 1
    assert cache.watchlist_remove("tm1") is True
    assert cache.watchlist_remove("tm1") is False
