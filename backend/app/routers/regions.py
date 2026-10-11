from fastapi import APIRouter

from app import service
from app.models import Region

router = APIRouter(prefix="/api", tags=["regions"])


@router.get("/regions", response_model=list[Region])
def list_regions() -> list[Region]:
    return service.regions()
