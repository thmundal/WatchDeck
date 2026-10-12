from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app import cache
from app.config import get_settings
from app.routers import (
    browse,
    custom_services,
    genres,
    providers,
    regions,
    rows,
    search,
    settings,
    titles,
    watchlist,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    cache.init_db()
    yield


def create_app() -> FastAPI:
    cfg = get_settings()
    app = FastAPI(title=cfg.app_name, version="0.1.0", lifespan=lifespan)

    @app.get("/api/health")
    def health() -> JSONResponse:
        return JSONResponse({"status": "ok", "region": cfg.default_region})

    for module in (
        regions,
        rows,
        genres,
        providers,
        browse,
        search,
        titles,
        custom_services,
        settings,
        watchlist,
    ):
        app.include_router(module.router)

    if cfg.frontend_dist.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=cfg.frontend_dist, html=True),
            name="frontend",
        )

    # Hashed assets are immutable so they can be cached forever, but index.html
    # must always be revalidated: it is what points at the current asset names.
    @app.middleware("http")
    async def cache_headers(request: Request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/assets/"):
            response.headers["Cache-Control"] = "public, max-age=31536000, immutable"
        elif path == "/" or path.endswith(".html"):
            response.headers["Cache-Control"] = "no-store"
        return response

    return app


app = create_app()
