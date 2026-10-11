from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Row

router = APIRouter(prefix="/api", tags=["rows"])


@router.get("/rows", response_model=list[Row])
def rows(
    region: str = Query(default_factory=lambda: get_settings().default_region),
    type: str | None = Query(default=None, description="movie or show"),
    provider: str | None = Query(default=None, description="Provider id"),
    genre: str | None = Query(default=None, description="Genre code"),
) -> list[Row]:
    filters = service.resolve_filters(region, type, provider, genre)
    return service.rows(region, filters=filters)
