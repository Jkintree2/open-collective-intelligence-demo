"""FastAPI app: lifespan, one JSON log line per request, routes, error and asleep pages."""

from __future__ import annotations

import hashlib
import json
import logging
import sys
import time
import traceback
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import AsyncIterator, Literal
from dataclasses import asdict
from urllib.parse import quote, unquote, urlencode

from fastapi import Depends, FastAPI, Form, Query, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from app import graph, extract as reading
from app.extract import CardPayload, resolve_payload
from app.payload import PlaceItem, link_key, place_needs_country, resolve_place
from app.auth import (
    GATE_COOKIE,
    GATE_SECONDS,
    TOO_MANY_TRIES,
    WRONG_PASSPHRASE_DELAY,
    GateRequired,
    attempt_bucket,
    make_gate_token,
    passphrase_matches,
    reading_limit,
    post_spacing,
)
from app.config import HOME_SENTENCE, get_settings
from app import guest_home
from app.pages import PRIVATE_HEADERS, TOO_LONG, WAIT_BEFORE_POSTING, loggable_path, write_notice
from app.members import (
    RELOAD_AND_RETRY,
    SIGN_IN_AGAIN,
    CrossSite,
    allow_guest,
    allow_guest_home,
    current_member,
    is_guest,
    member_key,
    posting_identity,
    require_access,
    require_same_origin,
    safe_next,
    wants_json,
)
from app.graph import RecordAsleep
from app.routes_stances import solution_anchor
from app.routes_item_pages import about_evidence, about_solution, evidence_href, solution_href
from app import graph_own_posts
from app import guest as guests, home, home_lists
from app.text import TARGET_WORDS, TEXT_MAX, clean_name, count_line, make_key, relative_time, sentences
from app import check, confidence, graph_accounts, graph_evidence, graph_item_pages, graph_places, places, search, sides, tidy
from app import graph_stances

settings = get_settings()

BASE = Path(__file__).resolve().parent
def _member_context(request: Request) -> dict:
    # What require_access found for this request; pages outside the door have no member. A guest (GUEST_VIEW_ENABLED,
    # signed out) also gets the band's address and the way back here after signing in.
    context = {"member": getattr(request.state, "member", None), "guest": is_guest(request)}
    if context["guest"]:
        here = request.url.path + ("?" + request.url.query if request.url.query else "")
        context["guest_contact"] = settings.guest_contact_email
        context["guest_home"] = settings.guest_home_enabled  # guests on Home: the menu's Home, the band's words
        context["guest_next"] = quote(safe_next(here), safe="/")
    return context


templates = Jinja2Templates(directory=str(BASE / "templates"), context_processors=[_member_context])
templates.env.globals["site_name"] = settings.site_name
# The script and style links carry a hash of the files, so a phone fetches them again after a change.
templates.env.globals["asset_version"] = hashlib.sha256(
    b"".join(path.read_bytes() for path in sorted((BASE / "static").iterdir()) if path.is_file())
).hexdigest()[:10]
templates.env.filters["anchor"] = solution_anchor


def switches() -> dict[str, bool]:
    """Phase 3's switches for templates, read when the page is drawn (tests replace main.settings)."""
    return settings.switches


templates.env.globals["switches"] = switches
templates.env.globals["home_on"] = home.home_on
templates.env.globals["home_asks"] = home.home_asks

DISPLAY_NAME_MAX = 120
FEED_LIMIT = 60
SORTS = (("people", "Most people"), ("recent", "Most recent"), ("evidence", "Most evidence"))
# Display verbs from docs/planning/03_schema.md; PART_OF has no sentence.
VERBS = {
    "CLAIM": "claims",
    "SUBMIT": "submits evidence",
    "PROPOSE": "proposes solution",
    "HAVE_PROPOSED": "has proposed",
    "SUPPORTS": "supports",
    "REFUTES": "refutes",
    "APPROVE": "approves",
    "OPPOSE": "opposes",
}
NAME_COOKIE = "oci_name"
ANON_COOKIE = "oci_anon"
YEAR_SECONDS = 365 * 86400

# Client facing copy, word for word from docs/planning/04_interface.md.
WRONG_PASSPHRASE = "That passphrase did not match. Check the message from John and try again."
NOT_ANSWERING = "The language model is not answering right now. You can fill in the form by hand, or try again in a minute."
NOT_FOUND = "We could not find an issue, a claim, evidence or a solution in that. If you meant to make one, fill in the form below, or change the text and read it again."
ENGLISH_ONLY = "This demo reads English only for now."
READING_LIMIT = "Too many requests. Please wait a minute or fill in the form by hand."
PLACE_NEEDS_COUNTRY = "Please choose the country for this town or area."

log = logging.getLogger("oci")


def _configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    log.handlers[:] = [handler]
    log.setLevel(logging.INFO)
    log.propagate = False
    # One line per request comes from the middleware below.
    logging.getLogger("uvicorn.access").disabled = True


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    _configure_logging()
    graph.open_driver(settings)
    try:
        graph.ensure_constraints(places=settings.places_enabled, asking=settings.ask_enabled)
    except RecordAsleep as exc:
        log.warning(json.dumps({"event": "constraints_skipped", "error": str(exc)}))
    yield
    graph.close_driver()


class HeadAsGet:
    """UptimeRobot's free monitors check a site with HEAD, and FastAPI's GET routes answer only GET (405, so
    the monitor reads the site as down). A HEAD request runs its GET route, so /health still reads the
    database, and goes back without the body."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["method"] != "HEAD":
            await self.app(scope, receive, send)
            return

        async def without_body(message: Message) -> None:
            await send({**message, "body": b""} if message["type"] == "http.response.body" else message)

        await self.app({**scope, "method": "GET"}, receive, without_body)


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
app.mount("/static", StaticFiles(directory=str(BASE / "static")), name="static")
# Added before log_request below, so it runs inside it and the log line still says HEAD.
app.add_middleware(HeadAsGet)


@app.middleware("http")
async def log_request(request: Request, call_next):  # type: ignore[no-untyped-def]
    request.state.request_id = uuid.uuid4().hex[:12]
    started = time.perf_counter()
    status = 500
    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        log.info(
            json.dumps(
                {
                    "method": request.method,
                    "path": loggable_path(request.url.path),
                    "status": status,
                    "ms": round((time.perf_counter() - started) * 1000),
                    "request_id": request.state.request_id,
                }
            )
        )


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def _set_cookie(response: Response, key: str, value: str, max_age: int) -> None:
    response.set_cookie(
        key,
        value,
        max_age=max_age,
        httponly=True,
        samesite="lax",
        secure=not settings.is_local,
    )


def _safe_next(next_path: str | None) -> str:
    return safe_next(next_path)


def _issue_href(key: str | None) -> str:
    return f"/issues/{quote(key, safe='')}" if key else "/issues"


CHIP_PAGES = {"Issue": _issue_href, "Solution": solution_href, "Evidence": evidence_href}


def _decorate_posts(posts: list[dict], me: str | None = None, guest: bool = False) -> list[dict]:
    """Relative times, chips and the sentence list for a page of posts. Since v0.3 a page may hold questions too
    (home_lists, kind "question"): they get their times only. For a guest (GUEST_VIEW_ENABLED) a member's name
    reads "A member", in the byline and in each sentence."""
    now = datetime.now(timezone.utc)
    ids = [post["id"] for post in posts if post.get("kind") != "question"]
    structure = graph.post_structure(ids)
    # Only a member has own posts (with accounts off `me` is None and the record is asked nothing more).
    flags = graph_own_posts.post_flags(me, ids) if me else {}
    # Phase 3: the place under a post (Q44), read only with PLACES_ENABLED.
    placed = graph_places.post_places(ids) if settings.places_enabled and not guest else {}  # a guest sees none
    for post in posts:
        created = post.get("created_at")
        post["when"] = relative_time(created, now) if created else ""
        post["absolute"] = created.strftime("%Y-%m-%d %H:%M UTC") if created else ""
        post["iso"] = created.isoformat() if created else ""
        if post.get("kind") == "question":
            continue
        if guest:
            guests.byline(post)
        flag = flags.get(post["id"], {})
        post["mine"] = bool(flag.get("mine")) and not post.get("seed")
        post["edited"] = flag.get("edited_at") is not None
        if post["id"] in placed:  # never for a guest (Fable's review, 15 December): theirs are not read
            post["place"] = places.place_text(placed[post["id"]]["country"], placed[post["id"]]["area"])
        rows = structure.get(post["id"], [])
        chips: dict[tuple[str, str], dict] = {}
        sentences: list[str] = []
        for row in rows:
            named = _stance_issue(row)
            for label, key, name in ((("Issue", named["key"], named["name"]),) if named else ()) + (
                    (row["from_label"], row["from_key"], row["from_name"]), (row["to_label"], row["to_key"], row["to_name"])):
                if label not in CHIP_PAGES or not key or (label, key) in chips:
                    continue
                # GitHub issue 55: a solution or evidence chip opens its own page, as an issue chip does.
                chips[(label, key)] = {"label": label, "key": key, "name": name, "href": CHIP_PAGES[label](key)}
            verb = VERBS.get(row["rel"])
            if verb:
                subject = "Anonymous" if row["from_label"] == "Person" and row.get("anonymous") else row["from_name"]
                if guest and row["from_label"] == "Person" and subject != "Anonymous":
                    subject = guests.A_MEMBER
                kind = TARGET_WORDS.get(row["to_label"], "") + " " if row["rel"] in ("SUPPORTS", "REFUTES") else ""
                sentences.append(f"{subject or 'Anonymous'} {verb} {kind}{row['to_name']}")
        post["chips"] = list(chips.values())
        post["sentences"] = sentences
    return posts


def _stance_issue(row: dict) -> dict | None:
    """The issue a post's card named for its stance on a solution, while the solution is still proposed for it.
    A stance on a solution already under that issue claims nothing (GitHub issue 4), so no edge of the post
    reaches the issue; the card's payload still names it (John, 9 November 2026)."""
    if row["rel"] not in ("APPROVE", "OPPOSE") or not row.get("payload"):
        return None
    try:
        solutions = json.loads(row["payload"]).get("solutions") or []
    except (ValueError, AttributeError):
        return None
    named = next((item.get("for_issue_key") for item in solutions
                  if isinstance(item, dict) and item.get("key") == row["to_key"]), None)
    return next((home for home in row.get("homes") or [] if home["key"] == named), None)


def _about_issue(key: str | None) -> dict | None:
    """What the record already holds for the issue the writer arrived from (C7)."""
    if not key:
        return None
    header = graph.issue_header(key)
    if header is None:
        return None
    return {
        "kind": "issue",
        "key": key,
        "issue": header,
        "solutions": graph.issue_solutions(key),
        "evidence": graph.issue_evidence(key),
        "href": _issue_href(key),
    }


def _feed_posts(request: Request, *, mixed: bool) -> list[dict]:
    """The latest statements; mixed (Home with asking, John, 7 November), with everyone's latest questions too,
    newest first, as many in all as the feed holds, and the reader's own unanswered questions (John, 14 November).
    Only what is shown is decorated."""
    posts = graph.list_posts(FEED_LIMIT)
    if mixed:
        posts = home_lists.mixed(posts, home_lists.everyones_questions(FEED_LIMIT, member_key(request)), FEED_LIMIT)
    return _decorate_posts(posts, me=member_key(request))


def _render_index(
    request: Request,
    *,
    message: str | None = None,
    text: str = "",
    status_code: int = 200,
    about: dict | None = None,
    notice: str | None = None,
    editing: dict | None = None,
    unsure: bool = False,
    start: bool = False,
    answer: dict | None = None,
) -> Response:
    # Guests on Home (GUEST_HOME_ENABLED): a guest gets Home whatever HOME_ENABLED says, with asking when Ask is on,
    # the statements with no member's name and no kept questions, and no reading of evidence links. `answer` is a
    # guest's question answered without JavaScript ({question, result}).
    guest = is_guest(request)
    home_page = editing is None and (guest or home.home_on(request))
    home_ask = home_page and (settings.ask_enabled if guest else home.home_asks(request))
    posts = _decorate_posts(graph.list_posts(FEED_LIMIT), guest=True) if guest \
        else _feed_posts(request, mixed=home_ask)
    if about is not None and about["kind"] != "evidence":  # the panel's positions say the member's own (Q58)
        about = {**about, "held": graph_stances.held_stances(member_key(request))}
    name = unquote(request.cookies.get(NAME_COOKIE, ""))
    return templates.TemplateResponse(
        request,
        "index.html",
        {
            "site_sentence": settings.site_sentence,
            "home_sentence": guest_home.sentence(home_ask) if guest else HOME_SENTENCE,
            "answer": answer,
            "posts": posts,
            "name": name,
            "message": message,
            "notice": notice,
            "text": text,
            "about": about,
            "editing": editing,
            # v0.3 Home: the two buttons when the site can't tell a statement from a question, and a text brought
            # from the box on another page for home.js to carry on with.
            "unsure": unsure,
            "start": start,
            "home_page": home_page,
            "home_ask": home_ask,
            # Phase 2: the card reads evidence links only with the flag and a reading service; with the
            # flag alone a row with no link still says so (revision round).
            "evidence_check": settings.evidence_check_enabled and not guest,
            "evidence_read": settings.evidence_check_enabled and bool(settings.llm_api_key) and not guest,
            # No language model: nothing reads a statement, so the card never says one is unread.
            "reading_on": bool(settings.llm_api_key),
        },
        status_code=status_code,
        headers=PRIVATE_HEADERS if guest else None,  # one address, a guest's copy and a member's: never cached
    )


def _near(request: Request, country: str | None, area: str | None) -> dict:
    """The Issues page's Near filter (Phase 3). Asked (Show pressed): the place it filters by, or none. Not
    asked: the form starts at the member's last placed post (Q43), else the account's country."""
    asked = country is not None or area is not None
    # The list sends a code; country_code() takes a code only in capitals (a lower-case "de" could be a word).
    country = country.strip().upper() if country and len(country.strip()) == 2 else country
    code, area = places.country_code(country), places.clean_area(area) or ""
    me = member_key(request)
    if not asked and me:
        last = graph_places.last_place(me)
        if last:
            code, area = last["country"], last["area"] or ""
        else:
            code = places.country_code((graph_accounts.own_details(me) or {}).get("country"))
    near = {"countries": places.choices(), "country": code or "", "area": area, "place": None, "query": "",
            "no_country": asked and bool(area) and not code}
    if asked and code:
        near["area_key"] = places.area_key(area)
        near["area"] = area if near["area_key"] else ""
        near["place"] = places.place_text(code, near["area"])
        area = near["area"]
        near["query"] = "&" + urlencode({"country": code, "area": area})
    return near


def _only_near(grouped: list[dict], keys: set[str]) -> list[dict]:
    """A top-level issue that is near, or has a near sub-issue, with only its near sub-issues; counts unchanged."""
    kept = []
    for issue in grouped:
        children = [child for child in issue["children"] if child["key"] in keys]
        if issue["key"] in keys or children:
            kept.append({**issue, "children": children})
    return kept


@app.get("/issues", response_class=HTMLResponse, dependencies=[Depends(allow_guest)])
def issues_page(request: Request, sort: str = Query("people"), q: str = Query(""),
                country: str | None = Query(None), area: str | None = Query(None)) -> Response:
    sort = sort if sort in graph.SORTS else "people"
    words = " ".join(q.split())[:search.MAX_CHARS]
    near = _near(request, country, area) if settings.places_enabled else None
    if words:
        results = search.run(words, lambda posts: _decorate_posts(posts, me=member_key(request),
                                                                  guest=is_guest(request)))
        return templates.TemplateResponse(request, "issues.html", {
            "issues": [], "sort": sort, "sorts": SORTS, "q": words, "results": results, "near": near},
            headers=PRIVATE_HEADERS)
    grouped = graph.group_issues(graph.list_issues(), sort)
    for issue in grouped:
        issue["line"] = count_line(issue)
        for child in issue["children"]:
            child["line"] = count_line(child)
    if near and near["place"]:
        started = time.monotonic()
        grouped = _only_near(grouped, graph_places.issues_near(near["country"], near["area_key"]))
        log.info(json.dumps({"event": "near", "request_id": _request_id(request),
                             "by": "area" if near["area_key"] else "country", "issues": len(grouped),
                             "latency_ms": round((time.monotonic() - started) * 1000)}))
    return templates.TemplateResponse(request, "issues.html", {
        "issues": grouped, "sort": sort, "sorts": SORTS, "q": "", "results": None, "near": near},
        headers=PRIVATE_HEADERS)


@app.get("/issues/{key}", response_class=HTMLResponse, dependencies=[Depends(allow_guest)])
def issue_page(request: Request, key: str) -> Response:
    header = graph.issue_header(key)
    if header is None:
        return RedirectResponse("/issues", status_code=303)
    guest = is_guest(request)
    solutions = graph.issue_solutions(key, me=member_key(request), ranked=settings.accounts_enabled)
    evidence = graph.issue_evidence(key)
    claimants = graph.issue_claimants(key)
    if guest:  # the counts stay, the names go (GUEST_VIEW_ENABLED)
        claimants = guests.without_names(claimants, "names")
        evidence = [guests.without_names(item, "submitted_by") for item in evidence]
    if settings.evidence_check_enabled:
        confidence.annotate(key, evidence, solutions, graph_evidence.issue_confidence(key))
    from app.routes_ask import recent_questions  # the router's own reader; imported here, as routers load last
    return templates.TemplateResponse(
        request,
        "issue.html",
        {
            "issue": header,
            "claimants": claimants,
            "solutions": solutions,
            "evidence": evidence,
            "posts": _decorate_posts(graph.issue_posts(key, FEED_LIMIT), me=member_key(request), guest=guest),
            "tidy": tidy.page_context(request, header),
            # A guest never reads the kept questions (nor Ask, which costs a call to the language model).
            "recent_questions": recent_questions(key) if settings.ask_enabled and not guest else [],
        },
        headers=PRIVATE_HEADERS,  # one address, a guest's copy and a member's: never cached (Fable, 15 December)
    )


@app.get("/enter", response_class=HTMLResponse)
def enter_form(request: Request, next: str = "/") -> Response:
    if settings.accounts_enabled:
        return RedirectResponse(f"/sign-in?next={quote(_safe_next(next), safe='/')}", status_code=303)
    return templates.TemplateResponse(
        request, "enter.html", {"next": _safe_next(next), "message": None}
    )


@app.post("/enter")
def enter_submit(
    request: Request, passphrase: str = Form(""), next: str = Form("/")
) -> Response:
    if settings.accounts_enabled:
        return RedirectResponse(f"/sign-in?next={quote(_safe_next(next), safe='/')}", status_code=303)
    target = _safe_next(next)
    if passphrase_matches(passphrase):
        response = RedirectResponse(target, status_code=303)
        _set_cookie(response, GATE_COOKIE, make_gate_token(), GATE_SECONDS)
        return response
    if not attempt_bucket.take():
        return templates.TemplateResponse(
            request, "enter.html", {"next": target, "message": TOO_MANY_TRIES}, status_code=429
        )
    time.sleep(WRONG_PASSPHRASE_DELAY)
    return templates.TemplateResponse(
        request, "enter.html", {"next": target, "message": WRONG_PASSPHRASE}
    )


@app.get("/", response_class=HTMLResponse, dependencies=[Depends(allow_guest_home)])
def write_page(request: Request, issue: str | None = Query(None, max_length=200),
               solution: str | None = Query(None, max_length=400), evidence: str | None = Query(None, max_length=400),
               done: str | None = Query(None, max_length=20)) -> Response:
    if is_guest(request):  # guests on Home: Home alone, about no item
        return _render_index(request)
    return _render_index(request, about=about_for(issue, solution, evidence),
                         notice=write_notice(done, current_member(request)))


def about_for(issue: str | None, solution: str | None, evidence: str | None) -> dict | None:
    """What the database holds about the item the writer came from (GitHub issue 55: an issue, a solution or a piece
    of evidence), with its kind and key, so Home writes and asks about it (John, 9 November); None when it is not in
    the record."""
    for key, read in ((issue, _about_issue), (solution, about_solution), (evidence, about_evidence)):
        if key:
            return read(key)
    return None


def _valid_anon_id(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return str(uuid.UUID(value))
    except ValueError:
        return None


@app.post("/posts", dependencies=[Depends(require_access), Depends(require_same_origin)])
def create_post(
    request: Request,
    display_name: str = Form(""),
    anonymous: str | None = Form(None),
    text: str = Form(""),
) -> Response:
    if len(text) > TEXT_MAX:
        return _render_index(request, message=TOO_LONG, text=text, status_code=413)
    text = text.strip()
    if not text:
        return RedirectResponse("/", status_code=303)
    member = current_member(request)
    if member is not None:
        identity = posting_identity(member, bool(anonymous))
        if not post_spacing.take(identity[0]):
            return _render_index(request, message=WAIT_BEFORE_POSTING, text=text, status_code=429)
        graph.create_raw_post(*identity, text)
        return RedirectResponse("/", status_code=303)
    name = _display_name(display_name)
    # A ticked box, an empty name or a name with no usable key all post anonymously.
    post_anonymously = bool(anonymous) or make_key(name) is None
    response = RedirectResponse("/", status_code=303)
    if post_anonymously:
        anon_id = _valid_anon_id(request.cookies.get(ANON_COOKIE)) or str(uuid.uuid4())
        key = graph.person_key(None, True, anon_id)
        if not post_spacing.take(key):
            return _render_index(request, message=WAIT_BEFORE_POSTING, text=text, status_code=429)
        graph.create_raw_post(key, None, True, None, text)
        _set_cookie(response, ANON_COOKIE, anon_id, YEAR_SECONDS)
    else:
        key = graph.person_key(name, False, None)
        if not post_spacing.take(key):
            return _render_index(request, message=WAIT_BEFORE_POSTING, text=text, status_code=429)
        graph.create_raw_post(key, name, False, name, text)
        _set_cookie(response, NAME_COOKIE, quote(name), YEAR_SECONDS)
    return response


@app.get("/health")
def health_check() -> dict[str, object]:
    return {"ok": True, "nodes": graph.health()}


class ReadingRequest(BaseModel):
    text: str
    display_name: str = Field(default="", max_length=120)
    anonymous: bool = False
    issue: str | None = Field(default=None, max_length=200)
    # GitHub issue 55: the write page opened from a solution's or a piece of evidence's page.
    solution: str | None = Field(default=None, max_length=400)
    evidence: str | None = Field(default=None, max_length=400)


def _writing_about(data: ReadingRequest, candidates: reading.Candidates) -> reading.WritingAbout:
    """The issue's key, or since GitHub issue 55 ("solution", key) or ("evidence", key). One older than the newest
    200 the candidates hold is added to them, so the reading sees it and the card finds it in the record."""
    if data.issue or not (data.solution or data.evidence):
        return data.issue
    if data.solution:
        if settings.llm_api_key and data.solution not in candidates.solutions \
                and (row := graph_item_pages.solution(data.solution)):
            candidates.solutions[data.solution] = row["name"]
            candidates.solution_issues[data.solution] = [item["name"] for item in row["issues"]]
        return ("solution", data.solution)
    if settings.llm_api_key and data.evidence not in candidates.evidence \
            and (row := graph_item_pages.evidence(data.evidence)):
        candidates.evidence[data.evidence] = row["name"]
    return ("evidence", data.evidence)


class PostRequest(CardPayload):
    text: str
    display_name: str = Field(default="", max_length=120)
    anonymous: bool = False
    source: Literal["model", "manual"] = "manual"
    extraction_raw: str | None = Field(default=None, max_length=32000)
    model: str | None = Field(default=None, max_length=120)
    latency_ms: int | None = Field(default=None, ge=0, le=300000)
    plain: bool = False
    # Phase 3: the Place row, sent only by place.js (PLACES_ENABLED); ignored while the switch is unset.
    place: PlaceItem | None = None


def card_place(data: CardPayload) -> dict | None:
    """The post's place properties from the card, or None to write none (and, editing, keep the post's)."""
    sent = getattr(data, "place", None)
    return resolve_place(sent) if settings.places_enabled and sent is not None else None


def card_place_text(data: CardPayload) -> str | None:
    """The card's place as read under a post ("St. Louis, United States"), for the list under the card."""
    placed = card_place(data)
    return places.place_text(placed["place_country"], placed["place_area"]) if placed else None


def place_problem(data: CardPayload) -> bool:
    """A town or area with no country: the card says so and Post waits (04_interface.md)."""
    return settings.places_enabled and place_needs_country(getattr(data, "place", None))


def _display_name(raw: str) -> str:
    """The cleaned name a post is credited to. Names on the card go to 300 characters, but a
    person's name is a 120 character field in the form and in the card request, so a hand made
    request cannot make it longer here either."""
    return clean_name(raw)[:DISPLAY_NAME_MAX].strip()


def _text_error(text: str, *, allow_empty: bool = False) -> Response | None:
    if len(text) > TEXT_MAX:
        return JSONResponse({"message": TOO_LONG}, status_code=413)
    if not text.strip() and not allow_empty:
        return JSONResponse({"message": "Please write a statement first."}, status_code=422)
    return None


def _poster(data: ReadingRequest | PostRequest, member=None) -> tuple[str | None, bool]:
    if member is not None:
        _, name, anonymous, _ = posting_identity(member, data.anonymous)
        return name, anonymous
    name = _display_name(data.display_name)
    anonymous = data.anonymous or make_key(name) is None
    return (None if anonymous else name), anonymous


@app.get("/api/candidates", dependencies=[Depends(require_access)])
def card_candidates(request: Request) -> dict:
    # `held`: the member's own stances, so the form says "You approve this already." (John, 9 November 2026).
    return {**asdict(graph.candidates()), "held": graph_stances.held_stances(member_key(request))}


@app.get("/api/place", dependencies=[Depends(require_access)])
def place_choices() -> Response:
    """Phase 3: the Place row's list. A new post starts at "Not about one place", not the account's country
    (John, 9 November 2026), so the account is not read."""
    if not settings.places_enabled:
        return JSONResponse({"message": "Not found"}, status_code=404)
    answer = {"not_one_place": places.NOT_ONE_PLACE, "choices": places.choices()}
    # The Place row filled in for the writer (John, 19 December 2026): named only when on, so with both switches
    # unset the answer is as it was.
    if settings.place_prefill_enabled:
        answer["prefill"] = True
    if settings.place_reading_enabled:
        answer["reading"] = True
    return JSONResponse(answer)


SUGGEST_ISSUES, SUGGEST_EVIDENCE = 3, 5


@app.get("/api/place/suggest", dependencies=[Depends(require_access)])
def place_suggestion(issue: list[str] = Query(default=[]), evidence: list[str] = Query(default=[]),
                     link: list[str] = Query(default=[])) -> Response:
    """The place earlier statements agree on, for a new statement's Place row (PLACE_PREFILL_ENABLED; John,
    19 December 2026). Each issue named on the form gives the place its posts agree on (Q72, places.agreed_place),
    and so does each piece of evidence already in the database, found by its link or its name (Q73); the answer is
    the one place every piece of evidence with a place agrees on, else the one every issue agrees on."""
    if not settings.place_prefill_enabled:
        return JSONResponse({"message": "Not found"}, status_code=404)
    found, source = None, None
    if evidence or link:
        known = graph.candidates()
        keys = [known.evidence_links.get(link_key(url[:300])) for url in link[:SUGGEST_EVIDENCE]]
        keys += [key for name in evidence[:SUGGEST_EVIDENCE] if (key := make_key(name[:300])) in known.evidence]
        keys = [key for key in dict.fromkeys(keys) if key]
        found = places.one_place([places.agreed_place(graph_places.evidence_post_places(key)) for key in keys])
        source = "evidence" if found else None
    if found is None:
        keys = [key for name in issue[:SUGGEST_ISSUES] if (key := make_key(name[:300]))]
        found = places.one_place([places.agreed_place(graph_places.issue_post_places(key))
                                  for key in dict.fromkeys(keys)])
        source = "issue" if found else None
    return JSONResponse({"place": found, "source": source})


@app.post("/api/extract", dependencies=[Depends(require_access), Depends(require_same_origin)])
def read_statement(request: Request, data: ReadingRequest) -> Response:
    error = _text_error(data.text)
    if error is not None:
        return error
    # The budget belongs to the reading service. Without a key the card opens empty and no
    # request is made, so that path must not spend anyone's allowance.
    if settings.llm_api_key and not reading_limit.take(attempt_bucket):
        return JSONResponse({"message": READING_LIMIT}, status_code=429)
    name, _ = _poster(data, current_member(request))
    candidates = graph.candidates() if settings.llm_api_key else reading.Candidates.empty()
    result = reading.extract(data.text, name or "Anonymous", candidates, settings,
                             request_id=_request_id(request), writing_about=_writing_about(data, candidates))
    return JSONResponse(reading_body(result, place=settings.place_reading_enabled))


def reading_body(result, *, place: bool = False) -> dict:
    """What the form's script gets back from a reading (also a guest's, routes_guest_home, which never asks for a
    place). With `place` (PLACE_READING_ENABLED) the payload also carries `place_suggested`, the place the
    statement names, for place.js to offer; the card's script hands the payload to the Place row and never posts
    it, so the writer's own choice is what Post sends."""
    if result is None:
        return {"payload": {"found": False}, "message": NOT_ANSWERING, "source": "manual"}
    message = ENGLISH_ONLY if not result.payload.language_ok else NOT_FOUND if not result.payload.found else ""
    payload = result.payload.model_dump()
    if place and result.payload.found and result.payload.language_ok and result.place is not None:
        resolved = resolve_place(result.place)
        if resolved["place_country"]:
            payload["place_suggested"] = {"country": resolved["place_country"], "area": resolved["place_area"]}
    return {"payload": payload, "message": message,
            "source": "model" if result.payload.found else "manual", "extraction_raw": result.extraction_raw,
            "model": result.model, "latency_ms": result.latency_ms, "shortened": result.shortened}


def _card_result(data: PostRequest):
    candidates = graph.candidates()
    incoming = data.model_copy(update={"found": True, "language_ok": True})
    resolved = resolve_payload(incoming, candidates)
    card = reading.prepared_card(incoming, candidates)
    return candidates, resolved, card


def _kept_checks(data: PostRequest, resolved, candidates) -> dict | None:
    """Phase 2: each evidence row's reading, kept only when this site made it (03_schema.md), with the
    writer's statement beside a page read the other way (issue 29); None with the flag unset."""
    if not settings.evidence_check_enabled:
        return None
    kept = check.kept_checks(data.evidence, resolved.evidence, data.text)
    return sides.attach(resolved.evidence, kept, lambda: candidates.evidence_links.values())


@app.post("/api/preview", dependencies=[Depends(require_access), Depends(require_same_origin)])
def preview_card(request: Request, data: PostRequest) -> Response:
    error = _text_error(data.text, allow_empty=True)
    if error is not None:
        return error
    candidates, resolved, card = _card_result(data)
    name, _ = _poster(data, current_member(request))
    valid = not resolved.dropped and (not resolved.is_empty or bool(data.plain and data.text.strip()))
    valid = valid and not place_problem(data)
    both = sides.statements(_kept_checks(data, resolved, candidates))
    return JSONResponse({"sentences": sentences(card, name or "Anonymous", resolved, both, card_place_text(data)),
                         "valid": valid,
                         "dropped": resolved.dropped, "corrected": resolved.corrected,
                         "payload": card.model_dump()})


@app.post("/api/posts", dependencies=[Depends(require_access), Depends(require_same_origin)])
def post_card(request: Request, data: PostRequest) -> Response:
    error = _text_error(data.text, allow_empty=True)
    if error is not None:
        return error
    candidates, resolved, card = _card_result(data)
    if resolved.dropped or (resolved.is_empty and not (data.plain and data.text.strip())):
        return JSONResponse({"message": "Please check the form before posting.",
                             "dropped": resolved.dropped}, status_code=422)
    if place_problem(data):
        return JSONResponse({"message": PLACE_NEEDS_COUNTRY}, status_code=422)
    member = current_member(request)
    if member is not None:
        person_key, name, anonymous, _ = posting_identity(member, data.anonymous)
        anon_id = None
    else:
        name, anonymous = _poster(data)
        anon_id = (_valid_anon_id(request.cookies.get(ANON_COOKIE)) or str(uuid.uuid4())) if anonymous else None
        person_key = graph.person_key(name, anonymous, anon_id)
    if not post_spacing.take(person_key):
        return JSONResponse({"message": WAIT_BEFORE_POSTING}, status_code=429)
    source = data.source if not resolved.is_empty else "manual"
    checks = _kept_checks(data, resolved, candidates)
    # An empty box means the statement is composed from the form, so the post is the tester's own
    # however the card was first filled in; its sentences become the statement and the source is manual.
    statement = data.text.strip() or (". ".join(sentences(card, name or "Anonymous", resolved,
                                                          sides.statements(checks))) + ".")[:TEXT_MAX]
    if not data.text.strip():
        source = "manual"
    edited, found = False, None
    if data.extraction_raw:
        try:
            original = reading.prepared_card(reading.parse_payload(data.extraction_raw), candidates, data.text)
            edited = any(getattr(original, key) != getattr(card, key) for key in ("issues", "solutions", "evidence"))
            # Kept beside the post for the back room's readings changed by their writers (readings.py).
            found = resolve_payload(original, candidates).as_json()
        except (ValueError, RecursionError):
            edited = True
    # What the reading service returned is kept whenever it returned something, even when the tester
    # emptied the card or the box, so "it did something weird" can be answered from the one post.
    try:
        post_id = graph.merge_post(person_key, name, anonymous, name,
                                    statement, resolved, source=source,
                                    extraction_raw=data.extraction_raw, model=data.model,
                                    latency_ms=data.latency_ms,
                                    request_id=_request_id(request), edited=edited,
                                    one_stance=settings.accounts_enabled, checks=checks, place=card_place(data),
                                    reading_payload=found)
    except Exception:
        # Nothing was saved, so the twenty seconds are not taken (review, 11 November 2026).
        post_spacing.give_back(person_key)
        raise
    response = JSONResponse({"id": post_id, "message": "Added to the database"}, status_code=201)
    if member is None:
        if anonymous:
            _set_cookie(response, ANON_COOKIE, anon_id, YEAR_SECONDS)
        else:
            _set_cookie(response, NAME_COOKIE, quote(name), YEAR_SECONDS)
    return response


@app.get("/feed", dependencies=[Depends(require_access)])
def feed(request: Request) -> Response:
    """card.js reloads the list from here after a post, so on Home it is the mixed list too."""
    return templates.TemplateResponse(request, "_feed.html", {"posts": _feed_posts(request, mixed=home.home_asks(request))})


@app.exception_handler(GateRequired)
async def gate_redirect(request: Request, exc: GateRequired) -> Response:
    door = "/sign-in" if settings.accounts_enabled else "/enter"
    if wants_json(request):
        message = SIGN_IN_AGAIN if settings.accounts_enabled else "Please enter the passphrase again."
        return JSONResponse({"message": message, "redirect": door}, status_code=401)
    return RedirectResponse(f"{door}?next={quote(exc.next_path, safe='/')}", status_code=303)


@app.exception_handler(CrossSite)
async def cross_site(request: Request, exc: CrossSite) -> Response:
    if wants_json(request):
        return JSONResponse({"message": RELOAD_AND_RETRY}, status_code=403)
    return templates.TemplateResponse(request, "error.html", {"message": RELOAD_AND_RETRY}, status_code=403)


@app.exception_handler(RecordAsleep)
async def record_asleep(request: Request, exc: RecordAsleep) -> Response:
    log.warning(
        json.dumps({"event": "record_asleep", "request_id": _request_id(request), "error": str(exc)})
    )
    if request.url.path == "/health":
        return JSONResponse({"ok": False}, status_code=503)
    if request.url.path.startswith("/api/"):
        return JSONResponse({"message": "The database is asleep. John needs to press Play in the Neo4j console, and it wakes up in a few minutes."}, status_code=503)
    return templates.TemplateResponse(request, "asleep.html", {}, status_code=503)


@app.exception_handler(Exception)
async def unhandled_error(request: Request, exc: Exception) -> Response:
    log.error(
        json.dumps(
            {
                "event": "error",
                "request_id": _request_id(request),
                "traceback": "".join(traceback.format_exception(exc)),
            }
        )
    )
    if request.url.path.startswith("/api/"):
        return JSONResponse({"message": "Something went wrong. Please try again in a minute."}, status_code=500)
    return templates.TemplateResponse(request, "error.html", {}, status_code=500)

# Imported after app/templates exist; routers import templates only when rendering.
from app.admin import router as admin_router
app.include_router(admin_router)


def include_routers(target: FastAPI, folder: Path = BASE, package: str = "app") -> None:
    """Each <package>/routes_*.py brings its own router, so a new page adds a file, not a line here."""
    import importlib
    for module in sorted(folder.glob("routes_*.py")):
        target.include_router(importlib.import_module(f"{package}.{module.stem}").router)


include_routers(app)
