from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Title

router = APIRouter(prefix="/api", tags=["search"])


@router.get("/search", response_model=list[Title])
def search(
    q: str = Query(min_length=1),
    region: str = Query(default_factory=lambda: get_settings().default_region),
    count: int = Query(default=20, ge=1, le=50),
    type: str | None = Query(default=None, description="movie or show"),
    provider: str | None = Query(default=None, description="Provider id"),
    genre: str | None = Query(default=None, description="Genre code"),
) -> list[Title]:
    filters = service.resolve_filters(region, type, provider, genre)
    return service.search(q, region, filters=filters, count=count)
