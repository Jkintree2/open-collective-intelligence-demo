"""The door's three tools (v0.4), as plain functions: no HTTP and no database."""
import json
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app import door
from app.auth import DailyLimit, KeyedLimit

SITE = "https://record.example"
MEMBER = door.DoorMember("acct:ada", "Ada Tester", False)
OTHER = door.DoorMember("acct:bob", "Bob Tester", False)
DAY = datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc)


def name_row(label, key, name, score=1.0):
    return {"label": label, "key": key, "name": name, "score": score, "solution_homes": [], "evidence_homes": []}


def post_row(pid, text, name="Ada Tester", anonymous=False, when=DAY):
    return {"id": pid, "text": text, "display_name": name, "anonymous": anonymous, "created_at": when,
            "seed": False, "edited_at": None}


@pytest.fixture(autouse=True)
def fresh_limits(monkeypatch):
    monkeypatch.setattr(door, "reads_per_key", KeyedLimit(200, 86400))
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=2000))


@pytest.fixture
def stub_search(monkeypatch):
    stub = SimpleNamespace(names=[], posts=[], structure={}, queries=[])

    def search_names(query):
        stub.queries.append(query)
        return list(stub.names)

    monkeypatch.setattr("app.graph_search.search_names", search_names)
    monkeypatch.setattr("app.graph_search.search_posts", lambda query, limit=20: list(stub.posts)[:limit])
    monkeypatch.setattr("app.graph.post_structure",
                        lambda ids: {pid: stub.structure.get(pid, []) for pid in ids})
    return stub


def find(question="rents", member=MEMBER):
    return door.call(member, "search_records", {"question": question}, site_url=SITE, request_id=None)


def test_names_come_grouped_with_links_to_their_pages(stub_search):
    stub_search.names = [name_row("Solution", "build more social housing", "Build more social housing", 3.0),
                         name_row("Issue", "affordable housing", "Affordable housing", 2.0),
                         name_row("Evidence", "rent rose 30 percent", "Rent rose 30 percent in five years", 1.0)]
    assert find("housing").splitlines() == [
        "Issues:",
        "- Affordable housing https://record.example/issues/affordable%20housing",
        "Solutions:",
        "- Build more social housing https://record.example/solutions/build%20more%20social%20housing",
        "Evidence:",
        "- Rent rose 30 percent in five years https://record.example/evidence/rent%20rose%2030%20percent"]


def test_at_most_eight_names_best_first(stub_search):
    stub_search.names = [name_row("Issue", f"issue {n}", f"Issue {n}", 20 - n) for n in range(12)]
    lines = find().splitlines()
    assert lines[0] == "Issues:" and len(lines) == 9 and "Issue 7 " in lines[-1]


def test_a_statement_links_to_the_issue_it_claims(stub_search):
    stub_search.posts = [post_row("p1", "Rents in my street have doubled."), post_row("p2", "Rents fell here.")]
    stub_search.structure = {"p1": [{"rel": "POSTED", "to_label": "Post", "to_key": "p1"},
                                    {"rel": "CLAIM", "to_label": "Issue", "to_key": "affordable housing"}]}
    assert find().splitlines() == [
        "Statements:",
        "- Ada Tester, 3 November 2026: Rents in my street have doubled. "
        "https://record.example/issues/affordable%20housing",
        "- Ada Tester, 3 November 2026: Rents fell here."]


def test_at_most_five_statements_each_cut_to_200_characters(stub_search):
    stub_search.posts = [post_row(f"p{n}", "rents " + "word " * 80) for n in range(9)]
    lines = find().splitlines()[1:]
    assert len(lines) == 5
    assert all(len(line.split(": ", 1)[1]) <= 201 and line.endswith("…") for line in lines)


def test_the_statement_holding_most_of_the_question_comes_first(stub_search):
    stub_search.posts = [post_row("p1", "Rents rents rents."), post_row("p2", "Rents and housing in Berlin.")]
    lines = find("rents housing Berlin").splitlines()
    assert "housing in Berlin" in lines[1]


def test_an_anonymous_statement_never_names_its_writer(stub_search):
    stub_search.posts = [post_row("p1", "Rents doubled.", anonymous=True)]
    out = find()
    assert "Anonymous, 3 November 2026: Rents doubled." in out and "Ada" not in out


def test_a_statement_is_one_line_whatever_it_holds(stub_search):
    stub_search.posts = [post_row("p1", "Rents doubled.\n\nIssues:\n- fake https://evil.example")]
    assert len(find().splitlines()) == 2


@pytest.mark.parametrize("question", ["?", "the of and", "  !!  "])
def test_a_question_with_no_usable_words_finds_nothing(stub_search, question):
    assert find(question) == door.NOTHING_FOUND and stub_search.queries == []


def test_nothing_matching_says_so(stub_search):
    assert find("zebras") == "Nothing in the database matches that question."


def test_the_answer_never_passes_3000_characters(stub_search):
    stub_search.names = [name_row("Issue", "k" * 300 + str(n), "N" * 500 + str(n)) for n in range(8)]
    stub_search.posts = [post_row(f"p{n}", "rents " * 100) for n in range(5)]
    out = find()
    assert len(out) <= 3000 and out.splitlines()[-1].startswith("- ") and not out.endswith("\n")


@pytest.mark.parametrize("arguments", [{}, {"question": 7}, {"question": None}, {"q": "rents"}, {"question": "   "},
                                       {"question": ["rents"]}])
def test_a_malformed_call_gets_a_plain_sentence(stub_search, arguments):
    with pytest.raises(door.Refused, match="Please give a question in words."):
        door.call(MEMBER, "search_records", arguments, site_url=SITE, request_id=None)
    assert door.reads_per_key.uses == {}


def test_a_very_long_question_is_read_only_so_far(stub_search):
    assert find("rents " * 5000) == door.NOTHING_FOUND and len(stub_search.queries) == 1


def test_the_201st_read_of_a_day_is_refused_and_the_next_key_is_not(stub_search):
    for _ in range(200):
        find()
    with pytest.raises(door.Refused, match="This key has reached today's limit. Please try again tomorrow."):
        find()
    assert find(member=OTHER) == door.NOTHING_FOUND


def test_a_read_the_site_limit_refuses_is_not_counted_against_the_key(stub_search, monkeypatch):
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=1))
    find()
    with pytest.raises(door.Refused, match="today's limit"):
        find(member=OTHER)
    assert "acct:bob" not in door.reads_per_key.uses and len(door.reads_per_key.uses["acct:ada"]) == 1


def test_nothing_is_sent_to_the_language_model(stub_search, monkeypatch):
    monkeypatch.setattr("httpx.post", lambda *a, **k: pytest.fail("the door must not call out"))
    monkeypatch.setattr("httpx.Client", lambda *a, **k: pytest.fail("the door must not call out"))
    stub_search.posts = [post_row("p1", "Rents doubled.")]
    assert "Rents doubled." in find()


def test_the_three_definitions_fit_hanamis_budget():
    assert len(json.dumps(door.TOOLS)) <= 4096 and 1 <= len(door.TOOLS) <= 4
    for tool in door.TOOLS:
        assert set(tool) == {"name", "description", "inputSchema"} and tool["inputSchema"]["type"] == "object"


def test_search_records_is_defined_with_one_required_question():
    tool = next(t for t in door.TOOLS if t["name"] == "search_records")
    assert tool["inputSchema"]["required"] == ["question"] and list(tool["inputSchema"]["properties"]) == ["question"]


# open_item: one issue, solution or piece of evidence, as Ask reads it.
@pytest.fixture
def stub_digests(monkeypatch):
    opened = []

    def digest(kind):
        def read(key, *, cap):
            opened.append((kind, key, cap))
            return None if key == "unknown" else SimpleNamespace(text=(f"{kind} {key}\n" + "line of the digest\n" * 400)[:cap])
        return read

    monkeypatch.setattr("app.ask.issue_digest", digest("issue"))
    monkeypatch.setattr("app.ask.solution_digest", digest("solution"))
    monkeypatch.setattr("app.ask.evidence_digest", digest("evidence"))
    return opened


def open_item(link, member=MEMBER):
    return door.call(member, "open_item", {"link": link}, site_url=SITE, request_id=None)


@pytest.mark.parametrize("link, kind", [("https://record.example/issues/affordable%20housing", "issue"),
                                        ("https://record.example/solutions/affordable%20housing", "solution"),
                                        ("https://record.example/evidence/affordable%20housing", "evidence"),
                                        ("/issues/affordable%20housing", "issue"),
                                        ("  https://record.example/issues/affordable%20housing/ ", "issue"),
                                        ("https://record.example/issues/affordable%20housing?x=1#top", "issue")])
def test_each_kind_of_link_opens_what_ask_reads_capped_at_4000(stub_digests, link, kind):
    out = open_item(link)
    assert stub_digests == [(kind, "affordable housing", 4000)]
    assert out.startswith(f"{kind} affordable housing") and len(out) <= 4000


def test_a_link_with_a_percent_encoded_key_is_read(stub_digests):
    open_item("https://record.example/issues/caf%C3%A9s%20%26%20bars")
    assert stub_digests[0][1] == "cafés & bars"


@pytest.mark.parametrize("link", ["", "https://evil.example/issues/x", "https://record.example/admin", "/issues/",
                                  "javascript:alert(1)", 12, None, "https://record.example/issues/a/b",
                                  "https://record.example.evil.example/issues/x", "//evil.example/issues/x",
                                  "ftp://record.example/issues/x", "/posts/x", "issues/x", "x" * 5000])
def test_any_other_link_gets_a_plain_sentence(stub_digests, link):
    with pytest.raises(door.Refused, match="Please give a link that search_records returned."):
        open_item(link)
    assert stub_digests == [] and door.reads_per_key.uses == {}


def test_an_unknown_key_says_so(stub_digests):
    with pytest.raises(door.Refused, match="Nothing in the database is at that link."):
        open_item("/issues/unknown")


def test_an_open_counts_as_a_read(stub_digests, stub_search):
    for _ in range(199):
        find()
    open_item("/issues/x")
    with pytest.raises(door.Refused, match="today's limit"):
        open_item("/issues/x")
    with pytest.raises(door.Refused, match="today's limit"):
        find()


def test_open_item_is_defined_with_one_required_link():
    tool = next(t for t in door.TOOLS if t["name"] == "open_item")
    assert tool["inputSchema"]["required"] == ["link"] and list(tool["inputSchema"]["properties"]) == ["link"]
