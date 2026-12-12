"""The door for phone apps (v0.4): the "Phone app key" section's three posts on My account, POST /mcp, and
GET /mcp/search.

All of it sits behind DOOR_ENABLED: unset, every address here answers not found and My account is as it was.
A key is drawn once, on the page its own POST returns: never in an address, a redirect, a cookie or a log.
"""
import json
import logging
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Form, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import RedirectResponse, Response

from app import config, door, door_keys, door_search, graph_door
from app.members import Member, require_member, require_same_origin

log = logging.getLogger("oci")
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


# POST /mcp: the Model Context Protocol over Streamable HTTP, as stateless JSON. No session id is issued, no
# event stream is opened and no cookie is read: the key in the Authorization header is the only way in.
PROTOCOL_VERSIONS = ("2025-03-26", "2025-06-18", "2025-11-25")
SERVER_INFO = {"name": "open-collective-intelligence", "version": "0.4"}
BODY_MAX = 64 * 1024
PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602


def _error(message_id, code: int, text: str) -> dict:
    return {"jsonrpc": "2.0", "id": message_id, "error": {"code": code, "message": text}}


def _result(message_id, result: dict) -> dict:
    return {"jsonrpc": "2.0", "id": message_id, "result": result}


def _json(body, status_code: int = 200) -> Response:
    return Response(json.dumps(body), status_code=status_code, media_type="application/json")


def _origin_ok(request: Request) -> bool:
    """A browser page on another site may not use the door. An app sends no Origin, or this site's own."""
    origin = request.headers.get("origin")
    if origin is None:
        return True
    try:
        host = urlsplit(origin).netloc
    except ValueError:
        return False
    site_url = config.get_settings().site_url
    return bool(host) and host in (request.url.netloc, urlsplit(site_url or "").netloc)


# Who is calling. No key, or one that opens nothing, is 401. Too many wrong keys lately is 429, and a database
# that cannot be read is 503: each with an empty body, never the website's own page, since an app reads this.
_REFUSED = {401: {"WWW-Authenticate": "Bearer"}, 429: {"Retry-After": "60"}, 503: {"Retry-After": "60"}}


def _caller(request: Request) -> tuple[door.DoorMember | None, int]:
    """(the member the request's key belongs to, 0), or (None, the status that refuses it)."""
    key = door_keys.bearer(request.headers.get("authorization"))
    if not key:
        return None, 401
    key_hash = door_keys.key_hash(key)
    if door.wrong_keys.closed_to(key_hash):
        return None, 429
    try:
        row = graph_door.member_by_key(key_hash)
    except Exception as exc:  # the database asleep or unreachable
        log.error(json.dumps({"event": "door_error", "request_id": getattr(request.state, "request_id", None),
                              "tool": "key", "error": type(exc).__name__}))
        return None, 503
    door.wrong_keys.note(key_hash, row is not None)
    if row is None:
        return None, 401
    return door.DoorMember(key=row["key"], name=row["name"], write=bool(row["write"])), 0


def _refusal(status_code: int) -> Response:
    return Response(status_code=status_code, headers=_REFUSED[status_code])


def _tool_call(message_id, params, member: door.DoorMember, request: Request, tools: list) -> dict:
    name = params.get("name") if isinstance(params, dict) else None
    arguments = params.get("arguments", {}) if isinstance(params, dict) else None
    if not isinstance(name, str) or not isinstance(arguments, dict):
        return _error(message_id, INVALID_PARAMS, "A tool call needs a name and an object of arguments.")
    # An address that lists only some of the tools answers only for those; door.call knows the whole list.
    if tools is not door.TOOLS and name not in [tool["name"] for tool in tools]:
        return _error(message_id, INVALID_PARAMS, f"Unknown tool: {name[:80]}")
    request_id = getattr(request.state, "request_id", None)
    started, failed = time.perf_counter(), False
    try:
        text = door.call(member, name, arguments, site_url=config.get_settings().site_url or "",
                         request_id=request_id)
    except door.UnknownTool:
        return _error(message_id, INVALID_PARAMS, f"Unknown tool: {name[:80]}")
    except door.Refused as refused:
        text, failed = str(refused), True
    except Exception as exc:  # a tool that breaks answers the app in plain words, never with a 500
        log.error(json.dumps({"event": "door_error", "request_id": request_id, "tool": name,
                              "error": type(exc).__name__}))
        text, failed = door.WENT_WRONG, True
    log.info(json.dumps({"event": "door", "request_id": request_id, "tool": name, "refused": failed,
                         "chars": len(text), "ms": round((time.perf_counter() - started) * 1000)}))
    return _result(message_id, {"content": [{"type": "text", "text": text}], "isError": failed})


def _answer(message, member: door.DoorMember, request: Request, tools: list) -> dict | None:
    """The answer to one JSON-RPC message, or None for one that gets none (a notification, a response)."""
    if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
        return _error(None, INVALID_REQUEST, "Not a JSON-RPC 2.0 message.")
    method = message.get("method")
    if method is None and "id" in message and ("result" in message or "error" in message):
        return None  # the app's answer to something; the door asks nothing, so there is nothing to do
    if not isinstance(method, str):
        return _error(None, INVALID_REQUEST, "Not a JSON-RPC 2.0 message.")
    if "id" not in message:
        return None
    message_id = message["id"]
    if isinstance(message_id, bool) or not isinstance(message_id, (str, int)):
        return _error(None, INVALID_REQUEST, "A request's id is text or a whole number.")
    params = message.get("params")
    if method == "initialize":
        asked = params.get("protocolVersion") if isinstance(params, dict) else None
        version = asked if isinstance(asked, str) and asked in PROTOCOL_VERSIONS else PROTOCOL_VERSIONS[-1]
        return _result(message_id, {"protocolVersion": version, "capabilities": {"tools": {}},
                                    "serverInfo": SERVER_INFO, "instructions": door.SERVER_INSTRUCTIONS})
    if method == "ping":
        return _result(message_id, {})
    if method == "tools/list":
        return _result(message_id, {"tools": tools})
    if method == "tools/call":
        return _tool_call(message_id, params, member, request, tools)
    return _error(message_id, METHOD_NOT_FOUND, f"Method not found: {method[:80]}")


def _answer_all(body, member: door.DoorMember, request: Request, tools: list) -> Response:
    if isinstance(body, list):  # several messages at once, which the 2025-03-26 version allows
        if not body:
            return _json(_error(None, INVALID_REQUEST, "An empty list of messages."), 400)
        answers = [answer for answer in (_answer(message, member, request, tools) for message in body) if answer]
        return _json(answers) if answers else Response(status_code=202)
    answer = _answer(body, member, request, tools)
    if answer is None:
        return Response(status_code=202)
    invalid = "error" in answer and answer["error"]["code"] == INVALID_REQUEST
    return _json(answer, 400 if invalid else 200)


@router.post("/mcp", dependencies=[Depends(door_on)])
async def mcp(request: Request) -> Response:
    return await _door(request, door.TOOLS)


# POST /mcp/post: the same door with post_statement alone. An app that asks for approval before every tool
# call, and gives its language model no turn afterwards, cannot answer a question through search_records
# (Hanami, 12 December 2026). Such an app asks through GET /mcp/search and is given this address for posting,
# so its language model has one tool, and no second way to look something up. The tool is described more
# sharply here: with those words a statement that began "I think" was posted with no instruction, and every
# question still went to the search. They also say to copy the evidence the statement cites and to add none:
# before they did, a small language model sometimes wrote evidence of its own into the form.
POST_ONLY = [{**tool, "description": door.POST_ONLY_DESCRIPTION} for tool in door.TOOLS
             if tool["name"] == "post_statement"]


@router.post("/mcp/post", dependencies=[Depends(door_on)])
async def mcp_post(request: Request) -> Response:
    return await _door(request, POST_ONLY)


async def _door(request: Request, tools: list) -> Response:
    if not _origin_ok(request):
        return _json(_error(None, INVALID_REQUEST, "This address is not for pages on other sites."), 403)
    member, refused = await run_in_threadpool(_caller, request)
    if member is None:  # before the body is read: a caller with no working key costs the site nothing more
        return _refusal(refused)
    version = request.headers.get("mcp-protocol-version")
    if version is not None and version not in PROTOCOL_VERSIONS:
        return _json(_error(None, INVALID_REQUEST, "Unsupported MCP-Protocol-Version."), 400)
    length = request.headers.get("content-length", "")
    if length.isdigit() and int(length) > BODY_MAX:
        return Response(status_code=413)
    raw = b""
    async for chunk in request.stream():
        raw += chunk
        if len(raw) > BODY_MAX:
            return Response(status_code=413)
    try:
        body = json.loads(raw)
    except (ValueError, RecursionError):  # not JSON, or nested too deep to read
        return _json(_error(None, PARSE_ERROR, "The body is not JSON."), 400)
    return await run_in_threadpool(_answer_all, body, member, request, tools)


# GET /mcp/search: the door's finds for a phone app's own search setting, in the shape such a setting reads
# from a SearXNG instance: ?q=the question, answered with {"results": [{"title", "content", "url"}]}. The same
# key opens it, and a search is one read. The app puts the question in the address, so the log never holds
# the query string (the request log keeps the path only) and nothing here logs it.
def _found(query: str, results: list, status_code: int = 200) -> Response:
    return Response(json.dumps({"query": query, "results": results}), status_code=status_code,
                    media_type="application/json", headers={"Cache-Control": "no-store"})


@router.get("/mcp/search", dependencies=[Depends(door_on)])
def mcp_search(request: Request, q: str = "") -> Response:
    if not _origin_ok(request):
        return Response(status_code=403)
    member, refused = _caller(request)
    if member is None:
        return _refusal(refused)
    question = q[:door_search.QUESTION_CHARS]
    request_id = getattr(request.state, "request_id", None)
    started, status_code, results = time.perf_counter(), 200, []
    try:
        settings = config.get_settings()
        results = door_search.results(member, question, site_url=settings.site_url or "",
                                      site_name=settings.site_name)
    except door.Refused:
        status_code = 429
    except Exception as exc:  # a search that breaks tells the app nothing, and is never a 500
        log.error(json.dumps({"event": "door_error", "request_id": request_id, "tool": "search",
                              "error": type(exc).__name__}))
        status_code = 503
    log.info(json.dumps({"event": "door", "request_id": request_id, "tool": "search",
                         "refused": status_code != 200, "results": len(results),
                         "ms": round((time.perf_counter() - started) * 1000)}))
    return _found(question, results, status_code)


# Any other method on the door's addresses. Without these the site would answer "method not allowed" for them
# with the door off, and so show addresses that are not there: off they are not found, on they name the method.
_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")


def _only(path: str, allowed: str) -> None:
    def other_method() -> Response:
        return Response(status_code=405, headers={"Allow": allowed})

    # The account's addresses keep the site's own check on every writing method, as every write route does.
    checks = KEY_POST if path.startswith("/account/") else [Depends(door_on)]
    router.add_api_route(path, other_method, methods=[method for method in _METHODS if method != allowed],
                         dependencies=checks, include_in_schema=False)


for _path, _allowed in (("/account/key", "POST"), ("/account/key/withdraw", "POST"), ("/account/key/write", "POST"),
                        ("/mcp", "POST"), ("/mcp/post", "POST"), ("/mcp/search", "GET")):
    _only(_path, _allowed)
