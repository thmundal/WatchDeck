import json
import os
from pathlib import Path

import pytest

from app import custom_services
from app.models import Title

TITLE = Title(id="ts1", title="MobLand", year=2025, media_type="show")

COLLECTION = """
SERVICE = {
    "name": "Example Library",
    "search_url": "https://library.example.com/api/search?q={query}",
    "query": "{title}",
    "monetization": "Library",
}
FETCH = "json"
MEMBERS = [
    {"id": "example-one", "name": "Example One",
     "movie_url": "https://one.example.com/{kind}/{id}",
     "show_url": "https://one.example.com/{kind}/{id}/{season}/{episode}"},
    {"id": "example-two", "name": "Example Two",
     "movie_url": "https://two.example.com/embed/{kind}/{id}",
     "show_url": "https://two.example.com/embed/{kind}/{id}/{season}/{episode}"},
]
def get_url(title, region, default_url, service, response, member,
            season=None, episode=None, episode_title=None):
    if response is None:
        return None
    for hit in response["results"]:
        if hit["title"].lower() != title.title.lower():
            continue
        kind = "tv" if hit.get("media_type") == "tv" else "movie"
        template = member["show_url"] if episode is not None else member["movie_url"]
        return template.format(kind=kind, id=hit["id"], season=season, episode=episode)
    return None
"""

HIT = {"results": [{"title": "MobLand", "media_type": "tv", "id": 247718}]}


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def search(monkeypatch):
    monkeypatch.setattr(custom_services, "_fetch_payload", lambda *a, **k: HIT)
    return HIT


def write_collection(dir_, source=COLLECTION, stem="example-library"):
    folder = dir_ / stem
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.py").write_text(source, "utf-8")


def test_collection_yields_one_offer_per_member(services_dir, search):
    write_collection(services_dir)
    offers = custom_services.offers(TITLE, "NO")
    assert [o.provider for o in offers] == ["example-one", "example-two"]
    assert [o.provider_name for o in offers] == ["Example One", "Example Two"]
    assert offers[0].url == "https://one.example.com/tv/247718"
    assert offers[1].url == "https://two.example.com/embed/tv/247718"
    assert all(o.resolved for o in offers)


def test_members_share_the_group_label(services_dir, search):
    write_collection(services_dir)
    assert {o.monetization for o in custom_services.offers(TITLE, "NO")} == {"Library"}


def test_episode_lookup_passes_season_and_episode_per_member(services_dir, search):
    write_collection(services_dir)
    offers = custom_services.offers(TITLE, "NO", episode={"season": 2, "episode": 7})
    assert [o.url for o in offers] == [
        "https://one.example.com/tv/247718/2/7",
        "https://two.example.com/embed/tv/247718/2/7",
    ]


def test_providers_returns_members_not_the_collection(services_dir, search):
    write_collection(services_dir)
    assert [(p.id, p.name) for p in custom_services.providers("NO")] == [
        ("example-one", "Example One"),
        ("example-two", "Example Two"),
    ]


def test_collection_is_not_itself_a_provider(services_dir, search):
    write_collection(services_dir)
    assert all(p.id != "example-library" for p in custom_services.providers("NO"))


def test_unreachable_search_falls_back_to_shared_link_per_member(services_dir, monkeypatch):
    monkeypatch.setattr(custom_services, "_fetch_payload", lambda *a, **k: None)
    write_collection(services_dir)
    offers = custom_services.offers(TITLE, "NO")
    assert [o.provider for o in offers] == ["example-one", "example-two"]
    assert all(o.url == "https://library.example.com/api/search?q=MobLand" for o in offers)
    assert not any(o.resolved for o in offers)


def test_collection_without_hook_is_search_links(services_dir, search):
    write_collection(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n"
        "MEMBERS = [{'id': 'a', 'name': 'A'}, {'id': 'b', 'name': 'B'}]\n",
    )
    offers = custom_services.offers(TITLE, "NO")
    assert sorted(o.provider for o in offers) == ["a", "b"]
    assert all(not o.resolved for o in offers)


def test_member_id_must_be_a_slug(services_dir):
    write_collection(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n"
        "MEMBERS = [{'id': 'Not A Slug', 'name': 'A'}]\n",
    )
    assert custom_services.load() == []


def test_duplicate_member_ids_are_rejected(services_dir):
    write_collection(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n"
        "MEMBERS = [{'id': 'a', 'name': 'A'}, {'id': 'a', 'name': 'B'}]\n",
    )
    assert custom_services.load() == []


def test_member_id_cannot_shadow_a_builtin_provider(services_dir):
    write_collection(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n"
        "MEMBERS = [{'id': 'netflix', 'name': 'Netflix'}]\n",
    )
    assert custom_services.load() == []


def test_json_services_cannot_define_members(services_dir):
    folder = services_dir / "plain"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(
        json.dumps(
            {
                "id": "plain",
                "name": "Plain",
                "search_url": "https://plain.tv/?q={query}",
                "members": [{"id": "nope", "name": "Nope"}],
            }
        ),
        "utf-8",
    )
    [service] = custom_services.load()
    assert service.members == []
    assert [o.provider for o in custom_services.offers(TITLE, "NO")] == ["plain"]


def test_members_are_not_written_to_json(services_dir):
    folder = services_dir / "plain"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(
        json.dumps({"id": "plain", "name": "Plain", "search_url": "https://plain.tv/?q={query}"}),
        "utf-8",
    )
    [service] = custom_services.load()
    custom_services.write(service)
    on_disk = json.loads((folder / "service.json").read_text("utf-8"))
    assert "members" not in on_disk


def test_duplicate_provider_ids_across_services_are_deduped(services_dir, search):
    write_collection(services_dir)
    folder = services_dir / "example-one"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(
        json.dumps(
            {
                "id": "example-one",
                "name": "Example One (leftover)",
                "search_url": "https://leftover.example.com/?q={query}",
            }
        ),
        "utf-8",
    )
    ids = [p.id for p in custom_services.providers("NO")]
    assert ids.count("example-one") == 1
    assert ids == ["example-one", "example-two"]


def test_shipped_example_collection_works(services_dir, search):
    example = (
        Path(custom_services.__file__).resolve().parent.parent
        / "plugins"
        / "example-collection"
        / "service.py.example"
    )
    write_collection(services_dir, example.read_text("utf-8"), stem="example-library")
    movie = custom_services.offers(TITLE, "NO")
    episode = custom_services.offers(TITLE, "NO", episode={"season": 1, "episode": 3})
    assert [o.provider for o in movie] == ["example-one", "example-two"]
    assert movie[0].url == "https://one.example.com/tv/247718"
    assert episode[0].url == "https://one.example.com/tv/247718/1/3"
