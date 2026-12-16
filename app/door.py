"""The door's tools (v0.4): what a phone app's small language model can do here, as plain functions.

No Cypher and no HTTP: routes_door.py speaks the protocol and hands each tool call to call(). Nothing here
calls a language model, so nothing a member asks through the door is sent to one.
"""
import json
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable
from urllib.parse import quote, unquote, urlsplit

from app import ask, auth, graph, graph_search, search
from app.auth import DailyLimit, KeyedLimit
from app.extract import CardPayload, ResolvedPayload, resolve_payload
from app.members import posting_identity
from app.pages import TOO_LONG, WAIT_BEFORE_POSTING
from app.text import TEXT_MAX, make_key

SERVER_INSTRUCTIONS = ("Open Collective Intelligence is a shared database of issues, solutions and evidence that "
                       "people have written. Use search_records before answering a question about it, and give "
                       "the links it returns.")
# Sent as a tool's answer when something broke on our side; the detail goes to the log, never to the app.
WENT_WRONG = "Something went wrong. Please try again in a minute."


@dataclass(frozen=True)
class DoorMember:
    """The member a key belongs to. It has no `admin`: nothing done through the door uses those rights."""
    key: str
    name: str
    write: bool


class UnknownTool(Exception):
    """The app asked for a tool the door does not have."""


class Refused(Exception):
    """A tool call the door will not carry out; its message is one plain sentence for the app's model."""


# One definition per tool, as tools/list sends them, and the function each name runs.
TOOLS: list[dict[str, Any]] = []
_RUN: dict[str, Callable[..., str]] = {}


# Limits of the door's own, held in this process. Finding and opening share one count for each key, so a lost
# key cannot be used to copy the database out, and all keys together share the site's.
LIMIT_REACHED = "This key has reached today's limit. Please try again tomorrow."
reads_per_key = KeyedLimit(200, 86400)
site_daily = DailyLimit(capacity=2000)


class _EveryMinute:
    """DailyLimit also asks a per minute bucket; the door has none."""

    @staticmethod
    def take() -> bool:
        return True


def take_read(member_key: str) -> None:
    """Count one find or open against the key and the site, or raise Refused. A read the site's limit refuses
    is given back to the key."""
    if not reads_per_key.take(member_key):
        raise Refused(LIMIT_REACHED)
    if not site_daily.take(_EveryMinute):
        reads_per_key.give_back(member_key)
        raise Refused(LIMIT_REACHED)


class WrongKeys:
    """Tries with a key that opens nothing, all callers together. Every try with a key reads the database
    before anything else, so past `count` wrong ones in `period` seconds only a key that has worked since this
    process started is still looked up, and any other is refused unread. A flood of wrong keys then costs the
    database nothing, and an app already in use keeps working through it."""

    def __init__(self, count: int = 30, period: float = 60.0, remembered: int = 5000) -> None:
        self.count, self.period, self.remembered = count, period, remembered
        self.times: list[float] = []
        self.worked: set[str] = set()
        self._lock = threading.Lock()

    def closed_to(self, key_hash: str, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        with self._lock:
            self.times = [then for then in self.times if now - then < self.period]
            return len(self.times) >= self.count and key_hash not in self.worked

    def note(self, key_hash: str, worked: bool, now: float | None = None) -> None:
        with self._lock:
            if not worked:
                self.worked.discard(key_hash)  # a key withdrawn since
                self.times.append(time.monotonic() if now is None else now)
            elif key_hash not in self.worked:
                if len(self.worked) >= self.remembered:
                    self.worked.clear()
                self.worked.add(key_hash)


wrong_keys = WrongKeys()

_PAGES = {"Issue": "issues", "Solution": "solutions", "Evidence": "evidence"}


def link(site_url: str, label: str, key: str) -> str:
    """The address of an issue's, a solution's or a piece of evidence's own page."""
    return f"{site_url.rstrip('/')}/{_PAGES[label]}/{quote(key, safe='')}"


def _one_line(text: str, limit: int) -> str:
    text = " ".join(str(text).split())
    return text if len(text) <= limit else text[:limit].rstrip() + "…"


# search_records: what Ask's search finds, as names with links. No answer is written here: the app's own
# language model writes it from these lines.
NO_QUESTION = "Please give a question in words."
NOTHING_FOUND = "Nothing in the database matches that question."
FOUND_NAMES, FOUND_STATEMENTS, STATEMENT_CHARS, FOUND_CHARS = 8, 5, 200, 3000
_HEADINGS = (("Issue", "Issues:"), ("Solution", "Solutions:"), ("Evidence", "Evidence:"))


def _statement_lines(query: str, words: list, site_url: str) -> list[str]:
    rows = sorted(graph_search.search_posts(query), key=lambda row: -search.words_held(row["text"], words))
    rows = rows[:FOUND_STATEMENTS]
    structure = graph.post_structure([row["id"] for row in rows]) if rows else {}
    lines = []
    for row in rows:
        # An anonymous statement stays anonymous: its writer's name never leaves through the door.
        who = "Anonymous" if row.get("anonymous") or not row.get("display_name") else row["display_name"]
        claimed = next((edge["to_key"] for edge in structure.get(row["id"], [])
                        if edge.get("rel") == "CLAIM" and edge.get("to_label") == "Issue"), None)
        where = " " + link(site_url, "Issue", claimed) if claimed else ""
        lines.append(f"- {_one_line(who, 120)}, {row['created_at'].strftime('%-d %B %Y')}: "
                     f"{_one_line(row['text'], STATEMENT_CHARS)}{where}")
    return lines


def _capped(lines: list[str], limit: int) -> str:
    """The lines that fit in `limit` characters, cut at a line's end."""
    kept, size = [], 0
    for line in lines:
        if size + len(line) + (1 if kept else 0) > limit:
            break
        size += len(line) + (1 if kept else 0)
        kept.append(line)
    while kept and not kept[-1].startswith("- "):  # a heading left with nothing under it
        kept.pop()
    return "\n".join(kept)


def search_records(member: DoorMember, arguments: dict, *, site_url: str, request_id: str | None) -> str:
    question = arguments.get("question")
    if not isinstance(question, str) or not question.strip():
        raise Refused(NO_QUESTION)
    take_read(member.key)
    query = search.question_query(question)
    if query is None:
        return NOTHING_FOUND
    names = graph_search.search_names(query)[:FOUND_NAMES]
    lines: list[str] = []
    for label, heading in _HEADINGS:
        found = [f"- {_one_line(row['name'], 300)} {link(site_url, label, row['key'])}"
                 for row in names if row["label"] == label]
        lines += [heading, *found] if found else []
    statements = _statement_lines(query, search.question_words(question), site_url)
    lines += ["Statements:", *statements] if statements else []
    return _capped(lines, FOUND_CHARS) or NOTHING_FOUND


TOOLS.append({
    "name": "search_records",
    "description": "Find issues, solutions, evidence and statements in the database that match a question. "
                   "Returns names with links.",
    "inputSchema": {"type": "object",
                    "properties": {"question": {"type": "string", "description": "The question, in plain words."}},
                    "required": ["question"]}})
_RUN["search_records"] = search_records


# open_item: one issue, solution or piece of evidence, as Ask reads it. A small language model copies a link
# more reliably than a kind and a key, so the tool takes the link search_records gave.
NOT_A_LINK = "Please give a link that search_records returned."
NOTHING_THERE = "Nothing in the database is at that link."
ITEM_CHARS, LINK_CHARS = 4000, 2000


def _item(link_text, site_url: str) -> tuple[str, str] | None:
    """(kind, key) for a link to this site's own page of an issue, a solution or a piece of evidence."""
    if not isinstance(link_text, str) or not 0 < len(link_text.strip()) <= LINK_CHARS:
        return None
    try:
        parts = urlsplit(link_text.strip())
    except ValueError:
        return None
    if parts.scheme or parts.netloc:  # a whole address must be this site's own
        if parts.scheme not in ("http", "https") or parts.netloc != urlsplit(site_url).netloc:
            return None
    elif not parts.path.startswith("/"):
        return None
    pieces = parts.path.strip("/").split("/")
    if len(pieces) != 2 or pieces[0] not in _PAGES.values() or not pieces[1]:
        return None
    return pieces[0], unquote(pieces[1])


def open_item(member: DoorMember, arguments: dict, *, site_url: str, request_id: str | None) -> str:
    item = _item(arguments.get("link"), site_url)
    if item is None:
        raise Refused(NOT_A_LINK)
    take_read(member.key)
    read = {"issues": ask.issue_digest, "solutions": ask.solution_digest, "evidence": ask.evidence_digest}[item[0]]
    digest = read(item[1], cap=ITEM_CHARS)
    if digest is None:
        raise Refused(NOTHING_THERE)
    return _fitted(digest.text, ITEM_CHARS)


def _fitted(text: str, limit: int) -> str:
    """Ask's digest fits its statements under a size but never cuts its evidence or solutions, so an item with
    many of them can be longer than the door sends. Entries are then left out from the end of the longest list
    until it fits, and the answer says how many, so what the app gets is always whole JSON. An issue's list of
    sub-issues is one of those lists. Should nothing be left to leave out, the answer is the counts alone."""
    if len(text) <= limit:
        return text
    try:
        value = json.loads(text)
    except ValueError:
        value = None
    if not isinstance(value, dict):
        return json.dumps({"left_out_to_fit": "all of it"})
    left: dict[str, int] = {}
    value["left_out_to_fit"] = left

    def dumped(what=value) -> str:
        return json.dumps(what, ensure_ascii=False, separators=(",", ":"))

    lists = [(name, value[name]) for name in ("posts", "evidence", "solutions") if isinstance(value.get(name), list)]
    issues = value.get("issues") if isinstance(value.get("issues"), list) else []
    lists += [("sub_issues", issue["sub_issues"]) for issue in issues
              if isinstance(issue, dict) and isinstance(issue.get("sub_issues"), list)]
    while len(dumped()) > limit:
        name, longest = max(lists, key=lambda pair: len(dumped(pair[1])), default=("", []))
        if not longest:
            return dumped({"left_out_to_fit": left})
        longest.pop()
        left[name] = left.get(name, 0) + 1
    return dumped()


TOOLS.append({
    "name": "open_item",
    "description": "Open one issue, solution or piece of evidence by a link that search_records returned.",
    "inputSchema": {"type": "object",
                    "properties": {"link": {"type": "string", "description": "A link search_records returned."}},
                    "required": ["link"]}})
_RUN["open_item"] = open_item


# post_statement: a statement in the member's name, through the same write the website's form uses, marked
# source "door". It can be edited and deleted on the website like any other, and the answer gives the address
# of its Edit page. No evidence check, no place and no follow-up questions: those belong to the website's form.
READ_ONLY = "This key can only read. Let it post from My account on the website."
NO_TEXT = "Please give the statement as text."
BAD_FORM = "Please give the issue as text, and the solutions and the evidence as lists of text."
BAD_LINK = ("Please give each link in the evidence as a whole address, like https://example.org/page. This one "
            "could not be read: ")
BAD_ANONYMOUS = "Please give anonymous as true or false."
CHECK_FORM = "Please check the form: "
ADDED = "Added to the database. "
# The form on a phone can only be approved or rejected (Hanami), so the answer also gives the address of the
# statement's own Edit page, where its writer changes it in the website's form (15 December 2026).
CHANGE_IT = " To check or change it on the website, open "
# Said in place of ADDED when the issue given was not in the database and one issue there holds all its words.
ADDED_UNDER = 'Added to the database under the issue already there, "{name}". '
FORM_ROWS, FORM_ROW_CHARS = 10, 300
posts_per_key = KeyedLimit(20, 86400)


def _is_link(item: str) -> bool:
    return item.strip().lower().startswith(("http://", "https://"))


# What a small language model writes in a field it has nothing for. Taken as nothing, never as a name.
_NOTHING = frozenset({"none", "n/a", "na", "null", "nil", "nothing", "-", "[]", "no evidence", "no solutions",
                      "no solution", "none given", "none provided", "not given", "not provided",
                      "not applicable", "unknown"})


def _nothing(text: str) -> bool:
    return text.strip().strip(".").lower() in _NOTHING


def _names(value) -> list[str] | None:
    """A list of short texts from a tool argument, blanks dropped; None when it is anything else. A link may
    be as long as a link is. One text where a list was asked for is a list of one, and a word that only says
    there is nothing ("none") is nothing: a small language model sends both (Hanami, 12 December 2026), and
    a post the person has already approved must not be refused for it."""
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list) or len(value) > FORM_ROWS:
        return None
    if any(not isinstance(item, str) or len(item) > (LINK_CHARS if _is_link(item) else FORM_ROW_CHARS)
           for item in value):
        return None
    return [item.strip() for item in value if item.strip() and not _nothing(item)]


def _form(arguments: dict) -> CardPayload:
    """The form a tool call's issue, solutions and evidence make; raises Refused for the wrong shapes."""
    issue = arguments.get("issue")
    solutions, evidence = _names(arguments.get("solutions")), _names(arguments.get("evidence"))
    if (issue is not None and not isinstance(issue, str)) or solutions is None or evidence is None:
        raise Refused(BAD_FORM)
    issue = (issue or "").strip()[:FORM_ROW_CHARS]
    issue = "" if _nothing(issue) else issue
    form = CardPayload.model_validate({
        "issues": [{"name": issue}] if issue else [],
        "solutions": [{"name": name, "for_issue": issue or None, "stance": "none"} for name in solutions],
        # An item that is a link is kept as the link; the form names it from its address.
        "evidence": [{"url": item, "about": issue or None, "stance": "supports"} if _is_link(item)
                     else {"name": item, "about": issue or None, "stance": "supports"} for item in evidence]})
    # The form keeps only a link it can read. One it cannot is named here, not left as a row with no name.
    unread = [item for item, row in zip(evidence, form.evidence) if _is_link(item) and not row.url]
    if unread:
        raise Refused(BAD_LINK + _one_line(unread[0], 200))
    return form


def edit_link(site_url: str, post_id: str) -> str:
    """The address of a statement's Edit page, which only its writer can open."""
    return f"{site_url.rstrip('/')}/posts/{quote(str(post_id), safe='')}/edit"


def existing_issue(given: str, issues: dict) -> str | None:
    """The name of the one issue in the database that holds every word of the issue given, when the name given
    is not there itself. A phone app's small language model names the issue without seeing the names the
    database has, so "World government" made a second issue beside "Need for world government" (John,
    15 December 2026). None when the name given is in the database, when no issue holds all its words, and
    when more than one does: which one was meant is then the writer's to say, so nothing is guessed."""
    words = search.name_words(given)
    if not words or make_key(given) in issues:
        return None
    holding = [row["name"] for row in issues.values() if words <= search.name_words(str(row.get("name", "")))]
    return holding[0] if len(holding) == 1 else None


def _added_link(resolved: ResolvedPayload, site_url: str) -> str:
    if resolved.issues:
        return link(site_url, "Issue", resolved.issues[0]["key"])
    if resolved.solutions:
        return link(site_url, "Issue", resolved.solutions[0]["for_issue_key"])
    return site_url.rstrip("/") + "/"


def post_statement(member: DoorMember, arguments: dict, *, site_url: str, request_id: str | None) -> str:
    if not member.write:
        raise Refused(READ_ONLY)
    text = arguments.get("text")
    if not isinstance(text, str) or not text.strip():
        raise Refused(NO_TEXT)
    if len(text) > TEXT_MAX:
        raise Refused(TOO_LONG)
    anonymous = arguments.get("anonymous", False)
    if anonymous is None:
        anonymous = False
    if not isinstance(anonymous, bool):  # never guessed: a wrong guess would put a name on a statement
        raise Refused(BAD_ANONYMOUS)
    form = _form(arguments)
    resolved, under = ResolvedPayload(), None
    if form.issues or form.solutions or form.evidence:
        candidates = graph.candidates()
        under = existing_issue(form.issues[0].name, candidates.issues) if form.issues else None
        if under:  # the whole form again under that issue, so its solutions and evidence go there too
            form = _form({**arguments, "issue": under})
        resolved = resolve_payload(form, candidates)
        if resolved.dropped:
            raise Refused(CHECK_FORM + "; ".join(resolved.dropped) + ".")
    person_key, name, anonymous, shown = posting_identity(member, anonymous)
    # The member's own limits come first, so a key that hammers the door is refused by them and takes nothing
    # from the day every member shares (branch review, 10 December 2026).
    if not posts_per_key.take(member.key):
        raise Refused(LIMIT_REACHED)
    if not auth.post_spacing.take(person_key):  # the same twenty seconds the website keeps between posts
        posts_per_key.give_back(member.key)
        raise Refused(WAIT_BEFORE_POSTING)
    if not site_daily.take(_EveryMinute):
        auth.post_spacing.give_back(person_key)
        posts_per_key.give_back(member.key)
        raise Refused(LIMIT_REACHED)
    try:
        # A door post is always an account's (D7), so it takes one stance.
        post_id = graph.merge_post(person_key, name, anonymous, shown, text.strip(), resolved, source="door",
                                   request_id=request_id, one_stance=True, checks=None, place=None)
    except Exception:
        # Nothing was saved, so no turn is taken.
        site_daily.give_back()
        auth.post_spacing.give_back(person_key)
        posts_per_key.give_back(member.key)
        raise
    added = ADDED_UNDER.format(name=under) if under else ADDED
    return added + _added_link(resolved, site_url) + CHANGE_IT + edit_link(site_url, post_id)


TOOLS.append({
    "name": "post_statement",
    "description": "Post a statement to the database, with the issue, solutions and evidence it names. "
                   "Only the text is required.",
    "inputSchema": {"type": "object", "properties": {
        "text": {"type": "string", "description": "The statement, as the person wrote it."},
        "issue": {"type": "string", "description": "The issue it is about, as a short name."},
        "solutions": {"type": "array", "items": {"type": "string"}, "description": "Solutions it proposes."},
        "evidence": {"type": "array", "items": {"type": "string"},
                     "description": "Evidence it gives: a link, or a short description."},
        "anonymous": {"type": "boolean", "description": "True to post without the person's name."}},
        "required": ["text"]}})
_RUN["post_statement"] = post_statement
# What POST /mcp/post says of the tool, where it is the only one and the app asks its questions elsewhere.
POST_ONLY_DESCRIPTION = ("Post the person's own statement to the Open Collective Intelligence database. Use this when "
                         "the person states an opinion, a claim or a proposal of their own, or asks to post. Never "
                         "use it for a question. Fill in the issue and the solutions the statement names, in a "
                         "few words. For evidence, copy what the statement itself cites, such as a study, a "
                         "report or a link. When it cites nothing, send an empty list: never add a source, a "
                         "report or a reason of your own. Only the text is required.")


def call(member: DoorMember, name: str, arguments: dict, *, site_url: str, request_id: str | None) -> str:
    """Run one tool for `member` and return its text. Raises UnknownTool, or Refused with a sentence."""
    run = _RUN.get(name)
    if run is None:
        raise UnknownTool(name)
    return run(member, arguments, site_url=site_url, request_id=request_id)
