import json
import logging

import pytest

from app import custom_services
from app.models import Title

TITLE = Title(id="tm1", title="The Matrix", year=1999)


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


def write_py(dir_, source, stem="svc"):
    folder = dir_ / stem
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.py").write_text(source, "utf-8")


def test_embed_defaults_to_false(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is False


def test_plugin_embed_true_marks_the_offer(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "EMBED = True\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is True


def test_service_embed_field_is_respected(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}', 'embed': True}\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is True


def test_member_embed_overrides_the_plugin_default(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "EMBED = True\n"
        "MEMBERS = [\n"
        "    {'id': 'a', 'name': 'A'},\n"
        "    {'id': 'b', 'name': 'B', 'embed': False},\n"
        "    {'id': 'c', 'name': 'C', 'embed': True},\n"
        "]\n",
    )
    offers = {o.provider: o.embed for o in custom_services.offers(TITLE, "NO")}
    assert offers == {"a": True, "b": False, "c": True}


def test_member_embed_can_turn_it_on_without_plugin_flag(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "MEMBERS = [{'id': 'a', 'name': 'A', 'embed': True}]\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is True


def test_json_service_can_set_embed(services_dir):
    folder = services_dir / "plain"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(
        json.dumps(
            {
                "id": "plain",
                "name": "Plain",
                "search_url": "https://plain.test/?q={query}",
                "embed": True,
            }
        ),
        "utf-8",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is True


def test_non_bool_plugin_embed_is_ignored(services_dir, caplog):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "EMBED = 'yes'\n",
    )
    with caplog.at_level(logging.WARNING):
        [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is False
    assert "EMBED must be True or False" in caplog.text


def test_non_bool_member_embed_is_ignored(services_dir, caplog):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "MEMBERS = [{'id': 'a', 'name': 'A', 'embed': 'yes'}]\n",
    )
    with caplog.at_level(logging.WARNING):
        [offer] = custom_services.offers(TITLE, "NO")
    assert offer.embed is False
    assert "'embed' must be True or False" in caplog.text


def test_embed_survives_a_model_round_trip(services_dir):
    write_py(
        services_dir,
        "SERVICE = {'name': 'X', 'search_url': 'https://x.test/?q={query}'}\n"
        "EMBED = True\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.model_dump()["embed"] is True
