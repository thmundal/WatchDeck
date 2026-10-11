from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Provider

router = APIRouter(prefix="/api", tags=["providers"])


@router.get("/providers", response_model=list[Provider])
def providers(
    region: str = Query(default_factory=lambda: get_settings().default_region),
    all: bool = Query(default=False, description="Include every provider in the region"),
) -> list[Provider]:
    if all:
        return service.available_providers(region)
    return service.providers(region)
