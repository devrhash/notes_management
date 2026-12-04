"""FastAPI app: the JSON API under /api, and the built web app (frontend/dist) at / when it exists."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse

from app.api import api_router
from app.config import Settings, load_settings
from app.container import Container, build_container

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger(__name__)


def mount_frontend(app: FastAPI, dist: Path) -> None:
    """Serve the single-page app. Unknown paths get index.html so client-side routes work on reload."""
    root = dist.resolve()

    @app.get("/{path:path}", include_in_schema=False)
    def spa(path: str):
        if path.startswith("api/"):
            raise HTTPException(status_code=404)
        file = (root / path).resolve()
        if path and file.is_file() and file.is_relative_to(root):
            # The service worker must always be fresh, or phones keep an old one.
            no_cache = file.name in ("sw.js", "index.html", "manifest.webmanifest")
            return FileResponse(file, headers={"Cache-Control": "no-cache"} if no_cache else None)
        return FileResponse(root / "index.html", headers={"Cache-Control": "no-cache"})


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if not settings.secrets.app_token:
            log.warning("APP_TOKEN is not set: every API request will be refused")
        app.state.container = container or build_container(settings)
        yield

    app = FastAPI(title="Learning Assistant", lifespan=lifespan)
    app.include_router(api_router)

    if settings.frontend_dist and (settings.frontend_dist / "index.html").is_file():
        mount_frontend(app, settings.frontend_dist)
    else:
        log.info("No built frontend at %s; serving the API only", settings.frontend_dist)

    return app
# Run with: uvicorn app.main:create_app --factory
