"""The door's finds as search results (v0.4): what GET /mcp/search returns, as plain functions.

A phone app may give its language model what its own search setting returns and not what a tool returns
(Hanami, 10 December 2026). So the same finds are also offered in the shape such a setting reads: a short
list of results, each with a title, some content and a link. No Cypher, no HTTP, and no language model.

The order matters. A small language model that was given the issue first searched again and again and wrote
nothing; given each proposed solution first, it wrote its answer after one search
(docs/handoffs/2026-12-10-inspector-and-hanami-check.md). So: the solutions, then the item, then statements.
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
_DIGEST = {"Issue": "issue_digest", "Solution": "solution_digest", "Evidence": "evidence_digest"}
_KIND = {"Issue": "Issue", "Solution": "Solution", "Evidence": "Evidence"}


def _result(title: str, content: str, url: str) -> dict:
    # _one_line marks a cut with one more character, so each limit leaves room for it.
    return {"title": door._one_line(title, TITLE_CHARS - 1), "content": door._one_line(content, CONTENT_CHARS - 1),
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


def _thin(item: dict, key: str) -> bool:
    """An issue with nothing under it yet: no solution, no evidence, and at most one person claiming it."""
    return (not item.get("solutions") and not item.get("evidence")
            and int(_issue(item, key).get("people_claiming") or 0) <= 1)


def _issues(names: list, question: str) -> list[tuple[str, str, dict]]:
    """Up to ISSUES issues for a question, as (key, name, what Ask reads on it), the one to lead with first.
    They are the ones Ask would read (ask.pick_issues). An issue whose name holds more of the question's words
    comes first; between two that hold the same, one with nothing under it yet comes after one in use, so a
    short name posted once ("World government") never hides the issue people use ("Need for world government",
    15 December 2026); then the search's own order."""
    words = search.question_words(question)
    read = []
    for place, key in enumerate(ask.pick_issues(names, [], {}, limit=ISSUES)):
        item = _read("Issue", key)
        if item is None:
            continue
        name = str(_issue(item, key).get("name") or key)
        read.append((-search.words_held(name, words), _thin(item, key), place, key, name, item))
    return [(key, name, item) for _, _, _, key, name, item in sorted(read, key=lambda row: row[:3])]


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
    found = [_solution(solution, posts, site_url, site_name) for solution in item.get("solutions", [])[:SOLUTIONS_FIRST]
             if solution.get("name")]
    if label == "Issue":  # the name as the database writes it, which a key found through a statement is not
        name = str(_issue(item, key).get("name") or name)
    itself = _item(label, name, item, url, site_name)
    found += [itself] if itself else []
    for other_key, other_name, other in others:
        found.append(_item("Issue", other_name, other, door.link(site_url, "Issue", other_key), site_name))
    if found_rows is not None:
        return (found + _statements(found_rows, url, name))[:RESULTS]
    for post in item.get("posts", []):
        # "by" is Ask's own: an anonymous statement is by "Anonymous" there, so no name leaves here either.
        found.append(_result(f"Statement by {post.get('by', 'Anonymous')}, {_day(post.get('date'))}, on {name}",
                             post.get("text", ""), url))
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
