"""The door for phone apps (v0.4): the "Phone app key" section's three posts on My account, and POST /mcp.

All of it sits behind DOOR_ENABLED: unset, every address here answers not found and My account is as it was.
A key is drawn once, on the page its own POST returns: never in an address, a redirect, a cookie or a log.
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.responses import RedirectResponse, Response

from app import config, door_keys, graph_door
from app.members import Member, require_member, require_same_origin

router = APIRouter()
SECTION = "/account#phone-app-key"


def door_on() -> None:
    """Every address of the door answers not found while it is off."""
    if not config.get_settings().door_enabled:
        raise HTTPException(404)


KEY_POST = [Depends(door_on), Depends(require_same_origin)]


@router.post("/account/key", dependencies=KEY_POST)
def make_key(request: Request, member: Member = Depends(require_member)) -> Response:
    """Make a key, or replace the one before it, and show it this once."""
    from app.routes_accounts import _account_page
    key, key_hash = door_keys.new_key()
    graph_door.set_key(member.key, key_hash, datetime.now(timezone.utc))
    return _account_page(request, member, new_key=key)


@router.post("/account/key/withdraw", dependencies=KEY_POST)
def withdraw_key(member: Member = Depends(require_member)) -> Response:
    graph_door.withdraw_key(member.key)
    return RedirectResponse(SECTION, status_code=303)


@router.post("/account/key/write", dependencies=KEY_POST)
def set_write(on: str = Form(""), member: Member = Depends(require_member)) -> Response:
    graph_door.set_write(member.key, on == "1")
    return RedirectResponse(SECTION, status_code=303)
