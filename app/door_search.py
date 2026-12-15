"""The door's finds as search results (v0.4): what GET /mcp/search returns, as plain functions.

A phone app may give its language model what its own search setting returns and not what a tool returns
(Hanami, 10 December 2026). So the same finds are also offered in the shape such a setting reads: a short
list of results, each with a title, some content and a link. No Cypher, no HTTP, and no language model.

The order matters. A small language model that was given the issue first searched again and again and wrote
nothing; given each proposed solution first, it wrote its answer after one search
(docs/handoffs/2026-12-10-inspector-and-hanami-check.md). So: the solutions, then the item, then statements.
Since 15 December 2026 an issue leads with a summary the site counts and words itself (_summary), then its
solutions as before (docs/handoffs/2026-12-15-door-better-finds.md has what was and was not tried with a model).
"""
import json
from datetime import date

from app import ask, door, graph, graph_search, search
from app.text import make_key

RESULTS, SOLUTIONS_FIRST = 5, 3
ISSUES = 3  # the issues read for one question, as many as Ask reads for a question asked of the whole database
# How much of an item is read before the results are made. It was the 4,000 characters open_item sends, and an
# issue with a dozen solutions then came with no statement at all, so no solution carried the words that
# proposed it. Each result is still cut to its own limit, so reading more sends no more.
READ_CHARS = 16000
TITLE_CHARS, CONTENT_CHARS, QUESTION_CHARS = 200, 500, 500
# The summary alone may be longer than the other results: its counts and names are the answer, and at 500
# characters the evidence was cut off the sample database's largest issue, whose summary is 885. Long names are
# cut shorter until the whole of it fits (SUMMARY_NAME), so it never ends in the middle of a list. The five
# results together then stay near 3,000 characters, about 750 of a small language model's 4,096 tokens.
SUMMARY_CHARS = 1000
SUMMARY_SOLUTIONS, SUMMARY_ALSO, SUMMARY_EVIDENCE = 3, 3, 3
SUMMARY_NAME = (100, 60, 40)  # the most characters of one name, tried in turn
_DIGEST = {"Issue": "issue_digest", "Solution": "solution_digest", "Evidence": "evidence_digest"}
_KIND = {"Issue": "Issue", "Solution": "Solution", "Evidence": "Evidence"}


def _result(title: str, content: str, url: str, limit: int = CONTENT_CHARS) -> dict:
    # _one_line marks a cut with one more character, so each limit leaves room for it.
    return {"title": door._one_line(title, TITLE_CHARS - 1), "content": door._one_line(content, limit - 1),
            "url": url}


def _day(day: str) -> str:
    try:
        return date.fromisoformat(day).strftime("%-d %B %Y")
    except (TypeError, ValueError):
        return str(day or "")


def _counts(solution: dict) -> str:
    return f"approved by {solution.get('approved_by', 0)}, opposed by {solution.get('opposed_by', 0)}"


def _solution(solution: dict, posts: dict, site_url: str, site_name: str) -> dict:
    """A proposed solution, worded as a direct answer to "what can be done": the wording is the part that
    made a small language model stop searching and write."""
    issues, name = solution.get("issues") or [], solution["name"]
    where = f" for {issues[0]}" if issues else ""
    said = " ".join(posts[pid]["text"] for pid in solution.get("proposed_in", []) if pid in posts)
    counts = _counts(solution)
    content = (f"People using {site_name} proposed this solution: {name}. {counts[0].upper()}{counts[1:]}. "
               f"{said}").strip()
    key = make_key(name)
    return _result(f"Solution proposed in the database{where}: {name}", content,
                   door.link(site_url, "Solution", key) if key else site_url.rstrip("/") + "/")


def _item(label: str, name: str, item: dict, url: str, site_name: str) -> dict | None:
    """The found item itself. A solution found first is already the first result, so it gets none here."""
    if label == "Solution":
        return None
    said = f"{_KIND[label]} in the {site_name} database: {name}."
    for solution in item.get("solutions", [])[:6]:
        if solution.get("name"):
            said += f" Proposed solution: {solution['name']} ({_counts(solution)})."
    if label == "Issue":
        for evidence in item.get("evidence", [])[:6]:
            if evidence.get("name"):
                said += f" Evidence: {evidence['name']}."
    return _result(name, said, url)


def _listed(names: list[str], shown: int, chars: int) -> str:
    """Names apart by semicolons (a name may hold a comma), with how many more there are."""
    said = "; ".join(door._one_line(name, chars) for name in names[:shown])
    return said + (f"; and {len(names) - shown} more" if len(names) > shown else "")


def _summary(key: str, name: str, item: dict, url: str, site_name: str) -> dict:
    said = ""
    for chars in SUMMARY_NAME:
        said = _summed(key, name, item, site_name, chars)
        if len(said) < SUMMARY_CHARS:
            break
    return _result(f"What the {site_name} database says about {name}", said, url, SUMMARY_CHARS)


def _summed(key: str, name: str, item: dict, site_name: str, chars: int) -> str:
    """What the database holds on an issue, counted and put in order here, as finished sentences: how many
    people claim it, its solutions in the site's own order (most approved less opposed first, as its page lists
    them) with their counts, and the evidence given for and against. A small language model restates a sentence
    far better than it counts or ranks (15 December 2026). No language model writes this, and it names no
    person at all, so nobody posting anonymously can be named by it."""
    claiming = int(_issue(item, key).get("people_claiming") or 0)
    said = [f"In the {site_name} database, "
            + ("nobody claims" if claiming == 0 else "1 person claims" if claiming == 1 else f"{claiming} people claim")
            + f" the issue of {name}."]
    solutions = [row for row in item.get("solutions", []) if isinstance(row, dict) and row.get("name")]
    parts = len(_issue(item, key).get("sub_issues") or [])  # their solutions and evidence are counted with it
    if parts:
        said.append(f"The counts that follow take in its {parts} sub-issues." if parts > 1 else
                    "The counts that follow take in its sub-issue.")
    if not solutions:
        said.append("No solution has been proposed for it yet.")
    else:
        top = "; ".join(f"{door._one_line(row['name'], chars)} ({_counts(row)})"
                        for row in solutions[:SUMMARY_SOLUTIONS])
        said.append("1 solution has been proposed: " + top + "." if len(solutions) == 1 else
                    f"{len(solutions)} solutions have been proposed. The ones with the most support: {top}.")
        if len(solutions) > SUMMARY_SOLUTIONS:
            said.append("Also proposed: " + _listed([row["name"] for row in solutions[SUMMARY_SOLUTIONS:]],
                                                    SUMMARY_ALSO, chars) + ".")
    sides: dict[str, list[str]] = {"supports": [], "refutes": []}
    for piece in item.get("evidence", []):
        if not isinstance(piece, dict) or not piece.get("name"):
            continue
        about = [row.get("side") for row in piece.get("about", []) if isinstance(row, dict)]
        for side in sides:
            if side in about:
                sides[side].append(piece["name"])
    if sides["supports"]:
        said.append("Evidence given to support a claim or a solution here: "
                    + _listed(sides["supports"], SUMMARY_EVIDENCE, chars) + ".")
    if sides["refutes"]:
        said.append("Evidence given to refute one: " + _listed(sides["refutes"], SUMMARY_EVIDENCE, chars) + ".")
    if not sides["supports"] and not sides["refutes"]:
        said.append("No evidence has been given yet.")
    return " ".join(said)


def _read(label: str, key: str) -> dict | None:
    """What Ask reads on one issue, solution or piece of evidence, or None when its page is gone."""
    digest = getattr(ask, _DIGEST[label])(key, cap=READ_CHARS)
    if digest is None:
        return None
    try:
        item = json.loads(digest.text)
    except ValueError:
        return None
    return item if isinstance(item, dict) else None


def _issue(item: dict, key: str) -> dict:
    """The issue asked about, among the issues a digest names."""
    return next((issue for issue in item.get("issues", [])
                 if isinstance(issue, dict) and make_key(str(issue.get("name", ""))) == key), {})


def _weight(item: dict, key: str) -> int:
    """How much the database holds on an issue: its solutions, evidence and statements, and the people claiming it."""
    return (len(item.get("solutions") or []) + len(item.get("evidence") or []) + len(item.get("posts") or [])
            + int(_issue(item, key).get("people_claiming") or 0))


def _issues(names: list, question: str) -> list[tuple[str, str, dict]]:
    """Up to ISSUES issues for a question, as (key, name, what Ask reads on it), the one to lead with first.
    They are the ones Ask would read (ask.pick_issues). An issue whose name holds more of the question's words
    comes first; between two that hold the same, the one the database holds more on comes first, so a short
    name posted once ("World government", one statement and one solution) never hides the issue people use
    ("Need for world government"; 15 December 2026, tried in Hanami on 16 December); then the search's own
    order."""
    words = search.question_words(question)
    read = []
    for place, key in enumerate(ask.pick_issues(names, [], {}, limit=ISSUES)):
        item = _read("Issue", key)
        if item is None:
            continue
        name = str(_issue(item, key).get("name") or key)
        read.append((-search.words_held(name, words), -_weight(item, key), place, key, name, item))
    return [(key, name, item) for _, _, _, key, name, item in sorted(read, key=lambda row: row[:3])]


def _statement(post: dict, name: str, url: str) -> dict:
    # "by" is Ask's own: an anonymous statement is by "Anonymous" there, so no name leaves here either.
    return _result(f"Statement by {post.get('by', 'Anonymous')}, {_day(post.get('date'))}, on {name}",
                   post.get("text", ""), url)


def _opened(label: str, key: str, name: str, item: dict | None, site_url: str, site_name: str,
            found_rows: list | None = None, others: tuple = ()) -> list[dict]:
    """The results for one issue, solution or piece of evidence, from what Ask reads on it. `found_rows` are
    the statements a search found when no name matched: they then stand in for the item's own newest ones,
    so the statement that matched the question is among the five. `others` are the other issues the question
    found, each given one result after the first issue's own."""
    if item is None:
        return []
    url = door.link(site_url, label, key)
    posts = {post["id"]: post for post in item.get("posts", []) if isinstance(post, dict) and "id" in post}
    found = []
    if label == "Issue":
        # The name as the database writes it, which a key found through a statement is not. The summary leads
        # and stands for the issue's own line; with other issues to show, one solution fewer follows it.
        name = str(_issue(item, key).get("name") or name)
        found.append(_summary(key, name, item, url, site_name))
    room = min(SOLUTIONS_FIRST, RESULTS - len(found) - len(others))
    found += [_solution(solution, posts, site_url, site_name) for solution in item.get("solutions", [])[:room]
              if solution.get("name")]
    itself = _item(label, name, item, url, site_name) if label != "Issue" else None
    found += [itself] if itself else []
    for other_key, other_name, other in others:
        other_url = door.link(site_url, "Issue", other_key)
        newest = next((post for post in other.get("posts", []) if isinstance(post, dict)), None)
        if newest and not other.get("solutions") and not other.get("evidence"):
            # An issue with nothing under it says nothing as a line of its own; its newest statement does.
            found.append(_statement(newest, other_name, other_url))
        else:
            found.append(_item("Issue", other_name, other, other_url, site_name))
    if found_rows is not None:
        return (found + _statements(found_rows, url, name))[:RESULTS]
    found += [_statement(post, name, url) for post in item.get("posts", [])]
    return found[:RESULTS]


def _statements(rows: list, url: str, about: str = "") -> list[dict]:
    on = f", on {about}" if about else ""
    return [_result("Statement by "
                    + ("Anonymous" if row.get("anonymous") or not row.get("display_name") else row["display_name"])
                    + f", {row['created_at'].strftime('%-d %B %Y')}{on}", row["text"], url)
            for row in rows[:RESULTS]]


def results(member: door.DoorMember, question, *, site_url: str, site_name: str) -> list[dict]:
    """Up to five results for a question. Counts as one read for the key; raises door.Refused over the limit.
    A question that finds an issue's name reads up to three issues (_issues); the first leads, and each other
    gets one result."""
    if not isinstance(question, str) or not question.strip():
        return []
    query = search.question_query(question)
    if query is None:
        return []
    door.take_read(member.key)
    names = graph_search.search_names(query)
    if names and names[0]["label"] == "Issue":
        issues = _issues(names, question)
        if not issues:
            return []
        (key, name, item), others = issues[0], issues[1:]
        return _opened("Issue", key, name, item, site_url, site_name, others=tuple(others))
    if names:
        first = names[0]
        return _opened(first["label"], first["key"], first["name"], _read(first["label"], first["key"]),
                       site_url, site_name)
    rows = sorted(graph_search.search_posts(query),
                  key=lambda row: -search.words_held(row["text"], search.question_words(question)))[:RESULTS]
    if not rows:
        # Nothing found stays an empty list. A result that said so, in two wordings, made a small language
        # model search on until its app cut it off and showed nothing at all (10 December 2026).
        return []
    home = site_url.rstrip("/") + "/"
    structure = graph.post_structure([row["id"] for row in rows])
    for row in rows:
        claimed = next((edge["to_key"] for edge in structure.get(row["id"], [])
                        if edge.get("rel") == "CLAIM" and edge.get("to_label") == "Issue"), None)
        if claimed:
            return (_opened("Issue", claimed, claimed, _read("Issue", claimed), site_url, site_name, rows)
                    or _statements(rows, home))
    return _statements(rows, home)
