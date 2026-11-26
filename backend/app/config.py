from __future__ import annotations

import os
import sys
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
REPO_DIR = BACKEND_DIR.parent

IS_FROZEN = getattr(sys, "frozen", False)
IS_WINDOWS = os.name == "nt"

# A frozen app keeps read-only resources in the PyInstaller bundle directory;
# a source checkout keeps using the repo root.
BUNDLE_DIR = (
    Path(getattr(sys, "_MEIPASS", str(Path(sys.executable).parent))).resolve()
    if IS_FROZEN
    else REPO_DIR
)


def _data_dir() -> Path:
    """Where user-owned files (settings, db, plugins, logs) live.

    Source checkouts on Linux keep the existing repo-local layout, so no
    existing install or test changes behaviour. Installed/frozen builds use a
    writable per-user directory instead: %APPDATA%\\WatchDeck on Windows.
    WATCHDECK_DATA_DIR (a real environment variable, not a .env entry) wins.
    """
    override = os.environ.get("WATCHDECK_DATA_DIR")
    if override:
        path = Path(override).expanduser()
    elif IS_WINDOWS or IS_FROZEN:
        appdata = os.environ.get("APPDATA")
        path = (
            Path(appdata) / "WatchDeck"
            if appdata
            else Path.home() / ".watchdeck"
        )
    else:
        path = REPO_DIR

    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError:
        # A bad APPDATA should not stop the app from starting.
        path = Path.home() / ".watchdeck"
        path.mkdir(parents=True, exist_ok=True)
    return path


DATA_DIR = _data_dir()
# Installed builds have no repo directory, so keep their config in the data dir.
# An explicit WATCHDECK_DATA_DIR override moves all user files there too.
_USER_FILES = IS_FROZEN or IS_WINDOWS or bool(os.environ.get("WATCHDECK_DATA_DIR"))

# Later entries win, so the data dir's .env overrides the bundled example when
# present. Real environment variables still override all .env files.
_ENV_FILES = [REPO_DIR / ".env", BACKEND_DIR / ".env"]
if _USER_FILES:
    _ENV_FILES.append(DATA_DIR / ".env")
_ENV_FILES = list(dict.fromkeys(_ENV_FILES))


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "watchdeck"
    host: str = "127.0.0.1"
    port: int = 8420
    default_region: str = "NO"
    tmdb_api_key: str = ""
    db_path: Path = (DATA_DIR if _USER_FILES else BACKEND_DIR) / "watchdeck.db"
    settings_path: Path = (DATA_DIR if _USER_FILES else BACKEND_DIR) / "settings.json"
    frontend_dist: Path = BUNDLE_DIR / "frontend" / "dist"
    plugins_dir: Path = (DATA_DIR if _USER_FILES else BACKEND_DIR) / "plugins"
    cache_ttl_seconds: int = 6 * 60 * 60
    http_timeout_seconds: float = 15.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
