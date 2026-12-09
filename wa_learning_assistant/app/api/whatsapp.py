"""WhatsApp (Twilio): link your number, add numbers to a note, subscribe to a shared note, and Twilio's webhook.

The webhook is public (Twilio cannot sign in); it accepts only requests with a valid X-Twilio-Signature.
"""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request, Response, status

from app.api.deps import ContainerDep, UowDep, UserDep
from app.api.notes import _owned, _readable
from app.api.schemas import (
    WhatsAppAddedOut,
    WhatsAppCodeOut,
    WhatsAppLinkedOut,
    WhatsAppNumberIn,
    WhatsAppStatusOut,
    WhatsAppSubscriberOut,
)
from app.container import Container
from app.models import WhatsAppCode
from app.services import whatsapp as svc

router = APIRouter(tags=["whatsapp"])  # private: needs a sign-in
webhook_router = APIRouter(tags=["whatsapp"])  # public: checked with Twilio's signature


def _available(c: Container) -> None:
    if c.whatsapp is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "WhatsApp is not set up on this server")


def _code_out(c: Container, code: WhatsAppCode) -> WhatsAppCodeOut:
    return WhatsAppCodeOut(code=code.code, message=f"LINK {code.code}", number=c.whatsapp_number,
                           expires_at=code.expires_at)


# ---- Your own number -----------------------------------------------------------------------------------------


@router.get("/whatsapp", response_model=WhatsAppStatusOut)
def status_(uow: UowDep, c: ContainerDep, user: UserDep):
    contact = svc.linked_contact(uow, user)
    linked = WhatsAppLinkedOut(phone=contact.phone, opted_out=contact.opted_out) if contact and contact.verified \
        else None
    return WhatsAppStatusOut(available=c.whatsapp is not None, number=c.whatsapp_number, linked=linked)


@router.post("/whatsapp/link", response_model=WhatsAppCodeOut)
def start_link(uow: UowDep, c: ContainerDep, user: UserDep):
    """A code. Send "LINK <code>" from your WhatsApp to the app's number within one hour to link that number."""
    _available(c)
    return _code_out(c, svc.start_link(uow, user))


@router.delete("/whatsapp/link", status_code=status.HTTP_204_NO_CONTENT)
def unlink(uow: UowDep, user: UserDep):
    svc.unlink(uow, user)


# ---- The numbers that get the questions of one note ------------------------------------------------------------


@router.get("/notes/{note_id}/whatsapp", response_model=list[WhatsAppSubscriberOut])
def list_numbers(note_id: int, uow: UowDep, user: UserDep):
    """The owner sees every number. A user the note is shared with sees only their own subscription."""
    note = _readable(uow, user, note_id)
    return [WhatsAppSubscriberOut.of(s, user) for s in svc.subscriptions_for(uow, user, note)]


@router.post("/notes/{note_id}/whatsapp", response_model=WhatsAppAddedOut, status_code=status.HTTP_201_CREATED)
def add_number(note_id: int, body: WhatsAppNumberIn, uow: UowDep, c: ContainerDep, user: UserDep):
    """Owner only: this number gets the questions of the note, after the person sends the code from it."""
    _available(c)
    note = _owned(uow, user, note_id)
    try:
        sub, code = svc.add_number(uow, user, note, body.phone, body.name)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None
    return WhatsAppAddedOut(subscriber=WhatsAppSubscriberOut.of(sub, user),
                            code=_code_out(c, code) if code else None)


@router.delete("/notes/{note_id}/whatsapp/{contact_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_number(note_id: int, contact_id: int, uow: UowDep, user: UserDep):
    svc.remove_number(uow, _owned(uow, user, note_id), contact_id)


@router.post("/notes/{note_id}/whatsapp/me", response_model=WhatsAppSubscriberOut,
             status_code=status.HTTP_201_CREATED)
def subscribe_me(note_id: int, uow: UowDep, c: ContainerDep, user: UserDep):
    """A user the note is shared with gets its questions on their linked WhatsApp number."""
    _available(c)
    note = _readable(uow, user, note_id)
    if note.user_id == user.id:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT,
                            "This is your note: its questions already go to your linked number.")
    try:
        return WhatsAppSubscriberOut.of(svc.subscribe_shared(uow, user, note), user)
    except ValueError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e)) from None


@router.delete("/notes/{note_id}/whatsapp/me", status_code=status.HTTP_204_NO_CONTENT)
def unsubscribe_me(note_id: int, uow: UowDep, user: UserDep):
    svc.unsubscribe_shared(uow, user, _readable(uow, user, note_id))


# ---- Twilio's webhook ----------------------------------------------------------------------------------------

EMPTY_TWIML = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


@webhook_router.post("/whatsapp/webhook", include_in_schema=False)
async def webhook(request: Request, background: BackgroundTasks, c: ContainerDep,
                  signature: Annotated[str, Header(alias="X-Twilio-Signature")] = ""):
    """Twilio calls this for each incoming WhatsApp message. The reply goes back through the API in the
    background, so Twilio gets its answer at once."""
    if c.whatsapp is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND)
    params = {k: str(v) for k, v in (await request.form()).items()}
    # Behind a proxy the server can see http:// in place of https://: TWILIO_WEBHOOK_URL gives the real URL.
    url = c.whatsapp_webhook_url or str(request.url)
    if not c.whatsapp.valid_signature(url, params, signature):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Invalid Twilio signature")
    sender = params.get("From", "")
    if sender:
        background.add_task(svc.handle_incoming, c, sender, params.get("Body", ""), params.get("ButtonPayload", ""))
    return Response(EMPTY_TWIML, media_type="text/xml")
