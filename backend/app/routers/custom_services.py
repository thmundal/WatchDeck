from fastapi import APIRouter, HTTPException

from app import custom_services
from app.models import CustomService

router = APIRouter(prefix="/api", tags=["custom-services"])


@router.get("/custom-services", response_model=list[CustomService])
def list_services() -> list[CustomService]:
    return custom_services.load()


@router.post("/custom-services", response_model=CustomService, status_code=201)
def create_service(service: CustomService) -> CustomService:
    try:
        custom_services.validate(service)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if custom_services.exists(service.id):
        raise HTTPException(
            status_code=409, detail=f"a service with id {service.id!r} already exists"
        )
    try:
        return custom_services.write(service)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.put("/custom-services/{service_id}", response_model=CustomService)
def update_service(service_id: str, service: CustomService) -> CustomService:
    if not custom_services.defined(service_id):
        raise HTTPException(status_code=404, detail="No such custom service")
    try:
        custom_services.validate(service)
        result = custom_services.update(service_id, service)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return result


@router.delete("/custom-services/{service_id}", status_code=204)
def delete_service(service_id: str) -> None:
    try:
        deleted = custom_services.delete(service_id)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(status_code=404, detail="No such custom service")
