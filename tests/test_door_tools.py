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


# post_statement: a statement as written, or with the form its issue, solutions and evidence make.
from app.auth import PostSpacing  # noqa: E402
from app.extract import Candidates  # noqa: E402
from app.text import TEXT_MAX  # noqa: E402

WRITER = door.DoorMember("acct:ada", "Ada Tester", True)


@pytest.fixture
def stub_write(monkeypatch):
    stub = SimpleNamespace(writes=[], fail=False)

    def merge_post(*args, **kwargs):
        if stub.fail:
            raise RuntimeError("the database said no")
        stub.writes.append((args, kwargs))
        return "post-id"

    monkeypatch.setattr("app.graph.merge_post", merge_post)
    monkeypatch.setattr("app.graph.candidates", Candidates.empty)
    monkeypatch.setattr("app.auth.post_spacing", PostSpacing())
    monkeypatch.setattr(door, "posts_per_key", KeyedLimit(20, 86400))
    return stub


def post(arguments, member=WRITER):
    return door.call(member, "post_statement", arguments, site_url=SITE, request_id="r1")


def test_a_key_that_can_only_read_cannot_post(stub_write):
    with pytest.raises(door.Refused, match="This key can only read. Let it post from My account on the website."):
        post({"text": "Rents doubled."}, member=MEMBER)
    assert stub_write.writes == []


def test_a_statement_with_a_form_is_resolved_and_written_as_a_door_post(stub_write):
    out = post({"text": " Rents doubled. ", "issue": "Affordable housing",
                "solutions": ["Build more social housing"], "evidence": ["https://example.org/rents", "My own rent"]})
    (args, kwargs), = stub_write.writes
    assert kwargs["source"] == "door" and kwargs["checks"] is None and kwargs["place"] is None
    assert kwargs["one_stance"] is True and kwargs["request_id"] == "r1"
    assert args[:5] == (WRITER.key, "Ada Tester", False, "Ada Tester", "Rents doubled.")
    resolved = args[5]
    assert [row["name"] for row in resolved.issues] == ["Affordable housing"]
    assert [(row["name"], row["for_issue_key"], row["stance"]) for row in resolved.solutions] == [
        ("Build more social housing", "affordable housing", "none")]
    assert [(row["url"], row["stance"], row["target_key"]) for row in resolved.evidence] == [
        ("https://example.org/rents", "supports", "affordable housing"), (None, "supports", "affordable housing")]
    assert out == ("Added to the database. https://record.example/issues/affordable%20housing"
                   " To check or change it on the website, open https://record.example/posts/post-id/edit")


def test_a_statement_with_no_form_is_saved_as_written(stub_write):
    out = post({"text": "Rents doubled."})
    (args, kwargs), = stub_write.writes
    assert args[4] == "Rents doubled." and args[5].is_empty and kwargs["source"] == "door"
    # The form on a phone cannot be changed, so the answer says where the statement's own Edit page is.
    assert out == ("Added to the database. https://record.example/"
                   " To check or change it on the website, open https://record.example/posts/post-id/edit")


@pytest.mark.parametrize("blank", [{"issue": "", "solutions": [], "evidence": []}, {"issue": None}, {"issue": "  "}])
def test_an_empty_form_is_the_same_as_none(stub_write, blank):
    post({"text": "Rents doubled.", **blank})
    assert stub_write.writes[0][0][5].is_empty


def test_anonymous_hides_the_name_and_keeps_the_account(stub_write):
    post({"text": "Rents doubled.", "anonymous": True})
    args = stub_write.writes[0][0]
    assert args[:4] == (WRITER.key, None, True, None)


@pytest.mark.parametrize("arguments", [{}, {"text": ""}, {"text": "   "}, {"text": 5}, {"text": "x" * (TEXT_MAX + 1)},
                                       {"text": "ok", "issue": "Housing", "solutions": 5},
                                       {"text": "ok", "evidence": [{"a": 1}]},
                                       {"text": "ok", "issue": ["a list"]},
                                       {"text": "ok", "anonymous": "yes"},
                                       {"text": "ok", "issue": "Housing", "solutions": ["s"] * 40}])
def test_a_malformed_post_gets_a_plain_sentence_and_writes_nothing(stub_write, arguments):
    with pytest.raises(door.Refused) as refused:
        post(arguments)
    assert str(refused.value).startswith(("Please", "That is longer than"))
    assert stub_write.writes == [] and door.posts_per_key.uses == {}


@pytest.mark.parametrize("arguments, named", [({"text": "ok", "solutions": ["Build homes"]}, "Build homes"),
                                              ({"text": "ok", "evidence": ["A study"]}, "A study"),
                                              ({"text": "ok", "issue": "!!!"}, "!!!")])
def test_a_row_the_form_cannot_keep_is_named_and_nothing_is_saved(stub_write, arguments, named):
    with pytest.raises(door.Refused, match="Please check the form: ") as refused:
        post(arguments)
    assert named in str(refused.value) and stub_write.writes == [] and door.posts_per_key.uses == {}


def test_the_21st_post_of_a_day_is_refused(stub_write, monkeypatch):
    monkeypatch.setattr("app.auth.post_spacing", PostSpacing(seconds=0))
    for _ in range(20):
        post({"text": "Rents doubled."})
    with pytest.raises(door.Refused, match="today's limit"):
        post({"text": "Rents doubled."})
    assert len(stub_write.writes) == 20


def test_a_second_post_inside_20_seconds_is_refused_and_a_failed_write_gives_its_turn_back(stub_write):
    stub_write.fail = True
    with pytest.raises(RuntimeError):
        post({"text": "Rents doubled."})
    assert door.posts_per_key.uses == {}
    stub_write.fail = False
    post({"text": "Rents doubled."})  # the failed write took no turn
    with pytest.raises(door.Refused, match="Please wait a moment before posting again."):
        post({"text": "Rents doubled again."})
    assert len(stub_write.writes) == 1 and len(door.posts_per_key.uses["acct:ada"]) == 1


def test_post_statement_is_defined_and_only_its_text_is_required():
    tool = next(t for t in door.TOOLS if t["name"] == "post_statement")
    assert tool["inputSchema"]["required"] == ["text"]
    assert list(tool["inputSchema"]["properties"]) == ["text", "issue", "solutions", "evidence", "anonymous"]
    assert [t["name"] for t in door.TOOLS] == ["search_records", "open_item", "post_statement"]


# After the branch review, 10 December 2026.
def test_a_post_refused_for_coming_too_soon_takes_nothing_from_the_sites_day(stub_write):
    """One key hammering post_statement must not use up the day for every other member."""
    post({"text": "Rents doubled."})
    for _ in range(50):
        with pytest.raises(door.Refused, match="Please wait a moment"):
            post({"text": "Again."})
    assert door.site_daily.used == 1


def test_a_post_that_could_not_be_saved_takes_nothing_from_the_sites_day(stub_write):
    stub_write.fail = True
    with pytest.raises(RuntimeError):
        post({"text": "Rents doubled."})
    assert door.site_daily.used == 0


def test_a_post_the_sites_day_refuses_takes_no_turn_from_the_member(stub_write, monkeypatch):
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=0))
    with pytest.raises(door.Refused, match="today's limit"):
        post({"text": "Rents doubled."})
    assert door.posts_per_key.uses == {} and stub_write.writes == []
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=5))
    post({"text": "Rents doubled."})  # the refusal did not start the twenty seconds


def test_an_item_too_big_to_send_whole_is_trimmed_to_valid_json_that_says_what_is_left_out(monkeypatch):
    big = {"asked_about": "the issue Housing", "issues": [{"name": "Housing"}],
           "solutions": [{"id": f"S{n}", "name": "Build homes " * 10} for n in range(10)],
           "evidence": [{"id": f"E{n}", "name": "A long report " * 12, "link": "https://example.org/" + "r" * 60}
                        for n in range(30)],
           "posts": []}
    text = json.dumps(big, separators=(",", ":"))
    assert len(text) > 4000
    monkeypatch.setattr("app.ask.issue_digest", lambda key, *, cap: SimpleNamespace(text=text))
    out = open_item("/issues/housing")
    shown = json.loads(out)
    assert len(out) <= 4000 and shown["issues"] == [{"name": "Housing"}]
    left = shown["left_out_to_fit"]
    assert left["evidence"] == 30 - len(shown["evidence"]) and left["evidence"] > 0
    assert len(shown["solutions"]) + left.get("solutions", 0) == 10


def test_an_item_that_fits_is_sent_as_it_is(monkeypatch):
    text = json.dumps({"issues": [{"name": "Housing"}], "posts": []}, separators=(",", ":"))
    monkeypatch.setattr("app.ask.issue_digest", lambda key, *, cap: SimpleNamespace(text=text))
    assert open_item("/issues/housing") == text


# Branch check, 12 December 2026.
def test_an_issue_with_many_sub_issues_is_trimmed_there_and_keeps_its_statements(monkeypatch):
    big = {"asked_about": "the issue Housing",
           "issues": [{"name": "Housing", "sub_issues": [f"A sub-issue about rents, number {n}" for n in range(200)]}],
           "solutions": [{"id": "S1", "name": "Build homes"}], "evidence": [],
           "posts": [{"id": "P1", "by": "Ada Tester", "text": "Rents doubled."}]}
    monkeypatch.setattr("app.ask.issue_digest",
                        lambda key, *, cap: SimpleNamespace(text=json.dumps(big, separators=(",", ":"))))
    out = open_item("/issues/housing")
    shown = json.loads(out)
    assert len(out) <= 4000 and shown["posts"] == big["posts"] and shown["solutions"] == big["solutions"]
    assert shown["left_out_to_fit"] == {"sub_issues": 200 - len(shown["issues"][0]["sub_issues"])}


@pytest.mark.parametrize("text", [json.dumps({"asked_about": "x" * 5000, "posts": []}), "not JSON " * 600,
                                  json.dumps(["a list"] * 900)])
def test_an_item_that_cannot_be_trimmed_is_still_whole_json(monkeypatch, text):
    monkeypatch.setattr("app.ask.issue_digest", lambda key, *, cap: SimpleNamespace(text=text))
    out = open_item("/issues/housing")
    assert len(out) <= 4000 and "left_out_to_fit" in json.loads(out)


@pytest.mark.parametrize("link", ["https://example.org/a b", "https://", "http://[bad", "https://user@example.org/x"])
def test_a_link_the_form_cannot_read_is_named_in_the_refusal(stub_write, link):
    with pytest.raises(door.Refused) as refused:
        post({"text": "Rents doubled.", "issue": "Affordable housing", "evidence": ["My own rent", link]})
    assert str(refused.value) == ("Please give each link in the evidence as a whole address, like "
                                  "https://example.org/page. This one could not be read: " + link)
    assert stub_write.writes == [] and door.posts_per_key.uses == {}


# From Hanami, 12 December 2026: a small language model sent evidence as the one word "none", and the post
# the person had just approved was refused. On a phone there is no second turn to put that right.
def test_one_text_where_a_list_is_asked_for_is_a_list_of_one(stub_write):
    post({"text": "Rents doubled.", "issue": "Affordable housing", "solutions": "Build more homes",
          "evidence": " A city report on rents "})
    form = stub_write.writes[0][0][5]
    assert [row["name"] for row in form.solutions] == ["Build more homes"]
    assert [row["name"] for row in form.evidence] == ["A city report on rents"]


@pytest.mark.parametrize("nothing", ["none", "None.", "N/A", " null ", "no evidence", ["none"], ["None", " n/a "], "-"])
def test_a_word_that_only_says_there_is_nothing_is_nothing(stub_write, nothing):
    post({"text": "Rents doubled.", "issue": "Affordable housing", "solutions": nothing, "evidence": nothing})
    form = stub_write.writes[0][0][5]
    assert form.solutions == [] and form.evidence == []


def test_an_issue_that_only_says_there_is_nothing_is_no_issue(stub_write):
    post({"text": "Rents doubled.", "issue": "None", "evidence": ["none"]})
    form = stub_write.writes[0][0][5]
    assert form.issues == [] and form.evidence == []


def test_a_name_that_holds_such_a_word_is_still_a_name(stub_write):
    post({"text": "Rents doubled.", "issue": "Affordable housing", "evidence": ["None of the new homes were let"]})
    assert [row["name"] for row in stub_write.writes[0][0][5].evidence] == ["None of the new homes were let"]


def test_a_link_may_be_longer_than_a_name(stub_write):
    link = "https://example.org/report?" + "q" * 900
    post({"text": "Rents doubled.", "issue": "Affordable housing", "evidence": [" " + link]})
    assert [row["url"] for row in stub_write.writes[0][0][5].evidence] == [link]
    with pytest.raises(door.Refused, match="Please give the issue as text"):
        post({"text": "Rents doubled.", "issue": "Affordable housing", "evidence": ["https://example.org/" + "q" * 2000]})
    with pytest.raises(door.Refused, match="Please give the issue as text"):
        post({"text": "Rents doubled.", "issue": "Affordable housing", "evidence": ["A description " * 30]})


# An issue named a little differently from the one in the database (15 December 2026). A phone app's language
# model names the issue without seeing the names the database has.
EDIT = " To check or change it on the website, open https://record.example/posts/post-id/edit"


def holding(monkeypatch, *names):
    issues = {name.lower(): {"name": name, "parent_key": None} for name in names}
    monkeypatch.setattr("app.graph.candidates", lambda: Candidates(issues=issues))


def test_an_issue_whose_words_one_existing_issue_holds_is_filed_there_and_the_answer_says_so(stub_write, monkeypatch):
    holding(monkeypatch, "Need for world government", "Affordable housing")
    out = post({"text": "The world needs one.", "issue": "World government", "solutions": ["A world parliament"],
                "evidence": ["A report"]})
    resolved = stub_write.writes[0][0][5]
    assert resolved.issues == [{"key": "need for world government", "name": "Need for world government",
                                "existing": True}]
    # Its solutions and its evidence go to that issue too.
    assert [row["for_issue_key"] for row in resolved.solutions] == ["need for world government"]
    assert [row["target_key"] for row in resolved.evidence] == ["need for world government"]
    assert out == ('Added to the database under the issue already there, "Need for world government". '
                   "https://record.example/issues/need%20for%20world%20government" + EDIT)


def test_a_name_more_than_one_issue_holds_is_a_new_issue_as_before(stub_write, monkeypatch):
    holding(monkeypatch, "Need for world government", "World government by treaty")
    out = post({"text": "The world needs one.", "issue": "World government"})
    assert stub_write.writes[0][0][5].issues == [{"key": "world government", "name": "World government",
                                                  "existing": False}]
    assert out == "Added to the database. https://record.example/issues/world%20government" + EDIT


def test_a_name_no_issue_holds_is_a_new_issue_as_before(stub_write, monkeypatch):
    holding(monkeypatch, "Need for world government")
    out = post({"text": "Rents doubled.", "issue": "World housing"})  # "world" alone is not every word
    assert stub_write.writes[0][0][5].issues[0] == {"key": "world housing", "name": "World housing", "existing": False}
    assert out == "Added to the database. https://record.example/issues/world%20housing" + EDIT


def test_a_name_that_is_in_the_database_is_used_as_it_is(stub_write, monkeypatch):
    holding(monkeypatch, "World government", "Need for world government")
    out = post({"text": "The world needs one.", "issue": "world government"})
    assert stub_write.writes[0][0][5].issues[0]["key"] == "world government"
    assert out.startswith("Added to the database. https://record.example/issues/world%20government")


@pytest.mark.parametrize("given, held", [("Governments of the world", True),  # endings and small words aside
                                         ("War", False),                      # whole words: not "warming"
                                         ("The issue", False)])               # no word that says what it is about
def test_words_are_matched_whole_and_without_their_endings(given, held):
    issues = {"k": {"name": "Need for world government"}, "w": {"name": "Global warming"}}
    assert (door.existing_issue(given, issues) is not None) is held
