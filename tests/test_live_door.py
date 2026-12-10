"""The door's keys against a real database (Q62 to Q66)."""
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
