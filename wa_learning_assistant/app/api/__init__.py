"""The JSON API under /api. Every route except /api/health needs a Supabase sign-in token."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.api import notes, push, reviews, search, shared, topics, whatsapp, words
from app.api.deps import UowDep, UserDep, current_user
from app.api.schemas import MeOut, MeUpdate
from app.services import users

api_router = APIRouter(prefix="/api")


@api_router.get("/health", tags=["meta"])
def health():
    return {"ok": True}


_private = APIRouter(dependencies=[Depends(current_user)])


def _me(user) -> MeOut:
    return MeOut(id=user.id, email=user.email, name=user.name, timezone=user.timezone, review_hour=user.review_hour)


@_private.get("/me", response_model=MeOut, tags=["meta"])
def me(user: UserDep):
    """The signed-in user. The web app calls this after sign-in; it also makes the users row."""
    return _me(user)


@_private.patch("/me", response_model=MeOut, tags=["meta"])
def update_me(body: MeUpdate, uow: UowDep, user: UserDep):
    """The web app sends the browser's time zone, so the daily review reminder comes at your morning."""
    try:
        users.update_settings(user, timezone=body.timezone, review_hour=body.review_hour)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return _me(user)


_private.include_router(notes.router)
_private.include_router(shared.router)
_private.include_router(reviews.router)
_private.include_router(topics.router)
_private.include_router(words.router)
_private.include_router(search.router)
_private.include_router(push.router)
_private.include_router(whatsapp.router)
api_router.include_router(_private)
# Public, but checked with Twilio's signature.
api_router.include_router(whatsapp.webhook_router)
