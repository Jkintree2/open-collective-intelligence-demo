"""Guests on Home (GUEST_HOME_ENABLED, 17 December 2026; John, 16 and 17 December): a signed-out visitor may open
Home, ask a question and see the form the language model fills in from a statement, and nothing they do is kept or
posted. This file holds what a guest reads there and the limits on it, since each question and each statement read
is a call to the language model: a visitor's own count for the day and one for all visitors together, apart from
the members' limits, held in this process (a restart starts them again, as with Ask's). No Cypher, no routes."""

from __future__ import annotations

import hashlib
import json
import logging

from fastapi import Request

from app import config
from app.auth import DailyLimit, KeyedLimit, MinuteBucket

log = logging.getLogger("oci")

# Client facing, drafts for John (04_interface.md, "Guests on Home").
GUEST_NAME = "A guest"  # who the form's sentences name, in place of a member's name
SENTENCE = ("Write what you think, or ask a question, about an issue that matters to you. A question is answered "
            "from the database everyone here shares. A statement is read by the language model, which fills in a "
            "form with your issue, your claim, and any evidence and solution, so you can see how it works. Nothing "
            "is added to the database without an account.")
SENTENCE_NO_ASK = ("Write what you think about an issue that matters to you. Your statement is read by the language "
                   "model, which fills in a form with your issue, your claim, and any evidence and solution, so you "
                   "can see how it works. Nothing is added to the database without an account.")
VISITOR_LIMIT = ("You have tried this {count} times today, which is as far as a visit without an account goes. "
                 "Please come back tomorrow, or write to John Kintree at {email} and ask to be entered.")
SITE_LIMIT = ("Visitors without an account have used the language model as much as the site allows today. Please "
              "come back tomorrow, or write to John Kintree at {email} and ask to be entered.")
BUSY = "Many visitors are trying the site just now. Please wait a minute and try again."
NEEDS_SCRIPT = ("Showing the form needs JavaScript, which is switched off in this browser. Switch it on and press "
                "the button again to see the form filled in.")

# The counts are set from the settings each time one is taken (GUEST_HOME_PERSON_DAILY, GUEST_HOME_SITE_DAILY).
visitor_limit = KeyedLimit(config.DEFAULT_GUEST_HOME_PERSON_DAILY, 86400)
site_minute = MinuteBucket(capacity=5, period=60.0)  # as Ask's: a call can hold a worker for most of a minute
site_daily = DailyLimit(capacity=config.DEFAULT_GUEST_HOME_SITE_DAILY)


def sentence(asking: bool) -> str:
    return SENTENCE if asking else SENTENCE_NO_ASK


def visitor_key(request: Request) -> str:
    """One visitor, as near as the site can tell without an account: the address the request came from, hashed.
    Behind the host's proxy that address is the first one in X-Forwarded-For. A visitor who forges that header gets
    a count of their own, and the count for all visitors still holds."""
    forwarded = request.headers.get("x-forwarded-for", "").split(",")[0].strip()
    return visitor_key_for(forwarded or (request.client.host if request.client else ""))


def visitor_key_for(address: str) -> str:
    return "guest:" + hashlib.sha256(address.encode("utf-8")).hexdigest()[:16]


def take(request: Request, use: str) -> str | None:
    """Count one call to the language model for this visitor (`use`: "question" or "statement"), or the line that
    says why not. The visitor's count first, then the site's; a use the site refuses is not counted for the visitor.
    The log line holds the end of the hashed key, never the address."""
    settings = config.get_settings()
    visitor_limit.count = settings.guest_home_person_daily
    site_daily.capacity = settings.guest_home_site_daily
    key = visitor_key(request)
    refused = None
    if not visitor_limit.take(key):
        refused = VISITOR_LIMIT.format(count=settings.guest_home_person_daily, email=settings.guest_contact_email)
    elif not site_daily.take(site_minute):
        visitor_limit.give_back(key)
        refused = SITE_LIMIT.format(email=settings.guest_contact_email) \
            if site_daily.used >= site_daily.capacity else BUSY
    log.info(json.dumps({"event": "guest_home", "request_id": getattr(request.state, "request_id", None), "use": use,
                         "visitor": key[-6:], "site_used": site_daily.used,
                         "status": "refused" if refused else "ok"}))
    return refused
