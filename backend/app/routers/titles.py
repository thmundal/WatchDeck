from fastapi import APIRouter, HTTPException, Query

from app import service
from app.config import get_settings
from app.models import Offer, Season, Episode, Title, Trailer

router = APIRouter(prefix="/api", tags=["titles"])


@router.get("/titles/{title_id}", response_model=Title)
def details(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> Title:
    title = service.title_details(title_id, region)
    if title is None:
        raise HTTPException(status_code=404, detail="Title not found")
    return title


@router.get("/titles/{title_id}/offers", response_model=list[Offer])
def offers(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> list[Offer]:
    return service.offers(title_id, region)


@router.get("/titles/{title_id}/trailer", response_model=Trailer | None)
def trailer(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> Trailer | None:
    return service.trailer(title_id, region)


@router.get("/titles/{title_id}/watch", response_model=Offer | None)
def watch(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
    provider: str | None = Query(default=None, description="Prefer this provider"),
) -> Offer | None:
    return service.watch_offer(title_id, region, prefer=provider)


@router.get("/titles/{title_id}/seasons", response_model=list[Season])
def seasons(
    title_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
) -> list[Season]:
    return service.seasons(title_id, region)


@router.get("/titles/{title_id}/seasons/{season_id}/episodes", response_model=list[Episode])
def episodes(
    title_id: str,
    season_id: str,
    region: str = Query(default_factory=lambda: get_settings().default_region),
    provider: str | None = Query(default=None, description="Prefer this provider"),
) -> list[Episode]:
    return service.episodes(title_id, season_id, region, prefer=provider)
