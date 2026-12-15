"""Looking without an account (GUEST_VIEW_ENABLED, 15 December 2026): /robots.txt, which asks search engines to
keep out of the whole site while signed-out visitors can read some of it. Each page a guest reads also says
noindex (base.html). Not found while the switch is off, as before."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse

from app import config

router = APIRouter()

ROBOTS = "User-agent: *\nDisallow: /\n"


@router.get("/robots.txt")
def robots() -> PlainTextResponse:
    if not config.get_settings().guest_view_enabled:
        raise HTTPException(404)
    return PlainTextResponse(ROBOTS)
