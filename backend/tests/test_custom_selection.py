import json

import pytest

from app import custom_services, prefs, service
from app.models import AppSettings, Offer, Title

SHOW = Title(id="ts424640", title="MobLand", year=2025, media_type="show")
NETFLIX = Offer(provider="netflix", provider_name="Netflix",
                monetization="FLATRATE", url="https://netflix.test/title/1")


def custom(id_, url, resolved):
    return Offer(provider=id_, provider_name=id_, monetization="CUSTOM",
                 url=url, play_url=url, resolved=resolved)


@pytest.fixture
def priority(monkeypatch):
    state = {"order": []}
    monkeypatch.setattr(
        prefs, "load", lambda: AppSettings(provider_priority=list(state["order"]))
    )
    return state


# --- picker -------------------------------------------------------------


def test_priority_beats_a_resolved_custom_offer(priority):
    priority["order"] = ["netflix"]
    picked = service._pick_offer([NETFLIX, custom("example-one", "https://v.test/1", True)])
    assert picked.provider == "netflix"


def test_resolved_custom_beats_unprioritised_default(priority):
    priority["order"] = ["skyshowtime"]  # default is not in the list at all
    picked = service._pick_offer([NETFLIX, custom("example-one", "https://v.test/1", True)])
    assert picked.provider == "example-one"


def test_unresolved_custom_does_not_beat_unprioritised_default(priority):
    picked = service._pick_offer([NETFLIX, custom("example-one", "https://search.test", False)])
    assert picked.provider == "netflix"


def test_prioritised_custom_offer_is_chosen_over_resolved_one(priority):
    priority["order"] = ["fallback"]
    picked = service._pick_offer([
        NETFLIX,
        custom("example-one", "https://v.test/1", True),
        custom("fallback", "https://search.test", False),
    ])
    assert picked.provider == "fallback"


def test_two_resolved_customs_prefer_the_higher_monetization(priority):
    a = custom("a", "https://a.test", True)
    b = custom("b", "https://b.test", True).model_copy(update={"monetization": "FREE"})
    assert service._pick_offer([a, b]).provider == "b"


# --- episodes -----------------------------------------------------------


@pytest.fixture
def jw_season(monkeypatch):
    raw = [
        {
            "id": "tse1", "title": "Stick or Twist", "season_number": 1,
            "episode_number": 1, "overview": "x", "runtime_minutes": 59,
            "offers": [NETFLIX.model_copy()],
        },
        {
            "id": "tse2", "title": "Jigsaw Puzzle", "season_number": 1,
            "episode_number": 2, "overview": "y", "runtime_minutes": 51,
            "offers": [],
        },
    ]
    monkeypatch.setattr(service.justwatch, "episodes", lambda sid, country: raw)
    monkeypatch.setattr(service, "cache_get", lambda k: None)
    monkeypatch.setattr(service, "cache_set", lambda k, v, ttl=None: None)
    monkeypatch.setattr(service, "title_details", lambda tid, region: SHOW)
    return raw


@pytest.fixture
def services_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(custom_services, "PLUGINS_DIR", tmp_path)
    return tmp_path


def write_service(dir_, hook_source):
    folder = dir_ / "example-one"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "service.json").write_text(json.dumps({
        "id": "example-one", "name": "Example One",
        "search_url": "https://vr.test/search?q={query}", "query": "{title} {year}",
        "monetization": "Library",
    }), "utf-8")
    (folder / "service.py").write_text(hook_source, "utf-8")


def test_hook_receives_season_and_episode_numbers(services_dir, jw_season, priority):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, season, episode, episode_title):\n"
        "    return f'https://vr.test/ep/{title.title}/{season}/{episode}/{episode_title}'\n")
    eps = service.episodes("ts424640", "tss1", "NO")
    assert eps[0].offer.provider == "example-one"
    assert eps[0].offer.url == "https://vr.test/ep/MobLand/1/1/Stick or Twist"
    assert eps[0].offer.resolved is True
    assert eps[1].offer.url == "https://vr.test/ep/MobLand/1/2/Jigsaw Puzzle"


def test_resolved_custom_episode_wins_over_unprioritised_jw_default(
    services_dir, jw_season, priority
):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, episode):\n"
        "    return f'https://vr.test/{episode}' if episode == 1 else None\n")
    priority["order"] = ["skyshowtime"]
    eps = service.episodes("ts424640", "tss1", "NO")
    assert eps[0].offer.provider == "example-one"      # resolved -> beats Netflix default
    assert eps[1].offer.provider == "example-one"      # unresolved, but only offer left
    assert eps[1].offer.resolved is False


def test_episode_without_jw_offer_still_gets_custom_link(services_dir, jw_season, priority):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, episode):\n"
        "    return 'https://vr.test/fallback'\n")
    eps = service.episodes("ts424640", "tss1", "NO")
    assert eps[1].offer.provider == "example-one"


def test_movie_hook_still_gets_no_episode(services_dir, priority, monkeypatch):
    monkeypatch.setattr(service, "title_details", lambda tid, region: Title(id="tm10", title="The Matrix", year=1999))
    write_service(services_dir,
        "def get_url(title, region, default_url, service, season=None, episode=None):\n"
        "    return f'https://vr.test/movie/{season}/{episode}'\n")
    [offer] = [o for o in custom_services.offers(Title(id="tm10", title="The Matrix", year=1999), "NO")]
    assert offer.url == "https://vr.test/movie/None/None"


def test_episode_hook_failure_falls_back_to_search_link(services_dir, jw_season, priority):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, episode):\n"
        "    raise RuntimeError('boom')\n")
    eps = service.episodes("ts424640", "tss1", "NO")
    assert eps[0].offer.provider == "netflix"       # priority is empty; falls back to JW
    assert eps[1].offer.provider == "example-one"       # search link, not resolved
    assert eps[1].offer.url == "https://vr.test/search?q=MobLand+2025"


# --- explicit provider preference ---------------------------------------


def test_prefer_overrides_the_priority_list(priority):
    priority["order"] = ["netflix"]
    hbo = NETFLIX.model_copy(update={"provider": "hbo", "provider_name": "HBO"})
    picked = service._pick_offer([NETFLIX, hbo], prefer="hbo")
    assert picked.provider == "hbo"


def test_prefer_picks_an_unresolved_custom_offer(priority):
    priority["order"] = ["netflix"]
    picked = service._pick_offer(
        [NETFLIX, custom("example-one", "https://search.test", False)], prefer="example-one"
    )
    assert picked.provider == "example-one"


def test_prefer_falls_back_when_the_provider_has_no_offer(priority):
    priority["order"] = ["netflix"]
    picked = service._pick_offer([NETFLIX, custom("example-one", "https://v.test", True)],
                                 prefer="skyshowtime")
    assert picked.provider == "netflix"


def test_prefer_can_be_cleared(priority):
    priority["order"] = ["netflix"]
    picked = service._pick_offer([NETFLIX, custom("example-one", "https://v.test", True)],
                                 prefer=None)
    assert picked.provider == "netflix"


def test_watch_offer_passes_the_preference(monkeypatch):
    monkeypatch.setattr(service, "offers", lambda tid, region: [NETFLIX,
        custom("example-one", "https://v.test", False)])
    monkeypatch.setattr(prefs, "load", lambda: AppSettings(provider_priority=["netflix"]))
    assert service.watch_offer("tm1", "NO", prefer="example-one").provider == "example-one"


def test_episodes_honour_the_preferred_provider(services_dir, jw_season, priority):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, episode):\n"
        "    return 'https://vr.test/ep/{episode}'\n")
    priority["order"] = ["netflix"]
    eps = service.episodes("ts424640", "tss1", "NO", prefer="example-one")
    assert eps[0].offer.provider == "example-one"
    assert eps[1].offer.provider == "example-one"


def test_episodes_prefer_falls_back_per_episode(services_dir, jw_season, priority):
    write_service(services_dir,
        "def get_url(title, region, default_url, service, episode):\n"
        "    return None\n")
    priority["order"] = ["netflix"]
    # example-one has an (unresolved) offer on both episodes, but we ask for hbo,
    # which has none: each episode falls back to the normal pick (netflix).
    eps = service.episodes("ts424640", "tss1", "NO", prefer="hbo")
    assert eps[0].offer.provider == "netflix"
    assert eps[1].offer.provider == "example-one"  # only offer on ep 2
