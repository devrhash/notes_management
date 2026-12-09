"""WhatsApp through Twilio: send messages with the Twilio REST API, and check the signature of Twilio's webhook.

No Twilio package is needed: the API is one form POST, and the signature is an HMAC-SHA1.

Buttons: WhatsApp buttons come from Twilio Content templates (twilio/quick-reply). Make them one time with
scripts/twilio_templates.py and put their SIDs (HX…) in TWILIO_CONTENT_*. Without a SID for a kind of message,
the message goes as plain text with a typed-reply hint ("Reply 1, 2 or 3"), which also works in the sandbox.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import logging

import httpx

from app.interfaces import WhatsAppError, WhatsAppMessage

log = logging.getLogger(__name__)

API = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
MAX_BODY = 1600  # Twilio's limit for one WhatsApp message


def twilio_signature(auth_token: str, url: str, params: dict[str, str]) -> str:
    """Twilio's X-Twilio-Signature: base64(HMAC-SHA1(auth token, url + each key and value, keys sorted))."""
    data = url + "".join(f"{key}{params[key]}" for key in sorted(params))
    digest = hmac.new(auth_token.encode(), data.encode(), hashlib.sha1).digest()
    return base64.b64encode(digest).decode()


class TwilioWhatsApp:
    def __init__(self, account_sid: str, auth_token: str, from_number: str,
                 content_sids: dict[str, str] | None = None, client: httpx.Client | None = None):
        if not (account_sid and auth_token and from_number):
            raise ValueError("TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_WHATSAPP_FROM must all be set")
        self.account_sid, self.auth_token = account_sid, auth_token
        self.from_number = from_number.removeprefix("whatsapp:")
        self.content_sids = {kind: sid for kind, sid in (content_sids or {}).items() if sid}
        self.client = client or httpx.Client(timeout=20.0)

    def send(self, message: WhatsAppMessage) -> None:
        form = {"From": f"whatsapp:{self.from_number}", "To": f"whatsapp:{message.to}"}
        content_sid = self.content_sids.get(message.kind)
        if content_sid:
            form["ContentSid"] = content_sid
            form["ContentVariables"] = json.dumps(message.variables or {"1": message.text[:1024]})
        else:
            body = f"{message.text}\n\n{message.hint}" if message.hint else message.text
            form["Body"] = body[:MAX_BODY]
        try:
            r = self.client.post(API.format(sid=self.account_sid), data=form,
                                 auth=(self.account_sid, self.auth_token))
        except httpx.HTTPError as e:
            raise WhatsAppError(f"Twilio could not be reached: {e}") from e
        if r.status_code >= 300:
            # Twilio's error JSON has "code" and "message", for example 63016: outside the 24-hour window.
            try:
                detail = r.json()
                text = f"{detail.get('code')}: {detail.get('message')}"
            except ValueError:
                text = r.text[:200]
            raise WhatsAppError(f"Twilio refused the message ({r.status_code}) {text}")

    def valid_signature(self, url: str, params: dict[str, str], signature: str) -> bool:
        if not signature:
            return False
        return hmac.compare_digest(twilio_signature(self.auth_token, url, params), signature)
