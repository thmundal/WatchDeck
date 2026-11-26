from __future__ import annotations

import importlib.util
import inspect
import json
import logging
import re
from pathlib import Path
from types import ModuleType
from typing import Any
from urllib.parse import quote_plus

import httpx2

from app.cache import cache_get, cache_key, cache_set
from app.config import get_settings
from app.models import CustomService, Member, Offer, Provider, Title
from app.providers.registry import get_provider

logger = logging.getLogger(__name__)

# Where plugins live. Each plugin is its own folder, named after the service
# id, holding the Python entry script (any *.py that defines SERVICE or get_url)
# and/or a service.json for a JSON-defined service. Configurable via the
# plugins_dir setting (env PLUGINS_DIR), so plugins can sit outside the repo in
# their own, separately versioned directory. Installed Windows builds default
# to <data dir>/plugins so plugins stay writable and survive app updates.
# Tests monkeypatch this module attribute directly.
PLUGINS_DIR = get_settings().plugins_dir

# The JSON definition a plugin folder may hold, as an alternative to a SERVICE
# in Python.
SERVICE_JSON = "service.json"

_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]*$")
_PLACEHOLDER = re.compile(r"\{(\w+)}")
_FETCH_MODES = ("json", "text")
_FETCH_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
    ),
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
}

# path -> ((mtime_ns, size), module). Lets edits to a .py file take effect
# without a restart, while avoiding re-executing it on every request.
_modules: dict[str, tuple[tuple[int, int], ModuleType]] = {}


def _plugin_dir(service_id: str) -> Path:
    return PLUGINS_DIR / service_id


def _service_path(service_id: str) -> Path:
    return _plugin_dir(service_id) / SERVICE_JSON


def _plugin_files(service_id: str) -> list[Path]:
    """The candidate entry scripts in a plugin folder, in a stable order.

    Any *.py directly in the folder counts; a leading underscore or dot marks a
    helper that watchdeck should ignore.
    """
    folder = _plugin_dir(service_id)
    if not folder.is_dir():
        return []
    return sorted(
        path
        for path in folder.glob("*.py")
        if path.is_file() and not path.name.startswith(("_", "."))
    )


def validate(service: CustomService) -> CustomService:
    """Raise ValueError if the service is not usable."""
    if not _SLUG.match(service.id):
        raise ValueError(
            f"id {service.id!r} must be lowercase letters, numbers and dashes "
            "(e.g. 'example-tv')"
        )
    if not service.name.strip():
        raise ValueError("name is required")
    if "{query}" not in service.search_url:
        raise ValueError("search_url must contain the {query} placeholder")
    if not service.search_url.startswith(("http://", "https://")):
        raise ValueError("search_url must be an http:// or https:// URL")
    unknown = set(_PLACEHOLDER.findall(service.search_url)) - {"query"}
    if unknown:
        raise ValueError(
            f"search_url has unknown placeholders: {sorted(unknown)} (only {{query}})"
        )
    unknown_query = set(_PLACEHOLDER.findall(service.query)) - {"title", "year"}
    if unknown_query:
        raise ValueError(
            f"query has unknown placeholders: {sorted(unknown_query)} "
            "(only {title} and {year})"
        )
    if service.region is not None and not re.match(r"^[A-Z]{2}$", service.region):
        raise ValueError("region must be a 2-letter code like 'NO', or null")
    if get_provider(service.id) is not None:
        raise ValueError(
            f"id {service.id!r} is a built-in provider; pick another id"
        )
    seen_members: set[str] = set()
    for member in service.members:
        if not _SLUG.match(member.id):
            raise ValueError(
                f"members: id {member.id!r} must be lowercase letters, numbers "
                "and dashes (e.g. 'example-tv')"
            )
        if not member.name.strip():
            raise ValueError(f"members: {member.id!r} needs a name")
        if member.id in seen_members:
            raise ValueError(f"members: duplicate id {member.id!r}")
        seen_members.add(member.id)
        if get_provider(member.id) is not None:
            raise ValueError(
                f"members: id {member.id!r} is a built-in provider; pick another id"
            )
    return service


# --- Python modules -------------------------------------------------------


def _import(path: Path) -> ModuleType:
    stat = path.stat()
    signature = (stat.st_mtime_ns, stat.st_size)
    cached = _modules.get(str(path))
    if cached and cached[0] == signature:
        return cached[1]
    name = "watchdeck_plugin_" + re.sub(r"\W", "_", f"{path.parent.name}_{path.stem}")
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    _modules[str(path)] = (signature, module)
    return module


def _plugin(service_id: str) -> ModuleType | None:
    """The plugin's entry module, or None if absent or broken. Never raises.

    A folder may hold several .py files: helpers plus one entry script. The
    entry is the one defining SERVICE, else the one defining a get_url hook.
    A lone script is accepted even if it defines neither.
    """
    candidates: list[tuple[Path, ModuleType]] = []
    for path in _plugin_files(service_id):
        try:
            candidates.append((path, _import(path)))
        except Exception:
            logger.exception("Custom service code %s failed to load", path)
    for attr in ("SERVICE", "get_url"):
        matching = [(path, mod) for path, mod in candidates if getattr(mod, attr, None) is not None]
        if matching:
            if len(matching) > 1:
                logger.warning(
                    "Plugin %r has several files defining %s; using %s",
                    service_id,
                    attr,
                    matching[0][0].name,
                )
            return matching[0][1]
    return candidates[0][1] if len(candidates) == 1 else None


def _has_code_definition(service_id: str) -> bool:
    module = _plugin(service_id)
    return module is not None and getattr(module, "SERVICE", None) is not None


def _code_service(service_id: str) -> CustomService | None:
    module = _plugin(service_id)
    raw = getattr(module, "SERVICE", None) if module else None
    if raw is None:
        return None
    try:
        data = {"id": service_id, **dict(raw)}
        if data["id"] != service_id:
            raise ValueError(
                f"SERVICE id {data['id']!r} must match the plugin folder name "
                f"{service_id!r}"
            )
        members = getattr(module, "MEMBERS", None) if module else None
        if members:
            data["members"] = members
        service = CustomService.model_validate(data).model_copy(
            update={"source": "python"}
        )
        return validate(service)
    except ValueError as exc:
        logger.warning("Skipping code-defined custom service %s: %s", service_id, exc)
        return None


def _has_hook(module: ModuleType | None) -> bool:
    return module is not None and callable(getattr(module, "get_url", None))


def _fetch_mode(service_id: str) -> str | None:
    """The FETCH mode for a service, or None if it doesn't fetch.

    Only meaningful with a get_url hook: fetching for a hook that can't use the
    response would just be a wasted request.
    """
    module = _plugin(service_id)
    if not _has_hook(module):
        return None
    mode = getattr(module, "FETCH", None)
    if mode is None:
        return None
    if mode not in _FETCH_MODES:
        logger.warning(
            "Plugin %r: FETCH must be 'json' or 'text', not %r; not fetching",
            service_id,
            mode,
        )
        return None
    return mode


def _fetch_ttl(service_id: str) -> int | None:
    ttl = getattr(_plugin(service_id), "FETCH_TTL", None)
    return ttl if isinstance(ttl, int) and ttl > 0 else None


def _plugin_embed(service_id: str) -> bool | None:
    """The plugin's module-level EMBED flag, or None if it doesn't set one."""
    module = _plugin(service_id)
    if module is None or not hasattr(module, "EMBED"):
        return None
    value = module.EMBED
    if not isinstance(value, bool):
        logger.warning(
            "Plugin %r: EMBED must be True or False, not %r; ignoring it",
            service_id,
            value,
        )
        return None
    return value


def _member_embed(member: Member) -> bool | None:
    """A member's own 'embed' key, or None if it doesn't set one."""
    value = (member.model_extra or {}).get("embed")
    if value is None:
        return None
    if not isinstance(value, bool):
        logger.warning(
            "Collection member %r: 'embed' must be True or False, not %r; ignoring it",
            member.id,
            value,
        )
        return None
    return value


def _fetch_payload(service_id: str, url: str, mode: str, ttl: int | None) -> Any:
    """Request the search URL and return its body, parsed per mode.

    Returns None on any failure. Failures are not cached, so the next view
    retries. Successful responses are cached, so a title page doesn't hit the
    service every time it is opened.
    """
    key = cache_key("custom-fetch", "-", id=service_id, url=url, mode=mode)
    cached = cache_get(key)
    if cached is not None:
        return cached["payload"]
    try:
        resp = httpx2.get(
            url,
            headers=_FETCH_HEADERS,
            timeout=get_settings().http_timeout_seconds,
            follow_redirects=True,
        )
        resp.raise_for_status()
        payload = resp.json() if mode == "json" else resp.text
    except Exception as exc:
        logger.warning("Fetching search results for %r failed: %s", service_id, exc)
        return None
    cache_set(key, {"payload": payload}, ttl=ttl)
    return payload


def _call_hook(hook, args: tuple, context: dict[str, Any]):
    """Call get_url with its positional args, plus any context it asks for.

    Context values are passed by keyword only if the hook declares a parameter
    with that name or accepts **kwargs. Hooks written against the original
    signature therefore keep working unchanged.
    """
    params = inspect.signature(hook).parameters
    takes_any = any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())
    extra = {k: v for k, v in context.items() if takes_any or k in params}
    return hook(*args, **extra)


def _resolve_url(
    service: CustomService,
    title: Title,
    region: str,
    default_url: str,
    fetch_mode: str | None = None,
    response: Any = None,
    context: dict[str, Any] | None = None,
) -> str:
    """Let <id>.py's get_url() replace the template URL.

    With FETCH set, get_url also receives the fetched search response (None if
    the request failed). The search context (query, search_url) is passed as
    keyword arguments when the hook asks for them. Falls back to default_url if
    there is no hook, the hook raises, or it returns something that isn't an
    http(s) URL. A broken hook never breaks a title page.
    """
    module = _plugin(service.id)
    if not _has_hook(module):
        return default_url
    args = (title, region, default_url, service, response) if fetch_mode else (
        title,
        region,
        default_url,
        service,
    )
    try:
        url = _call_hook(module.get_url, args, context or {})
    except Exception:
        logger.exception("get_url() for custom service %r failed", service.id)
        return default_url
    if url is None:
        return default_url
    if not isinstance(url, str) or not url.strip().startswith(("http://", "https://")):
        logger.warning(
            "get_url() for %r returned %r, not an http(s) URL; using the template",
            service.id,
            url,
        )
        return default_url
    return url.strip()


# --- Listing and persistence ----------------------------------------------


def exists(service_id: str) -> bool:
    return _service_path(service_id).is_file() or _has_code_definition(service_id)


def defined(service_id: str) -> bool:
    """True if the id has a service.json or a SERVICE in Python."""
    return _service_path(service_id).is_file() or _has_code_definition(service_id)


def _json_service(service_id: str) -> CustomService | None:
    """Load <id>/service.json, or None if it is missing or unusable."""
    path = _service_path(service_id)
    try:
        raw = json.loads(path.read_text("utf-8"))
        if not isinstance(raw, dict):
            raise ValueError("definition must be a JSON object")
        if raw.get("id") not in (None, service_id):
            logger.warning(
                "service.json in %r declares id %r; using the folder name",
                service_id,
                raw["id"],
            )
        raw["id"] = service_id
        service = CustomService.model_validate(raw).model_copy(
            update={"source": "json", "members": []}
        )
        validate(service)
        return service
    except (OSError, ValueError) as exc:
        logger.warning("Skipping custom service %r: %s", service_id, exc)
        return None


def load() -> list[CustomService]:
    """Every plugin folder: its service.json, else its SERVICE in Python.

    Bad plugins are skipped with a warning and never raise. A service.json wins
    over a SERVICE in the same folder, matching the read-only rule in write().
    """
    if not PLUGINS_DIR.is_dir():
        return []
    services: list[CustomService] = []

    for folder in sorted(PLUGINS_DIR.iterdir()):
        if not folder.is_dir() or folder.name.startswith((".", "_")):
            continue
        service_id = folder.name
        service: CustomService | None = None
        if _service_path(service_id).is_file():
            service = _json_service(service_id)
            if service is not None and _has_code_definition(service_id):
                logger.warning(
                    "Ignoring SERVICE in folder %r: a service.json already exists",
                    service_id,
                )
        if service is None:
            service = _code_service(service_id)
        if service is not None:
            services.append(service)

    return services


def _write(service: CustomService) -> CustomService:
    _plugin_dir(service.id).mkdir(parents=True, exist_ok=True)
    _service_path(service.id).write_text(
        json.dumps(service.model_dump(exclude={"source", "members"}), indent=2) + "\n",
        "utf-8",
    )
    return service


def write(service: CustomService) -> CustomService:
    """Persist a JSON service, creating its plugin folder if needed."""
    validate(service)
    if _has_code_definition(service.id):
        raise ValueError(
            f"{service.id!r} is defined by a Python plugin; edit the script in "
            f"{service.id}/ instead"
        )
    return _write(service)


def update(service_id: str, service: CustomService) -> CustomService | None:
    """Update a JSON service. The id is immutable; returns None if not defined."""
    if not defined(service_id):
        return None
    validate(service)
    if service.id != service_id:
        raise ValueError("id cannot be changed; delete the service and add it again")
    if _has_code_definition(service_id):
        raise ValueError(
            f"{service_id!r} is defined by a Python plugin; edit the script in "
            f"{service_id}/ instead"
        )
    return _write(service)


def _prune_folder(service_id: str) -> None:
    """Remove a plugin folder once its service.json is gone, if it is empty."""
    folder = _plugin_dir(service_id)
    try:
        if folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    except OSError:
        pass


def delete(service_id: str) -> bool:
    """Delete a JSON service. Code-defined plugins must be removed by hand."""
    if _has_code_definition(service_id):
        raise ValueError(
            f"{service_id!r} is defined by a Python plugin; delete the folder "
            f"{service_id}/ instead"
        )
    path = _service_path(service_id)
    if not path.is_file():
        return False
    path.unlink()
    _prune_folder(service_id)
    return True


# --- Offers ----------------------------------------------------------------


def _matches_region(service: CustomService, region: str) -> bool:
    return service.region is None or service.region.upper() == region.upper()


def _search_text(service: CustomService, title: Title) -> str:
    """The searched text before URL encoding, e.g. 'The Matrix 1999'."""
    text = service.query
    text = text.replace("{title}", title.title or "")
    text = text.replace("{year}", "" if title.year is None else str(title.year))
    return " ".join(text.split())


def _build_query(service: CustomService, title: Title) -> str:
    return quote_plus(_search_text(service, title))


def _should_embed(service: CustomService, member: Member | None) -> bool:
    """Whether this offer plays embedded.

    Precedence: a member's own 'embed' key, then the plugin's EMBED flag, then
    the service's embed field (set in SERVICE or in JSON).
    """
    if member is not None:
        override = _member_embed(member)
        if override is not None:
            return override
    plugin = _plugin_embed(service.id)
    if plugin is not None:
        return plugin
    return service.embed


def _offer_for(
    service: CustomService,
    title: Title,
    region: str = "",
    episode: dict[str, Any] | None = None,
    member: Member | None = None,
) -> Offer:
    query = _search_text(service, title)
    default_url = service.search_url.replace("{query}", quote_plus(query))
    fetch_mode = _fetch_mode(service.id)
    response = None
    if fetch_mode:
        response = _fetch_payload(service.id, default_url, fetch_mode, _fetch_ttl(service.id))
    episode = episode or {}
    # Always passed, so a hook can declare season/episode/member without a
    # default. For a single service (or a movie) they are None.
    context = {
        "query": query,
        "search_url": service.search_url,
        "season": episode.get("season"),
        "episode": episode.get("episode"),
        "episode_title": episode.get("episode_title"),
        "member": member.model_dump() if member is not None else None,
    }
    url = _resolve_url(
        service, title, region, default_url, fetch_mode, response, context=context
    )
    return Offer(
        provider=member.id if member is not None else service.id,
        provider_name=member.name if member is not None else service.name,
        monetization=service.monetization,
        url=url,
        play_url=url,
        quality=service.quality or None,
        resolved=url != default_url,
        embed=_should_embed(service, member),
    )


def _service_offers(
    service: CustomService,
    title: Title,
    region: str,
    episode: dict[str, Any] | None,
) -> list[Offer]:
    """Offers for one service: one per member for a collection, else just one."""
    if service.members:
        return [
            _offer_for(service, title, region, episode, member)
            for member in service.members
        ]
    return [_offer_for(service, title, region, episode)]


def offers(
    title: Title, region: str, episode: dict[str, Any] | None = None
) -> list[Offer]:
    """Offers for a title (or one episode of it), for every custom service in the region.

    episode, if given, is {"season": int, "episode": int, "episode_title": str};
    it is passed to get_url as keyword arguments for hooks that ask for them.
    A collection service contributes one offer per member.
    """
    if not title.title:
        return []
    result: list[Offer] = []
    for service in load():
        if _matches_region(service, region):
            result.extend(_service_offers(service, title, region, episode))
    return result


def providers(region: str) -> list[Provider]:
    """Custom services as pseudo-providers, so they can be prioritised.

    A collection contributes its members, not itself: the members are the things
    you actually watch on. Ids are de-duplicated (first wins) so a leftover
    standalone file can't put the same provider in the list twice.
    """
    result: list[Provider] = []
    seen: set[str] = set()

    def add(provider_id: str, name: str) -> None:
        if provider_id in seen:
            logger.warning("Duplicate custom provider id %r; keeping the first", provider_id)
            return
        seen.add(provider_id)
        result.append(Provider(id=provider_id, name=name, available=True))

    for service in load():
        if not _matches_region(service, region):
            continue
        if service.members:
            for member in service.members:
                add(member.id, member.name)
        else:
            add(service.id, service.name)
    return result
