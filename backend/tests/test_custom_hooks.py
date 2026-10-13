import json
import logging
import os

import pytest
from fastapi.testclient import TestClient

from app import custom_services
from app.main import app
from app.models import CustomService, Title

TITLE = Title(id="tm10", title="The Matrix", year=1999)

BASE = {
    "id": "example-tv",
    "name": "Example TV",
    "search_url": "https://example.tv/search?q={query}",
    "query": "{title} {year}",
}


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def client(services_dir):
    with TestClient(app) as c:
        yield c


def write_json(dir_, data=BASE):
    folder = dir_ / data["id"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(json.dumps(data), "utf-8")


def write_py(dir_, service_id, source, stem="service"):
    folder = dir_ / service_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{stem}.py"
    path.write_text(source, "utf-8")
    return path


def bump(path):
    """Force a distinct mtime so the module cache notices the edit."""
    st = path.stat()
    os.utime(path, ns=(st.st_atime_ns + 2_000_000_000, st.st_mtime_ns + 2_000_000_000))


def test_get_url_hook_replaces_the_template(services_dir):
    write_json(services_dir)
    write_py(
        services_dir,
        "example-tv",
        "def get_url(title, region, default_url, service):\n"
        "    return default_url.replace('/search?q=', '/watch/')\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/watch/The+Matrix+1999"
    assert offer.play_url == offer.url


def test_hook_receives_title_region_and_default(services_dir):
    write_json(services_dir)
    write_py(
        services_dir,
        "example-tv",
        "seen = {}\n"
        "def get_url(title, region, default_url, service):\n"
        "    return f'https://x.tv/{title.title}/{region}/{service.id}/{title.year}'\n",
    )
    [offer] = custom_services.offers(TITLE, "SE")
    assert offer.url == "https://x.tv/The Matrix/SE/example-tv/1999"


def test_hook_returning_none_keeps_template(services_dir):
    write_json(services_dir)
    write_py(services_dir, "example-tv", "def get_url(*a, **k):\n    return None\n")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"


def test_hook_raising_falls_back_and_logs(services_dir, caplog):
    write_json(services_dir)
    write_py(
        services_dir,
        "example-tv",
        "def get_url(*a, **k):\n    raise RuntimeError('site is down')\n",
    )
    with caplog.at_level(logging.ERROR):
        [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"
    assert "site is down" in caplog.text


def test_hook_returning_non_url_falls_back(services_dir):
    write_json(services_dir)
    write_py(services_dir, "example-tv", "def get_url(*a, **k):\n    return 'not a url'\n")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"


def test_syntax_error_in_hook_does_not_break_listing(services_dir):
    write_json(services_dir)
    write_py(services_dir, "example-tv", "def get_url(:\n")
    assert [s.id for s in custom_services.load()] == ["example-tv"]
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"


def test_editing_the_hook_takes_effect_without_restart(services_dir):
    write_json(services_dir)
    path = write_py(
        services_dir, "example-tv", "def get_url(t, r, d, s):\n    return 'https://a.tv/one'\n"
    )
    assert custom_services.offers(TITLE, "NO")[0].url == "https://a.tv/one"

    path.write_text("def get_url(t, r, d, s):\n    return 'https://a.tv/two'\n", "utf-8")
    bump(path)
    assert custom_services.offers(TITLE, "NO")[0].url == "https://a.tv/two"


def test_python_defined_service_without_json(services_dir):
    write_py(
        services_dir,
        "code-only",
        "SERVICE = {\n"
        "    'name': 'Code Only',\n"
        "    'search_url': 'https://code.tv/?q={query}',\n"
        "    'query': '{title}',\n"
        "}\n"
        "def get_url(title, region, default_url, service):\n"
        "    return default_url + '&lang=en'\n",
    )
    [service] = custom_services.load()
    assert service.id == "code-only"
    assert service.source == "python"
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://code.tv/?q=The+Matrix&lang=en"


def test_python_service_id_must_match_folder(services_dir):
    write_py(
        services_dir,
        "right-name",
        "SERVICE = {'id': 'wrong-name', 'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n",
    )
    assert custom_services.load() == []


def test_underscore_files_are_helpers_not_services(services_dir):
    write_py(
        services_dir,
        "example-tv",
        "SERVICE = {'name': 'X', 'search_url': 'https://x.tv/?q={query}'}\n",
        stem="_shared",
    )
    assert custom_services.load() == []


def test_json_wins_over_python_service_with_same_id(services_dir, caplog):
    write_json(services_dir)
    write_py(
        services_dir,
        "example-tv",
        "SERVICE = {'name': 'Shadow', 'search_url': 'https://shadow.tv/?q={query}'}\n",
    )
    [service] = custom_services.load()
    assert service.name == "Example TV"
    assert service.source == "json"


def test_hook_only_file_keeps_json_definition(services_dir):
    write_json(services_dir)
    write_py(services_dir, "example-tv", "def get_url(t, r, d, s):\n    return d + '#hook'\n")
    [service] = custom_services.load()
    assert service.source == "json"
    assert custom_services.offers(TITLE, "NO")[0].url.endswith("#hook")


def test_python_defined_service_is_read_only_through_the_api(client, services_dir):
    write_py(
        services_dir,
        "code-only",
        "SERVICE = {'name': 'Code', 'search_url': 'https://code.tv/?q={query}'}\n",
    )
    listed = client.get("/api/custom-services").json()
    assert listed[0]["source"] == "python"

    edited = client.put(
        "/api/custom-services/code-only",
        json={"id": "code-only", "name": "Renamed", "search_url": "https://code.tv/?q={query}"},
    )
    assert edited.status_code == 422
    assert "code-only/" in edited.json()["detail"]

    assert client.delete("/api/custom-services/code-only").status_code == 422
    assert (services_dir / "code-only" / "service.py").exists()

    assert (
        client.post(
            "/api/custom-services",
            json={"id": "code-only", "name": "X", "search_url": "https://x.tv/?q={query}"},
        ).status_code
        == 409
    )


def test_json_services_are_never_marked_python(client, services_dir):
    write_json(services_dir)
    assert client.get("/api/custom-services").json()[0]["source"] == "json"


def test_source_is_not_written_to_json(client, services_dir):
    created = client.post("/api/custom-services", json=dict(BASE))
    assert created.status_code == 201
    on_disk = json.loads(
        (services_dir / "example-tv" / "service.json").read_text("utf-8")
    )
    assert "source" not in on_disk
