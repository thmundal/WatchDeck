from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app import cache
from app.models import WatchlistItem

router = APIRouter(prefix="/api", tags=["watchlist"])


class WatchlistAdd(BaseModel):
    title_id: str
    title: str
    poster: str | None = None


@router.get("/watchlist", response_model=list[WatchlistItem])
def list_items() -> list[WatchlistItem]:
    return [WatchlistItem(**item) for item in cache.watchlist_all()]


@router.post("/watchlist", response_model=WatchlistItem, status_code=201)
def add_item(payload: WatchlistAdd) -> WatchlistItem:
    item = cache.watchlist_add(payload.title_id, payload.title, payload.poster)
    return WatchlistItem(**item)


@router.delete("/watchlist/{title_id}", status_code=204)
def remove_item(title_id: str) -> None:
    if not cache.watchlist_remove(title_id):
        raise HTTPException(status_code=404, detail="Not in watchlist")
