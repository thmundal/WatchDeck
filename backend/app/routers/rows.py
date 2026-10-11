from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Title

router = APIRouter(prefix="/api", tags=["rows"])


@router.get("/rows", response_model=list[Title])
def rows(
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> list[Title]:
    return service.popular(region)
