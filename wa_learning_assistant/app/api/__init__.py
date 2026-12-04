"""The JSON API under /api. Every route except /api/health needs the bearer token."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api import notes, push, topics
from app.api.deps import require_token

api_router = APIRouter(prefix="/api")


@api_router.get("/health", tags=["meta"])
def health():
    return {"ok": True}


_private = APIRouter(dependencies=[Depends(require_token)])


@_private.get("/auth/check", tags=["meta"])
def auth_check():
    """The web app calls this to test a token on the sign-in screen."""
    return {"ok": True}


_private.include_router(notes.router)
_private.include_router(topics.router)
_private.include_router(push.router)
api_router.include_router(_private)
