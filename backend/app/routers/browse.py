from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import BrowsePage

router = APIRouter(prefix="/api", tags=["browse"])


@router.get("/browse", response_model=BrowsePage)
def browse(
    region: str = Query(default_factory=lambda: get_settings().default_region),
    q: str | None = Query(default=None, description="Free-text: title, actor, director, genre"),
    type: str | None = Query(default=None, description="movie or show"),
    provider: str | None = Query(default=None, description="Provider id"),
    genre: str | None = Query(default=None, description="Genre code"),
    count: int = Query(default=60, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> BrowsePage:
    filters = service.resolve_filters(region, type, provider, genre)
    return service.browse(region, filters, count=count, offset=offset, query=q)
