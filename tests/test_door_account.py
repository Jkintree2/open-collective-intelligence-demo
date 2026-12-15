"""My account's "Phone app key" section (v0.4): making a key, withdrawing it, letting it post."""
import logging
import re
from datetime import datetime, timezone
from types import SimpleNamespace

import pytest

from app import door_keys
from app.members import RELOAD_AND_RETRY

SAME_ORIGIN = {"sec-fetch-site": "same-origin"}
KEY = re.compile(r"oci_[\w-]{43,}")
MADE = datetime(2026, 12, 9, 12, 0, tzinfo=timezone.utc)


def _fakes(member_app, monkeypatch):
    """graph_door replaced by fakes that record their calls and hold one member's key state."""
    calls, state = [], {}
    monkeypatch.setattr("app.graph_accounts.who_entered", lambda key: None)

    def set_key(person, key_hash, now):
        calls.append(("set_key", person, key_hash))
        state[person] = {"made_at": MADE, "write": False}

    def withdraw_key(person):
        calls.append(("withdraw_key", person))
        state.pop(person, None)

    def set_write(person, on):
        calls.append(("set_write", person, on))
        if person in state:
            state[person]["write"] = on
        return person in state

    monkeypatch.setattr("app.graph_door.set_key", set_key)
    monkeypatch.setattr("app.graph_door.withdraw_key", withdraw_key)
    monkeypatch.setattr("app.graph_door.set_write", set_write)
    monkeypatch.setattr("app.graph_door.key_state", lambda person: state.get(person))
    return SimpleNamespace(client=member_app.client, calls=calls, state=state, sign_in=member_app.sign_in)


@pytest.fixture
def door_app(member_app, switch, monkeypatch):
    switch(door_enabled=True)
    app = _fakes(member_app, monkeypatch)
    app.sign_in()
    return app


def section(text):
    return text.split("Phone app key", 1)[1]


def test_the_section_is_absent_with_the_door_off(member_app, monkeypatch):
    app = _fakes(member_app, monkeypatch)
    app.sign_in()
    assert "Phone app key" not in app.client.get("/account").text
    for path in ("/account/key", "/account/key/withdraw", "/account/key/write"):
        assert app.client.post(path, headers=SAME_ORIGIN).status_code == 404
    assert app.calls == []


def test_with_no_key_the_section_offers_to_make_one(door_app):
    text = section(door_app.client.get("/account").text)
    assert "Make a key" in text and "Withdraw the key" not in text and "Make a new key" not in text


def test_making_a_key_shows_it_once(door_app):
    page = door_app.client.post("/account/key", headers=SAME_ORIGIN)
    assert page.status_code == 200
    key = KEY.search(page.text).group()
    assert door_app.calls == [("set_key", "acct:ada", door_keys.key_hash(key))]
    assert "It will not be shown again." in page.text
    again = door_app.client.get("/account").text
    assert key not in again and KEY.search(again) is None
    assert "You made a key on 9 December 2026." in again and "This key can only read." in again


def test_the_page_is_never_cached(door_app):
    page = door_app.client.post("/account/key", headers=SAME_ORIGIN)
    assert "no-store" in page.headers["cache-control"]


def test_a_key_is_never_logged(door_app, caplog):
    with caplog.at_level(logging.DEBUG):
        page = door_app.client.post("/account/key", headers=SAME_ORIGIN)
    key = KEY.search(page.text).group()
    logged = " ".join(record.getMessage() for record in caplog.records)
    assert key not in logged and door_keys.key_hash(key) not in logged


def test_writing_is_switched_on_and_off(door_app):
    door_app.client.post("/account/key", headers=SAME_ORIGIN)
    on = door_app.client.post("/account/key/write", data={"on": "1"}, headers=SAME_ORIGIN, follow_redirects=True)
    assert "This key can post statements as you." in on.text and "Stop this key posting" in on.text
    off = door_app.client.post("/account/key/write", data={"on": ""}, headers=SAME_ORIGIN, follow_redirects=True)
    assert "This key can only read." in off.text and "Let this key post statements" in off.text
    assert door_app.calls[1:] == [("set_write", "acct:ada", True), ("set_write", "acct:ada", False)]


def test_withdrawing_calls_withdraw(door_app):
    door_app.client.post("/account/key", headers=SAME_ORIGIN)
    page = door_app.client.post("/account/key/withdraw", headers=SAME_ORIGIN, follow_redirects=True)
    assert door_app.calls[-1] == ("withdraw_key", "acct:ada")
    assert "Make a key" in section(page.text) and "You made a key" not in page.text


@pytest.mark.parametrize("path", ["/account/key", "/account/key/withdraw", "/account/key/write"])
def test_each_post_refuses_another_site(door_app, path):
    page = door_app.client.post(path, headers={"sec-fetch-site": "cross-site"})
    assert page.status_code == 403 and RELOAD_AND_RETRY in page.text
    assert door_app.calls == []


@pytest.mark.parametrize("path", ["/account/key", "/account/key/withdraw", "/account/key/write"])
def test_signed_out_goes_to_sign_in(door_app, path):
    door_app.client.cookies.clear()
    page = door_app.client.post(path, headers=SAME_ORIGIN, follow_redirects=False)
    assert page.status_code in (302, 303) and page.headers["location"].startswith("/sign-in")
    assert door_app.calls == []


def test_the_section_says_form_never_card_and_has_no_dash(door_app):
    door_app.client.post("/account/key", headers=SAME_ORIGIN)
    text = re.sub(r"<[^>]+>", " ", section(door_app.client.get("/account").text))
    assert "card" not in text.lower() and "–" not in text and "—" not in text and " - " not in text
