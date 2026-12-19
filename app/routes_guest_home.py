"""Guests on Home (GUEST_HOME_ENABLED, 17 December 2026): a guest's own addresses. Home's page for a guest is GET /
(main.write_page, through members.allow_guest_home); its scripts call these in place of the members' ones, which
stay shut to a guest:

    POST /api/guest/kind        what a text is, by the rules (no language model), as /api/home/kind
    GET  /api/guest/candidates  the names the form offers, as /api/candidates, with no stances
    POST /api/guest/extract     the form the language model fills in from a statement, as /api/extract
    POST /api/guest/preview     the form's sentences, as /api/preview, under "A guest"
    POST /api/guest/ask         a question answered from the whole database, as /api/ask, with no member's name
    POST /guest/home            Home's box without JavaScript

None of them writes: there is no guest address for posting, a guest's question is never kept (routes_ask.run), and
the pages behind evidence links are never read for a guest (no guest address for it, and the form's script for it
is not on a guest's page). Each call to the language model counts against the guests' own limits (guest_home.take).
Every address is not found while the switch is off."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Body, Depends, Form, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field, ValidationError

from app import config, extract as reading, graph, guest_home, routes_ask
from app.members import require_guest_home, require_same_origin
from app.pages import TOO_LONG
from app.routes_home import KindRequest, kind_for
from app.text import TEXT_MAX, sentences

router = APIRouter()
GUARDS = [Depends(require_guest_home), Depends(require_same_origin)]
CHECK_THE_FORM = "Please check the form and try again."


class GuestStatement(BaseModel):
    text: str = ""


class GuestQuestion(BaseModel):
    question: str = Field(default="", max_length=5000)
    earlier: list[str] = Field(default_factory=list, max_length=20)


@router.post("/api/guest/kind", dependencies=GUARDS)
def kind(data: KindRequest) -> dict[str, str]:
    return {"kind": kind_for(data.text)}


@router.get("/api/guest/candidates", dependencies=[Depends(require_guest_home)])
def candidates() -> dict:
    return {**asdict(graph.candidates()), "held": {}}


@router.post("/api/guest/extract", dependencies=GUARDS)
def read_statement(request: Request, data: GuestStatement) -> Response:
    """One attempt at the reading (a member's gets two), counted only when the language model is called."""
    from app import main  # main loads the routers last
    error = main._text_error(data.text)
    if error is not None:
        return error
    settings = config.get_settings()
    if settings.llm_api_key and (refused := guest_home.take(request, "statement")) is not None:
        return JSONResponse({"message": refused}, status_code=429)
    names = graph.candidates() if settings.llm_api_key else reading.Candidates.empty()
    result = reading.extract(data.text, guest_home.GUEST_NAME, names, settings,
                             request_id=getattr(request.state, "request_id", None), attempts=1,
                             place=False)  # a guest's form has no Place row (decision 7, 19 December 2026)
    return JSONResponse(main.reading_body(result))


@router.post("/api/guest/preview", dependencies=GUARDS)
def preview(body: dict = Body(...)) -> Response:
    """The sentences for the form as the guest has it, and nothing kept: no reading of a link is taken from the
    request, and no place."""
    from app import main
    try:
        data = main.PostRequest.model_validate(body)
    except ValidationError:
        return JSONResponse({"message": CHECK_THE_FORM}, status_code=422)
    error = main._text_error(data.text, allow_empty=True)
    if error is not None:
        return error
    _, resolved, card = main._card_result(data)
    valid = not resolved.dropped and (not resolved.is_empty or bool(data.plain and data.text.strip()))
    return JSONResponse({"sentences": sentences(card, guest_home.GUEST_NAME, resolved), "valid": valid,
                         "dropped": resolved.dropped, "corrected": resolved.corrected,
                         "payload": card.model_dump()})


@router.post("/api/guest/ask", dependencies=GUARDS + [Depends(routes_ask.ask_on)])
def ask(request: Request, data: GuestQuestion) -> Response:
    status, body = routes_ask.run(request, data.question, data.earlier, None)
    return JSONResponse(body, status_code=status)


@router.post("/guest/home", dependencies=GUARDS)
def home_form(request: Request, text: str = Form("", max_length=4 * TEXT_MAX),
              kind: str = Form("", max_length=20)) -> Response:
    """Without JavaScript: a question is answered on Home; a statement comes back in the box with a line saying the
    form needs JavaScript, since the form is drawn by the page's script; and when the site can't tell, Home comes
    back with the two buttons."""
    from app import main
    written = text.strip()
    chosen = kind_for(text, kind)
    if chosen == "unsure":
        return main._render_index(request, text=written, unsure=True)
    if chosen == "question":
        status, body = routes_ask.run(request, text, [], None)
        if body.get("status"):
            return main._render_index(request, answer={"question": " ".join(text.split()), "result": body},
                                      status_code=status)
        return main._render_index(request, text=written, message=body["message"], status_code=status)
    if len(text) > TEXT_MAX:
        return main._render_index(request, message=TOO_LONG, text=text, status_code=413)
    return main._render_index(request, text=written, message=guest_home.NEEDS_SCRIPT if written else None)
