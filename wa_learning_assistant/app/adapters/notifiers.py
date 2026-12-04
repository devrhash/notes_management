"""Notifier adapters: Web Push (VAPID) to phones and browsers, and a console stand-in for local testing."""
from __future__ import annotations

import json
import logging

from app.interfaces import PushMessage, PushTarget, SubscriptionGone

log = logging.getLogger(__name__)


def _payload(message: PushMessage) -> str:
    return json.dumps({"title": message.title, "body": message.body, "url": message.url,
                       "tag": message.tag, "data": message.data})


class WebPushNotifier:
    """Sends through each browser's push service (Google FCM, Apple, Mozilla). Needs: pip install pywebpush."""

    def __init__(self, private_key: str, subject: str, ttl: int = 24 * 60 * 60):
        if not private_key or not subject:
            raise ValueError("VAPID_PRIVATE_KEY and VAPID_SUBJECT must be set (run scripts/generate_vapid_keys.py)")
        self.private_key, self.subject, self.ttl = private_key, subject, ttl

    def send(self, target: PushTarget, message: PushMessage) -> None:
        from pywebpush import WebPushException, webpush

        try:
            webpush(
                subscription_info={"endpoint": target.endpoint, "keys": {"p256dh": target.p256dh, "auth": target.auth}},
                data=_payload(message),
                vapid_private_key=self.private_key,
                vapid_claims={"sub": self.subject},  # a new dict each call: webpush writes into it
                ttl=self.ttl,
                timeout=10,
            )
        except WebPushException as e:
            status = getattr(e.response, "status_code", None)
            if status in (404, 410):
                raise SubscriptionGone(target.endpoint) from e
            raise


class ConsoleNotifier:
    """Prints notifications instead of sending them."""

    def send(self, target: PushTarget, message: PushMessage) -> None:
        print(f"[push to …{target.endpoint[-12:]}] {message.title}: {message.body} ({message.url})")
