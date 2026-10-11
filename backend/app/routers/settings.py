from fastapi import APIRouter

from app import prefs
from app.models import AppSettings

router = APIRouter(prefix="/api", tags=["settings"])


@router.get("/settings", response_model=AppSettings)
def get_settings() -> AppSettings:
    return prefs.load()


@router.put("/settings", response_model=AppSettings)
def put_settings(settings: AppSettings) -> AppSettings:
    return prefs.save(settings)
