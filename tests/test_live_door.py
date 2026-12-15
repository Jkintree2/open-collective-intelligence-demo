"""The door's keys against a real database (Q67 to Q71)."""
from datetime import datetime, timezone

import pytest

from app import graph_accounts, graph_door
from tests.test_live_accounts import make_account

pytestmark = pytest.mark.live
NOW = datetime(2026, 12, 10, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def member(live_graph):
    make_account(live_graph)
    return "acct:ada"


def test_a_key_finds_its_member_and_a_new_key_kills_the_old_one(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    assert graph_door.member_by_key("hash-one")["key"] == member
    assert graph_door.member_by_key("hash-one")["write"] is False
    graph_door.set_key(member, "hash-two", NOW)
    assert graph_door.member_by_key("hash-one") is None
    assert graph_door.member_by_key("hash-two")["key"] == member


def test_a_new_key_never_inherits_writing(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    assert graph_door.set_write(member, True) is True
    assert graph_door.member_by_key("hash-one")["write"] is True
    graph_door.set_key(member, "hash-two", NOW)
    assert graph_door.member_by_key("hash-two")["write"] is False


def test_a_withdrawn_key_finds_nobody_and_writing_cannot_be_switched_on_without_a_key(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    assert graph_door.key_state(member) == {"made_at": NOW, "write": False}
    graph_door.withdraw_key(member)
    assert graph_door.member_by_key("hash-one") is None
    assert graph_door.key_state(member) is None
    assert graph_door.set_write(member, True) is False


def test_a_member_who_is_switched_off_has_no_working_key(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    graph_accounts.set_active(member, False)
    assert graph_door.member_by_key("hash-one") is None


def test_a_key_never_says_its_member_is_an_administrator(live_graph, member):
    live_graph.driver().execute_query("MATCH (p:Person {key: $key}) SET p.admin = true", key=member,
                                      database_=live_graph.database())
    graph_door.set_key(member, "hash-one", NOW)
    assert set(graph_door.member_by_key("hash-one")) == {"key", "name", "email", "write"}


def test_an_account_not_yet_accepted_cannot_hold_a_key(live_graph):
    make_account(live_graph, "acct:bob", "bob@example.org", accepted=False)
    graph_door.set_key("acct:bob", "hash-bob", NOW)
    assert graph_door.member_by_key("hash-bob") is None and graph_door.key_state("acct:bob") is None


# The three tools against a real database: what a phone's app would get, start to finish.
from app import door, graph_own_posts  # noqa: E402
from app.auth import DailyLimit, KeyedLimit, PostSpacing  # noqa: E402
from app.extract import CardPayload, resolve_payload  # noqa: E402

SITE = "https://record.example"


@pytest.fixture
def writer(live_graph, member, monkeypatch):
    monkeypatch.setattr("app.auth.post_spacing", PostSpacing(seconds=0))
    monkeypatch.setattr(door, "posts_per_key", KeyedLimit(20, 86400))
    monkeypatch.setattr(door, "reads_per_key", KeyedLimit(200, 86400))
    monkeypatch.setattr(door, "site_daily", DailyLimit(capacity=2000))
    return door.DoorMember(member, "Ada Tester", True)


def call(who, name, **arguments):
    return door.call(who, name, arguments, site_url=SITE, request_id=None)


def source_of(graph, person):
    return [r["source"] for r in graph.driver().execute_query(
        "MATCH (:Person {key: $key})-[:POSTED]->(p:Post) RETURN p.source AS source", key=person,
        database_=graph.database()).records]


def test_a_door_post_is_listed_edited_and_deleted_like_any_other(live_graph, writer):
    out = call(writer, "post_statement", text="Rents in my street have doubled.", issue="Affordable housing",
               solutions=["Build more social housing"], evidence=["https://example.org/rents"])
    assert source_of(live_graph, writer.key) == ["door"]
    (mine,) = graph_own_posts.my_posts(writer.key, 10)
    # The answer gives the address of this statement's own Edit page, by the id it was saved with.
    assert out == ("Added to the database. https://record.example/issues/affordable%20housing"
                   f" To check or change it on the website, open https://record.example/posts/{mine['id']}/edit")
    assert mine["text"] == "Rents in my street have doubled." and mine["display_name"] == "Ada Tester"
    changed = resolve_payload(CardPayload.model_validate({"issues": [{"name": "Affordable housing"}]}),
                              live_graph.candidates())
    assert graph_own_posts.edit_own_post(writer.key, mine["id"], changed, text="Rents doubled.", source="manual",
                                         extraction_raw=None, model=None, latency_ms=None, now=NOW) is True
    assert graph_own_posts.delete_own_post(writer.key, mine["id"]) is True
    assert graph_own_posts.my_posts(writer.key, 10) == []


def test_a_statement_sent_as_written_is_kept_with_no_form(live_graph, writer):
    assert call(writer, "post_statement", text="Rents doubled.").startswith(
        "Added to the database. https://record.example/ To check or change it on the website, open "
        "https://record.example/posts/")
    assert source_of(live_graph, writer.key) == ["door"]
    assert live_graph.candidates().issues == {}


def test_what_was_posted_is_found_and_opened_and_an_anonymous_writer_stays_unnamed(live_graph, writer):
    call(writer, "post_statement", text="Rents in my street have doubled.", issue="Affordable housing",
         solutions=["Build more social housing"])
    call(writer, "post_statement", text="My landlord raised the rents twice.", issue="Affordable housing",
         anonymous=True)
    live_graph.driver().execute_query("CALL db.awaitIndexes(60)", database_=live_graph.database())
    found = call(writer, "search_records", question="What is happening with rents and housing?")
    assert "Issues:\n- Affordable housing https://record.example/issues/affordable%20housing" in found
    assert "- Build more social housing https://record.example/solutions/build%20more%20social%20housing" in found
    assert "- Ada Tester, " in found and "Rents in my street have doubled." in found
    anonymous = next(line for line in found.splitlines() if "landlord" in line)
    assert anonymous.startswith("- Anonymous, ") and "Ada" not in anonymous
    for kind in ("issues/affordable%20housing", "solutions/build%20more%20social%20housing"):
        opened = call(writer, "open_item", link=f"{SITE}/{kind}")
        assert "Affordable housing" in opened and len(opened) <= 4000
    opened = call(writer, "open_item", link=f"{SITE}/issues/affordable%20housing")
    assert "landlord" in opened and opened.count("Ada Tester") == opened.count("doubled")
    with pytest.raises(door.Refused, match="Nothing in the database is at that link."):
        call(writer, "open_item", link="/issues/no%20such%20issue")


def test_a_search_setting_gets_the_summary_then_the_solution_and_no_name_for_an_anonymous_writer(live_graph, writer):
    """GET /mcp/search's results, against a real database: the same finds, the summary first, then the solution."""
    from app import door_search
    call(writer, "post_statement", text="The council should build homes itself.", issue="Affordable housing",
         solutions=["Build more social housing"])
    call(writer, "post_statement", text="My landlord raised the rents twice.", issue="Affordable housing",
         anonymous=True)
    live_graph.driver().execute_query("CALL db.awaitIndexes(60)", database_=live_graph.database())
    found = door_search.results(writer, "affordable housing rents", site_url=SITE, site_name="Test site")
    assert found[0]["title"] == "What the Test site database says about Affordable housing"
    assert found[0]["content"] == (
        # Two: an account's anonymous statements count apart from its named ones (D2), here as on the issue's page.
        "In the Test site database, 2 people claim the issue of Affordable housing. 1 solution has been proposed: "
        "Build more social housing (approved by 0, opposed by 0). No evidence has been given yet.")
    assert found[0]["url"] == "https://record.example/issues/affordable%20housing"
    assert found[1]["title"] == "Solution proposed in the database for Affordable housing: Build more social housing"
    assert found[1]["content"].startswith("People using Test site proposed this solution: Build more social housing.")
    assert found[1]["url"] == "https://record.example/solutions/build%20more%20social%20housing"
    assert "The council should build homes itself." in found[1]["content"]
    assert 1 < len(found) <= 5 and all(row["url"].startswith(SITE + "/") for row in found)
    landlord = next(row for row in found if "landlord" in row["content"])
    assert landlord["title"].startswith("Statement by Anonymous, ") and "Ada" not in landlord["title"]
    assert door_search.results(writer, "unicorns and dragons", site_url=SITE, site_name="Test site") == []


def test_an_issue_named_a_little_differently_is_filed_under_the_one_in_the_database(live_graph, writer):
    """15 December 2026: "World government" from a phone made a second issue beside "Need for world government"."""
    call(writer, "post_statement", text="Nations cannot solve this alone.", issue="Need for world government")
    out = call(writer, "post_statement", text="The world needs one government.", issue="World government",
               solutions=["A world parliament"])
    assert out.startswith('Added to the database under the issue already there, "Need for world government". '
                          "https://record.example/issues/need%20for%20world%20government To check or change it")
    assert sorted(live_graph.candidates().issues) == ["need for world government"]
