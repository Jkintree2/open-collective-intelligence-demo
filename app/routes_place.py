"""POST /api/place/read: the place a statement names, for the form's Place row (PLACE_READING_ENABLED)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from app import config, place_reading
from app.auth import DailyLimit, KeyedLimit, MinuteBucket
from app.members import require_access, require_same_origin
from app.routes_evidence import reader_key

router = APIRouter()

# An allowance of its own, the size of the follow-up questions', so reading a place never spends a reading of
# the form. One person: 10 forms in ten minutes. The counts start again when the site restarts.
person_limit = KeyedLimit(10, 600)
site_minute = MinuteBucket(capacity=6, period=60.0)
site_daily = DailyLimit(capacity=300)


class PlaceRequest(BaseModel):
    text: str = Field(default="", max_length=4000)


@router.post("/api/place/read", dependencies=[Depends(require_access), Depends(require_same_origin)])
def read_place(request: Request, data: PlaceRequest) -> Response:
    settings = config.get_settings()
    if not settings.place_reading_enabled:
        return JSONResponse({"message": "Not found"}, status_code=404)
    who = reader_key(request)
    found = place_reading.read_place(
        data.text, settings, request_id=getattr(request.state, "request_id", None),
        limited=lambda: not person_limit.take(who) or not site_daily.take(site_minute))
    return JSONResponse({"place": found})
