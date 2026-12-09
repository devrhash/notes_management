"""Make the three WhatsApp button templates in Twilio (Content API), one time. Print their SIDs for .env.

    .venv/bin/python -m scripts.twilio_templates              # make the templates
    .venv/bin/python -m scripts.twilio_templates --submit     # also ask WhatsApp to approve the reminder

It reads TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN from .env. Put the printed lines in .env and on Render.

- question: the question text, with a "Show answer" button.
- answer:   the answer, with Again / Hard / Good buttons. (Typing 4 still gives Easy.)
- reminder: "You have N questions today" with a "Start review" button.

Buttons in a reply (within 24 hours of the person's last message) need no approval. Only the reminder starts a
conversation, so only the reminder needs WhatsApp's approval (category UTILITY; it can take some hours). The
button ids (START, SHOW, AGAIN, HARD, GOOD) are the commands that app/services/whatsapp.py understands.
"""
from __future__ import annotations

import argparse
import os
import sys

import httpx
from dotenv import load_dotenv

from app.config import ROOT

CONTENT_API = "https://content.twilio.com/v1/Content"

TEMPLATES = {
    "TWILIO_CONTENT_QUESTION": {
        "friendly_name": "study_question",
        "language": "en",
        "variables": {"1": "What is the power of a lens?"},
        "types": {
            "twilio/quick-reply": {"body": "{{1}}", "actions": [{"title": "Show answer", "id": "SHOW"}]},
            "twilio/text": {"body": "{{1}}\n\nReply 0 to see the answer."},
        },
    },
    "TWILIO_CONTENT_ANSWER": {
        "friendly_name": "study_answer",
        "language": "en",
        "variables": {"1": "Answer: one over the focal length"},
        "types": {
            "twilio/quick-reply": {"body": "{{1}}\n\nHow well did you remember it?",
                                   "actions": [{"title": "Again", "id": "AGAIN"}, {"title": "Hard", "id": "HARD"},
                                               {"title": "Good", "id": "GOOD"}]},
            "twilio/text": {"body": "{{1}}\n\nReply 1 Again · 2 Hard · 3 Good · 4 Easy"},
        },
    },
    "TWILIO_CONTENT_REMINDER": {
        "friendly_name": "study_reminder",
        "language": "en",
        "variables": {"1": "5"},
        "types": {
            "twilio/quick-reply": {"body": "📚 Time to review! You have {{1}} study questions due today.",
                                   "actions": [{"title": "Start review", "id": "START"}]},
            "twilio/text": {"body": "📚 Time to review! You have {{1}} study questions due today. "
                                    "Reply START to begin."},
        },
    },
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--submit", action="store_true", help="ask WhatsApp to approve the reminder template")
    args = parser.parse_args(argv)
    load_dotenv(ROOT / ".env")
    sid, token = os.environ.get("TWILIO_ACCOUNT_SID", ""), os.environ.get("TWILIO_AUTH_TOKEN", "")
    if not (sid and token):
        sys.exit("Set TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN in .env first.")

    with httpx.Client(auth=(sid, token), timeout=30.0) as client:
        made: dict[str, str] = {}
        for env_name, template in TEMPLATES.items():
            r = client.post(CONTENT_API, json=template)
            if r.status_code >= 300:
                sys.exit(f"Twilio refused {template['friendly_name']} ({r.status_code}): {r.text[:300]}")
            made[env_name] = r.json()["sid"]

        if args.submit:
            reminder = made["TWILIO_CONTENT_REMINDER"]
            r = client.post(f"{CONTENT_API}/{reminder}/ApprovalRequests/whatsapp",
                            json={"name": "study_reminder", "category": "UTILITY"})
            status = "submitted" if r.status_code < 300 else f"refused ({r.status_code}): {r.text[:300]}"
            print(f"# Reminder approval request: {status}", file=sys.stderr)

    print("# Put these lines in .env and in the Render environment:")
    for env_name, content_sid in made.items():
        print(f"{env_name}={content_sid}")


if __name__ == "__main__":
    main()
