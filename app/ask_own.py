"""Ask, questions about the person asking and about the database's own counts (John, 14 December 2026: "Who am
I?" got "The database does not say anything about this yet."; 05_extraction.md, "Ask about me"). No Cypher, and
no call to the language model: the site knows who is signed in and can count, so these answers are built here,
word for word from what the database holds, with the same numbered sources as any other answer.

Two kinds of question are recognised, by fixed rules (`read`); every other question goes on to ask.py as before:
* about the asker ("Who am I?", "What have I posted?", "What is the status of solutions that I have approved?"):
  answered from their own account, for them alone, and never kept or listed;
* a tally ("Which proposed solution has the most approval?", "Which issue is most discussed?"): answered from
  the counts, for the whole database, for the issue whose page it was asked on, or for the issue it names.
The database keeps no decisions, so the "status" of a solution is where support stands, and the answer says so.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field, replace
from datetime import datetime
from typing import Any

from app import ask, graph, graph_ask, graph_ask_own, graph_own_posts, graph_questions, graph_search, search
from app.ask import Source

# Client facing copy (04_interface.md, "Ask about me").
NOT_SIGNED_IN = ("The site cannot tell who you are, because you are not signed in. Sign in with your own account "
                 "to ask about yourself and your own posts.")
NO_DECISIONS = "The database keeps no decisions, so their status is where support stands today."
SHORT, LONG = 5, 15  # things listed in one part of an answer; LONG after "Tell me more"
QUESTIONS_READ = 200  # the asker's own questions read for the articles and principles they cite

# Words that tie a question to the asker's own account. A statement such as "I support a carbon tax." is not one:
# "I" must follow what is asked for ("the solutions I approved") or the asking verb ("What have I posted?").
_DID = r"(?:post(?:ed)?|written|wrote|write|said|say|claim(?:ed)?|rais(?:ed?)|propos(?:ed?)|approv(?:ed?)|" \
       r"oppos(?:ed?)|support(?:ed)?|cited?)"
_HAVE = r"(?:(?:have|had|did|do|also|still|already|ever|currently)\s+){0,2}"
_THINGS = r"(?:posts?|statements?|solutions?|issues?|approvals?|oppositions?|stances?|positions?|proposals?|" \
          r"principles?|articles?)"
_ABOUT_ME = re.compile(
    r"\bwho\s+am\s+i\b|\bwho\s+i\s+am\b|\bmy\s+(?:own\s+)?name\b|\bwhat\s+am\s+i\s+called\b"
    r"|\b(?:know|tell|say|says|hold|holds|have|has)\b[^.?!]*\babout\s+(?:me|myself)\b"
    rf"|\b(?:have|did|do)\s+i\s+(?:\w+\s+)?{_DID}\b"
    rf"|\b(?:what|which|whatever|everything|anything|all|that|those|ones|things?|{_THINGS})\s+(?:that\s+|which\s+)?"
    rf"i(?:\s+|['’]ve\s+){_HAVE}{_DID}\b"
    rf"|\bmy\s+(?:own\s+)?(?:\w+\s+)?{_THINGS}\b", re.IGNORECASE)
_WHO = re.compile(r"\bwho\s+am\s+i\b|\bwho\s+i\s+am\b|\bmy\s+(?:own\s+)?name\b|\bcalled\b|\babout\s+(?:me|myself)\b",
                  re.IGNORECASE)
_FACETS = (("principles", re.compile(r"\b(?:principles?|articles?|guiding|cited?|udhr|declaration|charter)\b", re.I)),
           ("posted", re.compile(r"\b(?:posts?|posted|statements?|written|wrote|write|said|say|claim\w*|rais\w*|"
                                 r"issues?)\b", re.I)),
           ("proposed", re.compile(r"\bpropos\w*", re.I)),
           ("approved", re.compile(r"\b(?:approv\w*|support\w*)", re.I)),
           ("opposed", re.compile(r"\boppos\w*", re.I)))
_STANCES = re.compile(r"\b(?:stances?|positions?)\b", re.IGNORECASE)
_SOLUTIONS = re.compile(r"\bsolutions?\b", re.IGNORECASE)
_STATUS = re.compile(r"\b(?:status|standing|stands?|doing|faring|progress|happened|happening)\b", re.IGNORECASE)
_MORE = re.compile(r"\b(?:more|all|everything|rest)\b", re.IGNORECASE)

# A tally: "most" beside what is counted, in a question about solutions or issues that does not ask why.
_COUNTED = r"(?:approv\w*|support\w*|oppos\w*|discuss\w*|talked|active|posts?|popular)"
_MOST = re.compile(rf"\b(?:most|highest|greatest|top)\s+(?:\w+\s+){{0,2}}?{_COUNTED}"
                   rf"|\b{_COUNTED}\s+(?:by\s+|about\s+)?(?:the\s+)?most\b", re.IGNORECASE)
# "Who has approved the most solutions?" counts people, not solutions: left to the language model.
_NOT_A_TALLY = re.compile(r"\b(?:why|how\s+come|reasons?|because|should|would|could|who|whom|whose|"
                          r"(?:which|what)\s+(?:person|people|persons|member|members|writer|writers|one\s+of\s+us))\b",
                          re.IGNORECASE)
_TALLIES = (("opposed", re.compile(r"\boppos\w*", re.I), _SOLUTIONS),
            ("discussed", re.compile(r"\b(?:discuss\w*|talked|active|posts?)\b", re.I),
             re.compile(r"\bissues?\b", re.I)),
            ("approved", re.compile(r"\b(?:approv\w*|support\w*|popular)\b", re.I), _SOLUTIONS))
# What a tally question says besides the issue it may name.
_TALLY_WORDS = re.compile(rf"\b(?:most|highest|greatest|top|{_COUNTED}|propos\w*|has|have|had|got|gets?|currently|"
                          r"receiv\w*|gotten|getting|earn\w*|gain\w*|garner\w*|attract\w*|drawn|drew|won|wins?|"
                          r"been|amount|number|count|now|far|overall|database|whole|entire|all|one|ones|any|there|here)\b", re.IGNORECASE)

# The guiding documents a post may cite, by Ask's ids (D2 the Declaration, D3 the Charter, D1 the purpose).
_NAMED = (("D2", re.compile(r"\b(?:udhr|universal\s+declaration)\b", re.I), "the Universal Declaration of Human Rights"),
          ("D3", re.compile(r"\bearth\s+charter\b", re.I), "the Earth Charter"),
          ("D1", re.compile(r"\bstatement\s+of\s+purpose\b", re.I), "the Statement of purpose"))
_TITLES = {did: title for did, _, title in _NAMED}
_NUMBERED = re.compile(r"\b(article|principle)\s+(\d{1,2}[a-f]?)\b", re.IGNORECASE)


@dataclass
class Intent:
    me: bool
    facets: tuple[str, ...] = ()  # about the asker: who, posted, proposed, approved, opposed, principles
    status: bool = False
    which: str | None = None  # a tally: approved, opposed or discussed


@dataclass
class Reply:
    """What the page shows, as ask.Answer; `personal` answers are the asker's alone and never kept."""
    status: str  # answered or empty
    message: str | None = None
    paragraphs: list[dict[str, Any]] = field(default_factory=list)
    sources: list[Source] = field(default_factory=list)
    personal: bool = False
    log: dict[str, Any] = field(default_factory=dict)


def read(question: str) -> Intent | None:
    """What a question asks of the asker's own account or of the counts; None for every other question."""
    if _ABOUT_ME.search(question):
        facets = [name for name, pattern in _FACETS if pattern.search(question)]
        if _STANCES.search(question):
            facets += [tie for tie in ("approved", "opposed") if tie not in facets]
        if "principles" in facets:
            facets = ["principles"]  # "Which principles do I cite in my statements?" asks for those alone
        elif _SOLUTIONS.search(question) and not {"proposed", "approved", "opposed"} & set(facets):
            facets.append("proposed")  # "How are my solutions doing?"
        if _WHO.search(question) or not facets:
            facets = ["who"]
        return Intent(True, tuple(facets), status=bool(_STATUS.search(question)))
    if _MOST.search(question) and not _NOT_A_TALLY.search(question):
        for which, counted, about in _TALLIES:
            if counted.search(question) and about.search(question):
                return Intent(False, which=which)
    return None


class _Building:
    """An answer being put together: paragraphs with numbered sources, in the order first cited."""

    def __init__(self) -> None:
        self.paragraphs: list[dict[str, Any]] = []
        self.sources: dict[str, Source] = {}

    def say(self, text: str, sources: list[Source] = ()) -> None:
        refs = []
        for source in sources:
            self.sources.setdefault(source.id, source)
            refs.append(list(self.sources).index(source.id) + 1)
        self.paragraphs.append({"text": text, "refs": list(dict.fromkeys(refs))})

    def reply(self, **log: Any) -> Reply:
        # A post's id stays on the server: the page gets the sources by their numbers.
        sources = [replace(source, id=str(n)) for n, source in enumerate(self.sources.values(), 1)]
        return Reply("answered", None, self.paragraphs, sources, log=log)


def _count(n: int, one: str, many: str | None = None) -> str:
    return f"{n} {one if n == 1 else many or one + 's'}"


def _names(names: list[str], left: int = 0) -> str:
    """"A", "A and B", "A, B and C"; with `left` more than were named, "A, B and 3 more"."""
    names = names + ([f"{left} more"] if left else [])
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _day(at: Any) -> str:
    return ask.day_words(at.date()) if isinstance(at, datetime) else ""


def _issue_source(issue: dict[str, Any]) -> Source:
    return Source(f"I:{issue['key']}", "issue", issue["name"], href=search.issue_href(issue["key"]))


def _solution_source(row: dict[str, Any], asked: str | None = None) -> Source:
    """A solution, shown on the issue asked about when it is under it, else on the first that took it up."""
    home = next((item for item in row["issues"] if item["key"] == asked), row["issues"][0] if row["issues"] else None)
    return Source(f"S:{row['key']}", "solution", row["name"], href=search.issue_href(home["key"]) if home else None,
                  issue=home["name"] if home else None, page=ask.item_page("solution", row["key"]))


def _post_sources(posts: list[dict[str, Any]]) -> list[Source]:
    """Posts as sources, each on the issue it claims, else on the issue of a solution it speaks to."""
    structure = graph.post_structure([post["id"] for post in posts])
    out = []
    for post in posts:
        edges = structure.get(post["id"], [])
        home = next(({"key": edge["to_key"], "name": edge["to_name"]} for edge in edges if edge["rel"] == "CLAIM"),
                    next((edge["homes"][0] for edge in edges if edge.get("homes")), None))
        out.append(Source(f"P:{post['id']}", "post", ask._who(post), ask._day(post.get("created_at")),
                          ask._snippet(post.get("text") or ""), search.issue_href(home["key"]) if home else None,
                          home["name"] if home else None, post["id"]))
    return out


def cited(texts: list[str]) -> dict[str, list[str]]:
    """The guiding documents the texts cite, by Ask's id, each with the articles or principles named ("Article
    25"), in the order first met. A numbered article is the Declaration's and a numbered principle the Charter's,
    unless its text names only the other document ("Earth Charter, Article 7d")."""
    found: dict[str, list[str]] = {}
    for text in texts:
        named = [did for did, pattern, _ in _NAMED if pattern.search(text)]
        for did in named:
            found.setdefault(did, [])
        for kind, number in _NUMBERED.findall(text):
            did = "D2" if kind.lower() == "article" else "D3"
            if len(named) == 1 and named[0] in ("D2", "D3"):
                did = named[0]
            label = f"{kind.capitalize()} {number.lower()}"
            if label not in found.setdefault(did, []):
                found[did].append(label)
    return found


def _principles(say: _Building, posts: list[dict[str, Any]], me: str, limit: int) -> None:
    questions = [row["text"] for row in graph_questions.mine(me, QUESTIONS_READ)]
    found = cited([post.get("text") or "" for post in posts] + questions)
    if not found:
        say.say("Your statements and questions cite no article or principle of the guiding documents yet.")
        return
    phrases = [f"{label} of {_TITLES[did]}" for did, labels in found.items() for label in labels[:limit]]
    phrases += [_TITLES[did] for did, labels in found.items() if not labels]
    citing = [post for post in posts if cited([post.get("text") or ""])][:3]
    say.say(f"Your statements and questions cite {_names(phrases)}.",
            [ask.DOCUMENTS[did] for did in found] + _post_sources(citing))


def _posted(say: _Building, posts: list[dict[str, Any]], issues: list[dict[str, Any]], limit: int,
            lead: str = "You have posted") -> None:
    if not posts:
        say.say("You have not posted a statement yet.")
        return
    text = f"{lead} {_count(len(posts), 'statement')}, the newest on {_day(posts[0].get('created_at'))}."
    if issues:
        text += (f" You raised {_count(len(issues), 'issue')}: "
                 f"{_names([issue['name'] for issue in issues[:limit]], max(len(issues) - limit, 0))}.")
    if len(posts) > limit:
        text += f" The sources show the newest {limit}."
    say.say(text, _post_sources(posts[:limit]) + [_issue_source(issue) for issue in issues[:limit]])


_TIES = {"proposed": ("propose", "You have proposed {n}.", "You have not proposed a solution yet."),
         "approved": ("approve", "You approve {n}.", "You do not approve any solution yet."),
         "opposed": ("oppose", "You oppose {n}.", "You do not oppose any solution yet.")}
_TIE_WORDS = {"propose": "proposed", "approve": "approve", "oppose": "oppose"}


def _evidence(supports: int, refutes: int) -> str:
    """"2 pieces of evidence support it and 1 refutes it.", from the counts."""
    if not supports and not refutes:
        return "No evidence speaks to it yet."
    first, verb, other, second = (supports, "support", "refute", refutes) if supports else \
        (refutes, "refute", "support", supports)
    return (f"{_count(first, 'piece')} of evidence {verb}{'s' if first == 1 else ''} it and "
            f"{second or 'none'} {other}{'s' if second <= 1 else ''} it.")


def _standing(say: _Building, rows: list[dict[str, Any]], status: bool, limit: int, ties: bool = False) -> None:
    """One paragraph a solution: its counts and, with `status`, the evidence that speaks to it and what others
    have posted about it since; with `ties`, how the asker is tied to it."""
    newest = {post["id"]: post for post in graph_ask.posts_by_ids(
        [row["newest_post_id"] for row in rows[:limit] if row["newest_post_id"]])} if status else {}
    for row in rows[:limit]:
        mine = [_TIE_WORDS[tie] for tie in _TIE_WORDS if tie in row["ties"]]
        text = row["name"] + (f", which you {_names(mine)}" if ties else "")
        text += f": approved by {row['approves']}, opposed by {row['opposes']}."
        sources = [_solution_source(row)]
        if status:
            text += " " + _evidence(row["supports"], row["refutes"])
            post = newest.get(row["newest_post_id"])
            if row["newer"] and post:
                text += (f" Others have posted about it {_count(row['newer'], 'time')} since your own last post or "
                         f"position on it, the newest on {_day(post.get('created_at'))}.")
                sources += _post_sources([post])
            else:
                text += " No one else has posted about it since your own last post or position on it."
        say.say(text, sources)
    if len(rows) > limit:
        say.say(f"There {'is' if len(rows) - limit == 1 else 'are'} {len(rows) - limit} more; ask “Tell me "
                "more” for a longer list.")


def _tied(say: _Building, facet: str, solutions: list[dict[str, Any]], status: bool, limit: int,
          first: bool = True) -> None:
    """The solutions the asker proposed, approves or opposes (`facet`): how many, then one paragraph each."""
    tie, head, none = _TIES[facet]
    rows = [row for row in solutions if tie in row["ties"]]
    if not rows:
        say.say(none)
        return
    say.say(head.format(n=_count(len(rows), "solution")) + (" " + NO_DECISIONS if status and first else ""))
    _standing(say, rows, status, limit)


def about_me(member: Any, intent: Intent, more: bool = False) -> Reply:
    """The answer to a question about the asker, from their own account: their name, their statements and the
    issues they raised, the solutions they proposed, approve and oppose, and the articles and principles their
    statements and questions cite. Their anonymous posts are theirs too; the answer is shown only to them."""
    limit = LONG if more else SHORT
    posts = graph_own_posts.my_posts(member.key, graph_ask_own.POSTS_LIMIT)
    solutions = graph_ask_own.own_solutions(member.key)
    say = _Building()
    if "who" in intent.facets and not posts and not solutions:
        say.say(f"You are signed in as {member.name}. The database holds no statements, solutions or positions of "
                "yours yet.")
    elif "who" in intent.facets:
        if posts:
            _posted(say, posts, graph_ask_own.own_issues(member.key), limit,
                    lead=f"You are signed in as {member.name}. You have posted")
        else:
            say.say(f"You are signed in as {member.name}. You have not posted a statement yet.")
        if solutions:
            held = {tie: sum(tie in row["ties"] for row in solutions) for tie in _TIE_WORDS}
            say.say(f"You have proposed {_count(held['propose'], 'solution')}, and you approve "
                    f"{held['approve'] or 'none'} and oppose {held['oppose'] or 'none'}.",
                    [_solution_source(row) for row in solutions[:limit]])
        _principles(say, posts, member.key, limit)
        if more and solutions:  # "Tell me more" after "Who am I?": each solution once, with where it stands
            say.say("Here is where support stands today for each of those solutions; the database keeps no decisions.")
            _standing(say, solutions, True, limit, ties=True)
    tied = [facet for facet in intent.facets if facet in _TIES]
    for facet in intent.facets:
        if facet == "posted":
            _posted(say, posts, graph_ask_own.own_issues(member.key), limit)
        elif facet == "principles":
            _principles(say, posts, member.key, limit)
        elif facet in _TIES:
            _tied(say, facet, solutions, intent.status, limit, first=facet == tied[0])
    reply = say.reply(kind="me", facets=list(intent.facets), posts=len(posts), solutions=len(solutions))
    reply.personal = True
    return reply


def named_issue(question: str) -> dict[str, str] | None | bool:
    """The issue a tally question names: {key, name}; None when it names nothing (the whole database); False when
    its other words find no issue first, so the question is not one this module can count."""
    query = search.question_query(_TALLY_WORDS.sub(" ", question))
    if query is None:
        return None
    rows = graph_search.search_names(query)
    if rows and rows[0]["label"] == "Issue":
        return {"key": rows[0]["key"], "name": rows[0]["name"]}
    return False


_TALLY_COPY = {"approved": ("approvals", "has been approved by anyone", "approves", "approved by {approves}, opposed by {opposes}"),
               "opposed": ("opposition", "has been opposed by anyone", "opposes", "opposed by {opposes}, approved by {approves}")}


def tally(which: str, issue: dict[str, str] | None, more: bool = False) -> Reply:
    """The answer to a tally, from the counts: the solution with the most approvals or oppositions (those that
    share the lead named together), then the next ones; or the issue with the most posts."""
    limit = LONG if more else SHORT
    say = _Building()
    if which == "discussed":
        rows = graph_ask_own.most_discussed(limit)
        if not rows:
            return Reply("empty", ask.EMPTY)
        say.say(f"The issue with the most posts is {rows[0]['name']}, with {_count(rows[0]['posts'], 'post')}."
                + (f" After it {'come' if rows[2:] else 'comes'} "
                   + _names([f"{row['name']} ({_count(row['posts'], 'post')})" for row in rows[1:3]]) + "."
                   if rows[1:] else ""), [_issue_source(row) for row in rows[:3]])
        return say.reply(kind="tally", which=which, rows=len(rows))
    word, none, counted, pattern = _TALLY_COPY[which]
    count, counts = (lambda row: row[counted]), (lambda row: pattern.format_map(row))
    rows = graph_ask_own.tally(which, issue["key"] if issue else None, limit)
    where = f"Among the solutions proposed for {issue['name']}" if issue else "Of all the solutions in the database"
    if not rows:
        say.say(f"No solution {'proposed for ' + issue['name'] if issue else 'in the database'} {none} yet.",
                [_issue_source(issue)] if issue else [])
        return say.reply(kind="tally", which=which, rows=0)
    asked = issue["key"] if issue else None
    lead = [row for row in rows if count(row) == count(rows[0])]
    if len(lead) == 1:
        text = f"{where}, {lead[0]['name']} has the most {word}: {counts(lead[0])}."
    else:
        text = (f"{where}, {len(lead)} share the most {word}, {count(lead[0])} each: "
                f"{_names([row['name'] + ' (' + counts(row) + ')' for row in lead])}.")
    after = rows[len(lead):len(lead) + 2]
    if after:
        text += " Next " + ("come " if len(after) > 1 else "comes ") + _names(
            [f"{row['name']} ({counts(row)})" for row in after]) + "."
    say.say(text, [_solution_source(row, asked) for row in lead + after])
    return say.reply(kind="tally", which=which, rows=len(rows))


def answer(question: str, earlier: list[str], member: Any, *, issue: dict[str, str] | None = None,
           on_item: bool = False) -> Reply | None:
    """The answer when the question is one of the two kinds, else None and Ask goes on as before. `member` is the
    signed-in account or None (the passphrase site); `issue` the issue whose page it was asked on, {key, name};
    `on_item` a solution's or a piece of evidence's page, where a tally is left to the page's own answer.
    "Tell me more" straight after a question about the asker gives the longer lists."""
    intent, more = read(question), bool(_MORE.search(question))
    if intent is None and earlier and more and not ask.has_own_words(question):
        intent = read(earlier[-1])
        intent = intent if intent and intent.me else None
    if intent is None:
        return None
    if intent.me:
        return about_me(member, intent, more) if member else Reply("empty", NOT_SIGNED_IN, personal=True)
    if on_item:
        return None
    if issue is None and intent.which != "discussed":
        issue = named_issue(question)
    elif issue is None and search.question_query(_TALLY_WORDS.sub(" ", question)) is not None:
        return None  # "the most discussed issue about taxes" is not a count this module keeps
    return None if issue is False else tally(intent.which, issue or None, more)
