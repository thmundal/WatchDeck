from fastapi import APIRouter, Query

from app import service
from app.config import get_settings
from app.models import Genre

router = APIRouter(prefix="/api", tags=["genres"])


@router.get("/genres", response_model=list[Genre])
def genres() -> list[Genre]:
    return service.genres()
