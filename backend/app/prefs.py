from __future__ import annotations

import json
import threading

from app.config import get_settings
from app.models import AppSettings

_SETTINGS_PATH = get_settings().settings_path
_lock = threading.Lock()


def load() -> AppSettings:
    with _lock:
        if not _SETTINGS_PATH.exists():
            return AppSettings()
        try:
            data = json.loads(_SETTINGS_PATH.read_text("utf-8"))
        except (OSError, ValueError):
            return AppSettings()
    return AppSettings.model_validate(data)


def save(settings: AppSettings) -> AppSettings:
    with _lock:
        _SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        _SETTINGS_PATH.write_text(
            json.dumps(settings.model_dump(), indent=2), "utf-8"
        )
    return settings


def update(patch: dict) -> AppSettings:
    current = load().model_dump()
    current.update({k: v for k, v in patch.items() if v is not None})
    return save(AppSettings.model_validate(current))
