"""GET /mcp/search (v0.4): the door's finds, in the shape a phone app's own search setting reads.

Hanami (10 December 2026) gives what an MCP tool returns to the person and not to its language model, but
gives its language model what its search setting returns. So the door answers that setting too: the same
key, the same limits, and results that put the proposed solutions first, which is what made the model write
an answer after one search (docs/handoffs/2026-12-10-inspector-and-hanami-check.md). The wording is part of
it: the same order with shorter words ("Solution: ...", "A solution proposed for the issue ...") left four
answers in ten empty, so these tests hold the words as well as the order.
"""
import json
import logging
import re
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app import door, door_keys, door_search
from app.auth import DailyLimit, KeyedLimit

SITE = "https://record.example"
NAME = "Open Collective Intelligence"
MEMBER = door.DoorMember("acct:ada", "Ada Tester", False)
DAY = datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc)
KEY = "oci_" + "k" * 43
AUTH = {"authorization": f"Bearer {KEY}"}

HOUSING = {
    "asked_about": "the issue Affordable housing",
    "issues": [{"name": "Affordable housing", "people_claiming": 3}],
    "solutions": [
        {"id": "S1", "name": "Build more social housing", "issues": ["Affordable housing"],
         "approved_by": 4, "opposed_by": 1, "proposed_in": ["P2"]},
        {"id": "S2", "name": "Cap rent rises", "issues": ["Affordable housing"],
         "approved_by": 2, "opposed_by": 2, "proposed_in": ["P9"]},  # P9 is not among the posts read
    ],
    "evidence": [{"id": "E1", "name": "Rent rose 30 percent in five years", "link": "https://example.org/rents",
                  "about": [{"what": "issue Affordable housing", "side": "supports", "post": "P1"}]}],
    "posts": [
        {"id": "P1", "by": "Ada Tester", "date": "2026-11-03", "text": "Rents in my street have doubled."},
        {"id": "P2", "by": "Anonymous", "date": "2026-11-05", "text": "The council should build homes itself."},
        {"id": "P3", "by": "Bob Tester", "date": "2026-11-06", "text": "A third statement."},
        {"id": "P4", "by": "Bob Tester", "date": "2026-11-07", "text": "A fourth statement."},
    ],
}


def name_row(label, key, name, score=1.0):
    return {"label": label, "key": key, "name": name, "score": score, "solution_homes": [], "evidence_homes": []}


def post_row(pid, text, name="Ada Tester", anonymous=False):
    return {"id": pid, "text": text, "display_name": name, "anonymous": anonymous, "created_at": DAY,
            "seed": False, "edited_at": None}


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch):
    monkeypatch.setattr(door, "reads_per_key", KeyedLimit(200, 86400))
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=2000))


@pytest.fixture
def stub(monkeypatch):
    stub = SimpleNamespace(names=[], posts=[], structure={}, digests={}, opened=[])
    monkeypatch.setattr("app.graph_search.search_names", lambda query: list(stub.names))
    monkeypatch.setattr("app.graph_search.search_posts", lambda query, limit=20: list(stub.posts)[:limit])
    monkeypatch.setattr("app.graph.post_structure", lambda ids: {pid: stub.structure.get(pid, []) for pid in ids})

    def digest(kind):
        def read(key, *, cap):
            stub.opened.append((kind, key))
            found = stub.digests.get((kind, key))
            return None if found is None else SimpleNamespace(text=json.dumps(found))
        return read

    monkeypatch.setattr("app.ask.issue_digest", digest("issue"))
    monkeypatch.setattr("app.ask.solution_digest", digest("solution"))
    monkeypatch.setattr("app.ask.evidence_digest", digest("evidence"))
    return stub


def housing(stub):
    stub.names = [name_row("Issue", "affordable housing", "Affordable housing", 3.0),
                  name_row("Solution", "cap rent rises", "Cap rent rises", 1.0)]
    stub.digests[("issue", "affordable housing")] = HOUSING
    return stub


def results(question="housing", member=MEMBER):
    return door_search.results(member, question, site_url=SITE, site_name=NAME)


# The shape that made a small language model answer after one search, with the summary ahead of it since
# 15 December 2026.
def test_the_summary_comes_first_then_each_proposed_solution_then_the_issues_statements(stub):
    housing(stub)
    found = results("what can be done about housing?")
    assert [row["title"] for row in found] == [
        "What the Open Collective Intelligence database says about Affordable housing",
        "Solution proposed in the database for Affordable housing: Build more social housing",
        "Solution proposed in the database for Affordable housing: Cap rent rises",
        "Statement by Ada Tester, 3 November 2026, on Affordable housing",
        "Statement by Anonymous, 5 November 2026, on Affordable housing"]
    assert stub.opened == [("issue", "affordable housing")]  # the one issue found: a solution found opens nothing


# Up to three issues are read, as Ask reads (15 December 2026): one name found is not always the one meant.
WORLD = {"asked_about": "the issue Need for world government",
         "issues": [{"name": "Need for world government", "people_claiming": 6}],
         "solutions": [{"id": "S1", "name": "Platform for digital democracy", "issues": ["Need for world government"],
                        "approved_by": 5, "opposed_by": 0, "proposed_in": []}],
         "evidence": [], "posts": []}
DUPLICATE = {"asked_about": "the issue World government",
             "issues": [{"name": "World government", "people_claiming": 1}], "solutions": [], "evidence": [],
             "posts": [{"id": "P1", "by": "Ada Tester", "date": "2026-12-15", "text": "A statement from a phone."}]}


def world(stub):
    """What the search finds for "government": the short name posted once scores above the issue in use."""
    stub.names = [name_row("Issue", "world government", "World government", 2.7),
                  name_row("Issue", "need for world government", "Need for world government", 2.4)]
    stub.digests[("issue", "world government")] = DUPLICATE
    stub.digests[("issue", "need for world government")] = WORLD
    return stub


def test_an_issue_with_nothing_under_it_never_hides_the_one_people_use(stub):
    world(stub)
    found = results("What does the database say about world government")
    assert [row["title"] for row in found] == [
        "What the Open Collective Intelligence database says about Need for world government",
        "Solution proposed in the database for Need for world government: Platform for digital democracy",
        "Statement by Ada Tester, 15 December 2026, on World government"]  # its statement says more than its name
    assert found[2]["content"] == "A statement from a phone."
    assert found[2]["url"] == "https://record.example/issues/world%20government"
    assert stub.opened == [("issue", "world government"), ("issue", "need for world government")]


def test_a_short_name_with_a_solution_of_its_own_still_goes_after_the_one_people_use(stub):
    """As John's phone post made it: one statement, one solution, one person (tried in Hanami, 16 December)."""
    world(stub)
    stub.digests[("issue", "world government")] = {**DUPLICATE, "solutions": [
        {"id": "S9", "name": "Ratify the UDHR by referendum", "issues": ["World government"],
         "approved_by": 1, "opposed_by": 0, "proposed_in": []}]}
    stub.digests[("issue", "need for world government")] = {**WORLD, "posts": [
        {"id": f"P{n}", "by": "Anonymous", "date": "2026-12-01", "text": "A statement."} for n in range(2, 5)]}
    assert results("world government database")[0]["title"] == (
        "What the Open Collective Intelligence database says about Need for world government")


def test_two_issues_holding_as_much_keep_the_searchs_own_order(stub):
    world(stub)
    stub.digests[("issue", "need for world government")] = {**DUPLICATE, "issues": [
        {"name": "Need for world government", "people_claiming": 1}]}
    assert results("government")[0]["title"] == "What the Open Collective Intelligence database says about World government"


def test_the_issue_whose_name_holds_more_of_the_question_leads(stub):
    stub.names = [name_row("Issue", "housing", "Housing", 3.0),
                  name_row("Issue", "affordable housing", "Affordable housing", 2.0)]
    stub.digests[("issue", "housing")] = {**HOUSING, "issues": [{"name": "Housing", "people_claiming": 9}]}
    stub.digests[("issue", "affordable housing")] = HOUSING
    found = results("Is affordable housing possible?")
    assert found[0]["title"] == "What the Open Collective Intelligence database says about Affordable housing"
    assert found[3]["title"] == "Housing"  # an issue in use that is not the first keeps its one line


def test_at_most_three_issues_are_read_for_one_question(stub):
    stub.names = [name_row("Issue", f"housing {n}", f"Housing {n}", 9.0 - n) for n in range(6)]
    for n in range(6):
        stub.digests[("issue", f"housing {n}")] = {**HOUSING, "issues": [{"name": f"Housing {n}", "people_claiming": 3}]}
    results("housing")
    assert stub.opened == [("issue", "housing 0"), ("issue", "housing 1"), ("issue", "housing 2")]


def test_the_words_for_the_place_asked_are_not_searched(stub, monkeypatch):
    asked = []
    monkeypatch.setattr("app.graph_search.search_names", lambda query: asked.append(query) or [])
    results("What does the database say about government")
    results("What does this website say about government?")
    assert asked == ["(government government*)"] * 2


def test_a_solution_says_who_approves_it_and_carries_the_statement_that_proposed_it(stub):
    housing(stub)
    first, second = results()[1:3]
    assert first["content"] == ("People using Open Collective Intelligence proposed this solution: Build more social "
                                "housing. Approved by 4, opposed by 1. The council should build homes itself.")
    assert first["url"] == "https://record.example/solutions/build%20more%20social%20housing"
    assert second["content"] == ("People using Open Collective Intelligence proposed this solution: Cap rent rises. "
                                 "Approved by 2, opposed by 2.")


def test_the_summary_counts_the_claimants_ranks_the_solutions_and_names_the_evidence(stub):
    housing(stub)
    summary = results()[0]
    assert summary["content"] == (
        "In the Open Collective Intelligence database, 3 people claim the issue of Affordable housing. "
        "2 solutions have been proposed. The ones with the most support: "
        "Build more social housing (approved by 4, opposed by 1); Cap rent rises (approved by 2, opposed by 2). "
        "Evidence given to support a claim or a solution here: Rent rose 30 percent in five years.")
    assert summary["url"] == "https://record.example/issues/affordable%20housing"


def test_the_summary_says_what_is_not_there_yet(stub):
    world(stub)
    stub.names = stub.names[:1]
    assert results("government")[0]["content"] == (
        "In the Open Collective Intelligence database, 1 person claims the issue of World government. "
        "No solution has been proposed for it yet. No evidence has been given yet.")


def test_the_summary_sorts_evidence_by_the_side_its_writer_gave_and_says_how_many_more(stub):
    housing(stub)
    def piece(n, side):
        return {"id": f"E{n}", "name": f"Report {n}", "about": [{"what": "solution S1", "side": side}]}
    stub.digests[("issue", "affordable housing")] = {
        **HOUSING, "issues": [{"name": "Affordable housing", "people_claiming": 0, "sub_issues": ["Rents", "Land"]}],
        "solutions": [{"id": f"S{n}", "name": f"Plan {n}", "approved_by": 9 - n, "opposed_by": 0} for n in range(8)],
        "evidence": [piece(n, "supports") for n in range(5)] + [piece(9, "refutes")]}
    assert results()[0]["content"] == (
        "In the Open Collective Intelligence database, nobody claims the issue of Affordable housing. "
        "The counts that follow take in its 2 sub-issues. "
        "8 solutions have been proposed. The ones with the most support: Plan 0 (approved by 9, opposed by 0); "
        "Plan 1 (approved by 8, opposed by 0); Plan 2 (approved by 7, opposed by 0). "
        "Also proposed: Plan 3; Plan 4; Plan 5; and 2 more. "
        "Evidence given to support a claim or a solution here: Report 0; Report 1; Report 2; and 2 more. Evidence given to refute one: Report 9.")


def test_the_summary_names_no_person(stub):
    """It is made of counts and of the names of issues, solutions and evidence only, so the writer of an
    anonymous statement cannot be named by it, and neither can anyone else."""
    housing(stub)
    summary = results()[0]
    assert "Tester" not in summary["title"] + summary["content"]


def test_the_summary_alone_may_be_longer_and_never_longer_than_its_limit(stub):
    housing(stub)
    long = "A very long name indeed " * 12
    stub.digests[("issue", "affordable housing")] = {
        **HOUSING, "solutions": [{"id": f"S{n}", "name": long + str(n), "approved_by": 1, "opposed_by": 0}
                                 for n in range(9)],
        "evidence": [{"id": f"E{n}", "name": long + str(n), "about": [{"side": "supports"}, {"side": "refutes"}]}
                     for n in range(9)]}
    found = results()
    assert door_search.CONTENT_CHARS < len(found[0]["content"]) <= door_search.SUMMARY_CHARS
    assert found[0]["content"].endswith(".")  # the names are cut shorter until the whole of it fits
    assert all(len(row["content"]) <= door_search.CONTENT_CHARS for row in found[1:])


def test_a_statement_is_given_as_written_with_the_page_it_is_on(stub):
    housing(stub)
    statement = results()[3]
    assert statement == {"title": "Statement by Ada Tester, 3 November 2026, on Affordable housing", "content": "Rents in my street have doubled.",
                         "url": "https://record.example/issues/affordable%20housing"}


def test_there_are_never_more_than_five_and_none_is_long(stub):
    housing(stub)
    stub.digests[("issue", "affordable housing")] = {
        **HOUSING,
        "solutions": [{"id": f"S{n}", "name": f"Solution number {n}", "issues": ["Affordable housing"],
                       "approved_by": 1, "opposed_by": 0, "proposed_in": ["P1"]} for n in range(9)],
        "posts": [{"id": "P1", "by": "Ada Tester", "date": "2026-11-03", "text": "word " * 900}]}
    found = results()
    assert len(found) == 5
    assert [row["title"].split(" ")[0] for row in found] == ["What"] + ["Solution"] * 3 + ["Statement"]
    assert all(len(row["content"]) <= door_search.CONTENT_CHARS for row in found[1:])
    assert all(len(row["title"]) <= door_search.TITLE_CHARS for row in found)


def test_a_solution_or_a_piece_of_evidence_found_first_is_opened_as_itself(stub):
    stub.names = [name_row("Solution", "cap rent rises", "Cap rent rises", 5.0)]
    stub.digests[("solution", "cap rent rises")] = {**HOUSING, "asked_about": "the solution Cap rent rises",
                                                    "solutions": HOUSING["solutions"][1:]}
    found = results("rent caps")
    assert stub.opened == [("solution", "cap rent rises")]
    assert found[0]["title"] == "Solution proposed in the database for Affordable housing: Cap rent rises"
    assert found[0]["url"] == "https://record.example/solutions/cap%20rent%20rises"
    assert all(row["url"].startswith("https://record.example/") for row in found)


def test_with_no_name_found_the_issue_a_found_statement_claims_is_opened(stub):
    stub.posts = [post_row("p1", "Rents doubled.")]
    stub.structure = {"p1": [{"rel": "CLAIM", "to_label": "Issue", "to_key": "affordable housing"}]}
    stub.digests[("issue", "affordable housing")] = HOUSING
    found = results("rents")
    assert [row["title"] for row in found] == [
        "What the Open Collective Intelligence database says about Affordable housing",  # the name as written,
        "Solution proposed in the database for Affordable housing: Build more social housing",  # not the key
        "Solution proposed in the database for Affordable housing: Cap rent rises",
        "Statement by Ada Tester, 3 November 2026, on Affordable housing"]
    # The statement that matched the question is the one given, on the issue's page.
    assert found[3]["content"] == "Rents doubled."
    assert found[3]["url"] == "https://record.example/issues/affordable%20housing"


def test_statements_that_claim_no_issue_come_as_themselves_and_stay_anonymous(stub):
    stub.posts = [post_row("p1", "Rents doubled.", anonymous=True), post_row("p2", "Rents tripled.", name="Bob Tester")]
    found = results("rents")
    assert found == [
        {"title": "Statement by Anonymous, 3 November 2026", "content": "Rents doubled.",
         "url": "https://record.example/"},
        {"title": "Statement by Bob Tester, 3 November 2026", "content": "Rents tripled.",
         "url": "https://record.example/"}]
    assert "Ada" not in json.dumps(found)


@pytest.mark.parametrize("question", ["", "   ", "?", "the of and", None, 7])
def test_a_search_with_no_usable_words_finds_nothing(stub, question):
    housing(stub)
    assert results(question) == []


def test_nothing_found_is_an_empty_list(stub):
    """Not a result that says so: that made a small language model search on until it wrote nothing."""
    assert results("unicorns") == []


def test_a_name_whose_page_is_gone_finds_nothing_and_does_not_break(stub):
    stub.names = [name_row("Issue", "gone", "Gone")]
    assert results("gone") == []


def test_a_search_counts_as_one_read_and_the_201st_of_a_day_is_refused(stub):
    housing(stub)
    for _ in range(200):
        results()
    with pytest.raises(door.Refused) as refused:
        results()
    assert str(refused.value) == door.LIMIT_REACHED
    assert results(member=door.DoorMember("acct:bob", "Bob Tester", False))  # another key is not held up


def test_a_search_with_no_usable_words_is_not_counted(stub):
    for _ in range(300):
        results("?")
    assert door.reads_per_key.take(MEMBER.key)


def test_nothing_is_sent_to_the_language_model(stub, monkeypatch):
    housing(stub)
    monkeypatch.setattr("httpx.post", lambda *a, **k: pytest.fail("the door must not call out"))
    monkeypatch.setattr("httpx.Client", lambda *a, **k: pytest.fail("the door must not call out"))
    assert results()


def test_what_a_person_reads_under_an_answer_keeps_to_the_sites_words(stub):
    """A phone app lists each title under its answer, so a member reads them. No dash, and none of the words
    the site never shows (CLAUDE.md, rule 5)."""
    housing(stub)
    fixed = " ".join(row["title"] + " " + row["content"] for row in results())
    for said in HOUSING["posts"]:
        fixed = fixed.replace(said["text"], "")
    assert NAME in fixed  # the site's name comes from SITE_NAME, never from the code (CLAUDE.md, rule 12)
    assert "Open Collective" not in open(door_search.__file__, encoding="utf-8").read()
    assert not re.search(r"[‒-―]| - ", fixed)
    assert not re.search(r"\b(node|edge|graph|cypher|model|extraction|entity|card|record)\b", fixed, re.I)


# The address.
@pytest.fixture
def site(member_app, switch, monkeypatch):
    switch(door_enabled=True)
    members = {door_keys.key_hash(KEY): {"key": "acct:ada", "name": "Ada Tester", "email": "ada@example.org",
                                         "write": False}}
    monkeypatch.setattr("app.graph_door.member_by_key", lambda key_hash: members.get(key_hash))
    seen = SimpleNamespace(calls=[], answer=[{"title": "Issue: Affordable housing", "content": "An issue.",
                                              "url": "https://record.example/issues/affordable%20housing"}])

    def fake_results(member, question, *, site_url, site_name):
        seen.calls.append((member, question, site_url))
        seen.site_name = site_name
        if question == "refuse":
            raise door.Refused(door.LIMIT_REACHED)
        if question == "boom":
            raise RuntimeError("secret detail")
        return seen.answer

    monkeypatch.setattr("app.door_search.results", fake_results)

    def get(query="q=housing&format=json", headers=AUTH):
        return member_app.client.get("/mcp/search" + ("?" + query if query else ""), headers=headers)

    return SimpleNamespace(get=get, members=members, seen=seen, client=member_app.client,
                           settings=member_app.settings)


def test_the_address_is_not_found_while_the_door_is_off(member_app):
    assert member_app.client.get("/mcp/search?q=housing", headers=AUTH).status_code == 404


@pytest.mark.parametrize("headers", [{}, {"authorization": "Bearer oci_wrong"}, {"authorization": "Basic abc"}])
def test_no_key_or_a_wrong_key_is_refused(site, headers):
    answer = site.get(headers=headers)
    assert answer.status_code == 401 and answer.headers["www-authenticate"] == "Bearer"
    assert site.seen.calls == []


def test_a_withdrawn_key_is_refused_at_once(site):
    assert site.get().status_code == 200
    site.members.clear()
    assert site.get().status_code == 401


def test_the_member_cookie_opens_nothing(site, member_app):
    member_app.sign_in()
    assert site.get(headers={}).status_code == 401


def test_another_sites_origin_is_refused(site):
    assert site.get(headers={**AUTH, "origin": "https://evil.example"}).status_code == 403


def test_it_answers_in_the_shape_a_search_setting_reads(site):
    answer = site.get("q=what+can+be+done+about+housing%3F&format=json&time_range=year")
    assert answer.status_code == 200
    assert answer.headers["content-type"] == "application/json"
    assert answer.headers["cache-control"] == "no-store"
    assert answer.json() == {"query": "what can be done about housing?", "results": site.seen.answer}
    member, question, site_url = site.seen.calls[0]
    assert (member.key, member.write, question, site_url) == ("acct:ada", False, "what can be done about housing?", SITE)
    assert not hasattr(member, "admin") and site.seen.site_name == site.settings.site_name


def test_no_question_is_an_empty_answer(site):
    site.seen.answer = []
    assert site.get("").json() == {"query": "", "results": []}


def test_a_question_far_too_long_is_cut_before_it_is_read(site):
    site.get("q=" + "w" * 5000)
    assert len(site.seen.calls[0][1]) == door_search.QUESTION_CHARS


def test_over_the_limit_is_429_with_nothing_found(site):
    answer = site.get("q=refuse")
    assert answer.status_code == 429 and answer.json() == {"query": "refuse", "results": []}


def test_a_search_that_breaks_is_503_and_tells_the_app_nothing(site):
    answer = site.get("q=boom")
    assert answer.status_code == 503 and answer.json() == {"query": "boom", "results": []}
    assert "secret" not in answer.text


def test_neither_the_key_nor_the_question_is_logged(site, caplog):
    with caplog.at_level(logging.INFO, logger="oci"):
        site.get("q=my+private+question")
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert KEY not in logged and door_keys.key_hash(KEY) not in logged
    assert "private" not in logged
    assert '"tool": "search"' in logged
