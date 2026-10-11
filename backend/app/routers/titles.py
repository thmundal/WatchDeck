from fastapi import APIRouter, HTTPException, Query

from app import service
from app.config import get_settings
from app.models import Offer, Title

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
