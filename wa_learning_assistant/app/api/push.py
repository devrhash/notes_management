"""/api/push: the VAPID public key, your device subscriptions, and a test notification."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Header, HTTPException, status

from app.api.deps import ContainerDep, DbDep, UserDep
from app.api.schemas import PublicKeyOut, PushEndpoint, PushSubscriptionIn, SentOut
from app.interfaces import PushMessage
from app.services import push as svc

router = APIRouter(prefix="/push", tags=["push"])


@router.get("/public-key", response_model=PublicKeyOut)
def public_key(c: ContainerDep):
    if not c.vapid_public_key:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "VAPID_PUBLIC_KEY is not set on the server")
    return PublicKeyOut(public_key=c.vapid_public_key)


@router.post("/subscriptions", status_code=status.HTTP_204_NO_CONTENT)
def subscribe(body: PushSubscriptionIn, db: DbDep, user: UserDep, user_agent: Annotated[str, Header()] = ""):
    svc.subscribe(db, user.id, body.endpoint, body.keys.p256dh, body.keys.auth, user_agent)
    db.commit()


@router.post("/unsubscribe", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe(body: PushEndpoint, db: DbDep, user: UserDep):
    """The web app calls this at sign-out, so the next person on this device does not get your notifications."""
    svc.unsubscribe(db, user.id, body.endpoint)
    db.commit()


@router.post("/test", response_model=SentOut)
def send_test(db: DbDep, c: ContainerDep, user: UserDep):
    sent = svc.notify_user(db, c.notifier, user.id, PushMessage(
        title="Notifications work", body="You will get a question here for each new voice note.",
        url="/inbox", tag="test"))
    db.commit()  # expired subscriptions were removed
    return SentOut(sent=sent)
