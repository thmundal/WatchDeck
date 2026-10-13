import json

import pytest

from app import custom_services
from app.models import Title

TITLE = Title(id="tm10", title="The Matrix", year=1999)
BASE = {
    "id": "example-tv",
    "name": "Example TV",
    "search_url": "https://example.tv/search?q={query}",
    "query": "{title} {year}",
}
SEARCH_BODY = {"results": [{"id": 4711, "slug": "the-matrix-1999"}]}


class FakeResponse:
    def __init__(self, body: str, status_error: Exception | None = None):
        self.text = body
        self._status_error = status_error

    def raise_for_status(self):
        if self._status_error:
            raise self._status_error

    def json(self):
        return json.loads(self.text)


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


@pytest.fixture
def memory_cache(monkeypatch):
    store = {}
    writes = []

    def get(key):
        return store.get(key)

    def put(key, value, ttl=None):
        store[key] = value
        writes.append((key, ttl))

    monkeypatch.setattr(custom_services, "cache_get", get)
    monkeypatch.setattr(custom_services, "cache_set", put)
    return writes


@pytest.fixture
def http(monkeypatch):
    """Records requests and answers with whatever `reply` is set to."""
    state = {"calls": [], "reply": FakeResponse(json.dumps(SEARCH_BODY))}

    def fake_get(url, **kwargs):
        state["calls"].append(url)
        if isinstance(state["reply"], Exception):
            raise state["reply"]
        return state["reply"]

    monkeypatch.setattr(custom_services.httpx2, "get", fake_get)
    return state


def write_json(dir_):
    folder = dir_ / "example-tv"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(json.dumps(BASE), "utf-8")


def write_hook(dir_, source):
    folder = dir_ / "example-tv"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.py").write_text(source, "utf-8")


JSON_HOOK = (
    "FETCH = 'json'\n"
    "def get_url(title, region, default_url, service, response):\n"
    "    hit = response['results'][0]\n"
    "    return f\"https://example.tv/watch/{hit['id']}/{hit['slug']}\"\n"
)


def test_json_hook_receives_the_parsed_search_response(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, JSON_HOOK)
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/watch/4711/the-matrix-1999"
    assert http["calls"] == ["https://example.tv/search?q=The+Matrix+1999"]


def test_text_hook_receives_the_raw_body(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'text'\n"
        "def get_url(title, region, default_url, service, response):\n"
        "    assert isinstance(response, str)\n"
        "    return 'https://example.tv/' + str(len(response))\n",
    )
    http["reply"] = FakeResponse("<html>hit</html>")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/" + str(len("<html>hit</html>"))


def test_no_fetch_means_no_request_and_four_argument_hook(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(title, region, default_url, service):\n"
        "    return default_url + '&x=1'\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url.endswith("&x=1")
    assert http["calls"] == []


def test_invalid_fetch_mode_is_ignored(services_dir, http, memory_cache, caplog):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'xml'\n"
        "def get_url(title, region, default_url, service):\n"
        "    return 'https://example.tv/four-args'\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/four-args"
    assert http["calls"] == []
    assert "FETCH must be" in caplog.text


def test_fetch_without_get_url_does_nothing(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, "FETCH = 'json'\n")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"
    assert http["calls"] == []


def test_failed_request_passes_none_and_hook_can_decide(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'json'\n"
        "def get_url(title, region, default_url, service, response):\n"
        "    if response is None:\n"
        "        return 'https://example.tv/unknown'\n"
        "    return None\n",
    )
    http["reply"] = ConnectionError("service down")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/unknown"


def test_hook_crashing_on_missing_response_falls_back_to_template(
    services_dir, http, memory_cache
):
    write_json(services_dir)
    write_hook(services_dir, JSON_HOOK)
    http["reply"] = ConnectionError("service down")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/search?q=The+Matrix+1999"


def test_non_json_body_in_json_mode_is_treated_as_failure(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'json'\n"
        "def get_url(title, region, default_url, service, response):\n"
        "    return 'https://example.tv/got-none' if response is None else None\n",
    )
    http["reply"] = FakeResponse("<html>maintenance</html>")
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/got-none"


def test_http_error_status_is_treated_as_failure(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'json'\n"
        "def get_url(title, region, default_url, service, response):\n"
        "    return 'https://example.tv/got-none' if response is None else None\n",
    )
    http["reply"] = FakeResponse("", status_error=RuntimeError("503"))
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/got-none"


def test_successful_responses_are_cached(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, JSON_HOOK)
    custom_services.offers(TITLE, "NO")
    custom_services.offers(TITLE, "NO")
    custom_services.offers(TITLE, "NO")
    assert len(http["calls"]) == 1


def test_failures_are_not_cached(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, JSON_HOOK)
    http["reply"] = ConnectionError("down")
    custom_services.offers(TITLE, "NO")
    http["reply"] = FakeResponse(json.dumps(SEARCH_BODY))
    [offer] = custom_services.offers(TITLE, "NO")
    assert len(http["calls"]) == 2
    assert offer.url == "https://example.tv/watch/4711/the-matrix-1999"


def test_fetch_ttl_is_passed_to_the_cache(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, "FETCH_TTL = 90\n" + JSON_HOOK)
    custom_services.offers(TITLE, "NO")
    assert memory_cache[-1][1] == 90


def test_invalid_fetch_ttl_uses_default(services_dir, http, memory_cache):
    write_json(services_dir)
    write_hook(services_dir, "FETCH_TTL = -5\n" + JSON_HOOK)
    custom_services.offers(TITLE, "NO")
    assert memory_cache[-1][1] is None


def test_hook_edit_is_picked_up_without_refetching_stale_hook(services_dir, http, memory_cache):
    write_json(services_dir)
    path = services_dir / "example-tv" / "service.py"
    path.write_text(JSON_HOOK, "utf-8")
    assert custom_services.offers(TITLE, "NO")[0].url.endswith("/4711/the-matrix-1999")

    path.write_text(
        "FETCH = 'json'\n"
        "def get_url(title, region, default_url, service, response):\n"
        "    return 'https://example.tv/v2'\n",
        "utf-8",
    )
    st = path.stat()
    import os

    os.utime(path, ns=(st.st_atime_ns + 2_000_000_000, st.st_mtime_ns + 2_000_000_000))
    assert custom_services.offers(TITLE, "NO")[0].url == "https://example.tv/v2"


def test_hook_gets_query_by_keyword_when_it_asks(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(title, region, default_url, service, query):\n"
        "    return f'https://example.tv/q/{query}'\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://example.tv/q/The Matrix 1999"


def test_hook_gets_title_year_and_query_together(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "FETCH = 'json'\n"
        "def get_url(title, region, default_url, service, response, query, search_url):\n"
        "    return f'https://x.tv/{title.title}|{title.year}|{query}|{search_url}'\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == (
        "https://x.tv/The Matrix|1999|The Matrix 1999|https://example.tv/search?q={query}"
    )


def test_kwargs_hook_receives_all_context(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(title, region, default_url, service, **ctx):\n"
        "    return 'https://x.tv/' + ctx['query'].replace(' ', '-')\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://x.tv/The-Matrix-1999"


def test_original_signature_still_gets_no_extra_keywords(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(t, r, d, s):\n    return 'https://x.tv/ok'\n",
    )
    [offer] = custom_services.offers(TITLE, "NO")
    assert offer.url == "https://x.tv/ok"


def test_query_is_unencoded_for_hook_but_encoded_in_default_url(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(title, region, default_url, service, query):\n"
        "    assert default_url.endswith('q=Tom+%26+Jerry+2021')\n"
        "    return 'https://x.tv/amp' if '&' in query else None\n",
    )
    untidy = Title(id="x", title="Tom & Jerry", year=2021)
    [offer] = custom_services.offers(untidy, "NO")
    # '&' in the raw query is visible to the hook, so it can branch on it
    assert offer.url == "https://x.tv/amp"


def test_undated_title_has_no_trailing_space_in_query(services_dir, memory_cache):
    write_json(services_dir)
    write_hook(
        services_dir,
        "def get_url(title, region, default_url, service, query):\n"
        "    return 'https://x.tv/' + query.replace(' ', '_')\n",
    )
    [offer] = custom_services.offers(Title(id="x", title="Untitled"), "NO")
    assert offer.url == "https://x.tv/Untitled"
