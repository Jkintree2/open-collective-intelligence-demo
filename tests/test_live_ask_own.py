"""Ask about me (John, 14 December 2026), on the fixture record (seed plus tests/fixtures/ask_record.json): Q62 to
Q66, and the answers built from them. Live: the disposable Neo4j only."""

from types import SimpleNamespace

import pytest

from app import ask_own, graph_ask_own
from scripts.asks import load_fixture

pytestmark = pytest.mark.live
CLIMATE = "global climate coordination"
ADA = SimpleNamespace(key="acct:ada", name="Ada Okafor")


@pytest.fixture
def record(live_graph):
    load_fixture()
    live_graph.driver().execute_query("CALL db.awaitIndexes(60)", database_=live_graph.database())
    return live_graph


def test_q62_the_issues_a_member_raised(record):
    assert {row["name"] for row in graph_ask_own.own_issues("acct:ada")} == {"Global climate coordination",
                                                                              "Homelessness"}
    assert graph_ask_own.own_issues("acct:nobody") == []


def test_q63_a_members_solutions_with_where_support_stands(record):
    rows = {row["name"]: row for row in graph_ask_own.own_solutions("acct:ada")}
    assert set(rows) == {"Carbon fee and dividend", "Global referendum on the UDHR and Earth Charter",
                         "Global carbon tax by referendum"}
    tax, fee = rows["Global carbon tax by referendum"], rows["Carbon fee and dividend"]
    assert (tax["ties"], tax["approves"], tax["opposes"], tax["supports"], tax["refutes"]) == (["approve"], 4, 3, 0, 1)
    assert tax["issues"] == [{"key": CLIMATE, "name": "Global climate coordination"}]
    # Posts by others since Ada took her stance on 1 October; her own later post is not one of them.
    assert tax["newer"] == 4 and tax["newest_post_id"] not in ("ask-01", "ask-08")
    assert sorted(fee["ties"]) == ["approve", "propose"] and (fee["newer"], fee["newest_post_id"]) == (0, None)
    assert graph_ask_own.own_solutions("acct:nobody") == []


def test_q64_and_q65_the_most_approved_and_most_opposed(record):
    approved = graph_ask_own.tally("approved", limit=3)
    assert [(row["name"], row["approves"], row["opposes"]) for row in approved] == [
        ("Global carbon tax by referendum", 4, 3), ("United Nations Parliamentary Assembly", 3, 0),
        ("Carbon border adjustment", 3, 1)]
    opposed = graph_ask_own.tally("opposed")
    assert opposed[0]["name"] == "Global carbon tax by referendum" and all(row["opposes"] > 0 for row in opposed)
    in_issue = graph_ask_own.tally("approved", CLIMATE)
    assert [row["name"] for row in in_issue][:2] == ["Global carbon tax by referendum", "Carbon border adjustment"]
    assert all(row["approves"] > 0 for row in in_issue)
    assert graph_ask_own.tally("approved", "no such issue") == []


def test_q66_the_issues_with_the_most_posts(record):
    rows = graph_ask_own.most_discussed(3)
    assert rows[0]["name"] == "Global climate coordination"
    assert [row["posts"] for row in rows] == sorted((row["posts"] for row in rows), reverse=True) and rows[-1]["posts"] > 0


def test_the_answers_on_the_fixture_record(record):
    who = ask_own.answer("Who am I?", [], ADA)
    assert who.paragraphs[0]["text"].startswith("You are signed in as Ada Okafor. You have posted 3 statements, the "
                                                "newest on 18 October 2026. You raised 2 issues:")
    assert who.paragraphs[1]["text"] == "You have proposed 2 solutions, and you approve 3 and oppose none."
    status = ask_own.answer("What is the status of solutions that I have approved?", [], ADA)
    assert len(status.paragraphs) == 4
    assert any(p["text"].startswith("Global carbon tax by referendum: approved by 4, opposed by 3. 1 piece of evidence "
                                    "refutes it and none supports it. Others have posted about it 4 times")
               for p in status.paragraphs)
    most = ask_own.answer("Which proposed solution has the most approval?", [], None)
    assert most.paragraphs[0]["text"].startswith("Of all the solutions in the database, Global carbon tax by "
                                                 "referendum has the most approvals: approved by 4, opposed by 3.")
    named = ask_own.answer("Which solution for homelessness has the most approval?", [], None)
    assert named.paragraphs[0]["text"] == ("Among the solutions proposed for Homelessness, Global referendum on the "
                                           "UDHR and Earth Charter has the most approvals: approved by 2, opposed by 0.")
