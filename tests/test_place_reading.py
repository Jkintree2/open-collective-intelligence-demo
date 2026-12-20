"""The place a statement names, asked in a request of its own (app/place_reading.py, POST /api/place/read;
PLACE_READING_ENABLED). The form's reading is untouched by it; only the statement is sent; nothing is stored; and a
language model that is missing, limited, slow or answers badly gives no place. No network, no database."""

import importlib
import json
from dataclasses import replace

import httpx
import pytest
from fastapi.testclient import TestClient

from app import extract as reading, followups, place_reading, routes_place
from app.auth import DailyLimit, KeyedLimit, MinuteBucket
from app.config import Settings
from app.payload import PlaceItem

SETTINGS = Settings("test passphrase", "test secret", "test admin", "neo4j://localhost:7687", "neo4j", "test",
                    app_env="local", llm_api_key="offline test key", places_enabled=True, place_reading_enabled=True)
HAIL = "An unprecedented hail storm hit Wichita, Kansas last June."


def answering(reply, sent=None, status=200):
    def respond(request):
        if sent is not None:
            sent.append(json.loads(request.content))
        content = reply if isinstance(reply, str) else json.dumps(reply)
        return httpx.Response(status, json={"choices": [{"message": {"content": content}}]})
    return httpx.MockTransport(respond)


def test_the_request_is_its_own_and_leaves_the_readings_instructions_alone():
    # Its instructions are not the reading's, share nothing with them, and the reading has no place rule left.
    assert place_reading.PLACE_RULES not in reading.SYSTEM_PROMPT
    assert "place" not in reading.READING_RULES.lower().replace("replace", "")
    assert not hasattr(reading, "PLACE_RULE") and not hasattr(reading, "system_prompt")
    assert reading.build_messages("x", "Tester", reading.Candidates.empty())[0]["content"] == reading.SYSTEM_PROMPT
    assert followups.SYSTEM_PROMPT.startswith(reading.SYSTEM_PROMPT[:200])
    for word in ("node", "edge", "graph", "cypher", "entity", "extraction"):
        assert word not in place_reading.PLACE_RULES.lower()


def test_only_the_statement_is_sent_and_the_answer_is_short():
    sent = []
    found = place_reading.read_place(HAIL, SETTINGS, request_id="r1", transport=answering(
        {"place": {"country": "United States", "area": "Wichita"}}, sent))
    assert found == {"country": "US", "area": "Wichita"}
    body = sent[0]
    assert body["messages"][0] == {"role": "system", "content": place_reading.PLACE_RULES}
    assert json.loads(body["messages"][1]["content"]) == {"statement": HAIL}
    assert body["max_tokens"] == 60 and len(sent) == 1


@pytest.mark.parametrize("reply, want", [
    ({"place": {"country": "Germany", "area": None}}, {"country": "DE", "area": None}),
    ({"place": {"country": "US", "area": "x" * 2000}}, {"country": "US", "area": "X" + "x" * 79}),
    ('```json\n{"place": {"country": "DE"}}\n```', {"country": "DE", "area": None}),
    ({"place": None}, None), ({}, None), ({"place": "United States"}, None), ({"place": 5}, None),
    ({"place": ["US"]}, None), ({"place": {"area": "Springfield"}}, None), ({"place": {"country": "Atlantis"}}, None),
    ({"place": {"country": 7, "area": "Austin"}}, None), ("not json", None), ("[1, 2]", None), ("", None),
])
def test_whatever_comes_back_is_a_place_or_nothing_and_never_an_error(reply, want):
    assert place_reading.read_place(HAIL, SETTINGS, transport=answering(reply)) == want


def test_no_call_without_a_key_a_statement_or_an_allowance():
    def forbidden(request):
        raise AssertionError("no request may be made")
    never = httpx.MockTransport(forbidden)
    assert place_reading.read_place(HAIL, replace(SETTINGS, llm_api_key=None), transport=never) is None
    assert place_reading.read_place("   ", SETTINGS, transport=never) is None
    assert place_reading.read_place(HAIL, SETTINGS, limited=lambda: True, transport=never) is None


def test_a_failing_language_model_is_asked_once_and_gives_no_place():
    sent = []
    assert place_reading.read_place(HAIL, SETTINGS, transport=answering({"place": None}, sent, status=500)) is None
    assert len(sent) == 1

    def slow(request):
        raise httpx.ReadTimeout("slow")
    assert place_reading.read_place(HAIL, SETTINGS, transport=httpx.MockTransport(slow)) is None


def test_the_log_holds_counts_and_never_the_statement(caplog):
    caplog.set_level("INFO")
    place_reading.read_place(HAIL, SETTINGS, request_id="r9", transport=answering(
        {"place": {"country": "United States", "area": "Wichita"}}))
    lines = "\n".join(record.getMessage() for record in caplog.records)
    assert '"event": "place_reading"' in lines and '"status": "ok"' in lines and '"request_id": "r9"' in lines
    assert "Wichita" not in lines and "hail" not in lines.lower()


def test_parse_reply_reads_a_place_as_the_place_row_does():
    assert place_reading.parse_reply('{"place": {"country": "United States", "area": " Austin "}}') == PlaceItem(
        country="United States", area="Austin")
    assert place_reading.parse_reply('{"place": null}') is None
    with pytest.raises(ValueError):
        place_reading.parse_reply("no object here")


# The route.
@pytest.fixture
def api(monkeypatch):
    holder = {"settings": SETTINGS}
    monkeypatch.setattr("app.config.get_settings", lambda: holder["settings"])
    monkeypatch.setattr("app.auth.get_settings", lambda: holder["settings"])
    main = importlib.import_module("app.main")
    monkeypatch.setattr(main, "settings", holder["settings"])
    monkeypatch.setattr(main, "attempt_bucket", MinuteBucket(period=3600))
    monkeypatch.setattr(routes_place, "person_limit", KeyedLimit(1000, 600))
    monkeypatch.setattr(routes_place, "site_minute", MinuteBucket(capacity=1000, period=60))
    monkeypatch.setattr(routes_place, "site_daily", DailyLimit(capacity=1000))
    for name, value in (("list_posts", lambda limit: []), ("post_structure", lambda ids: {}),
                        ("top_issues", lambda limit: [])):
        monkeypatch.setattr(main.graph, name, value)
    calls = []

    def fake(statement, settings, **kwargs):
        calls.append((statement, kwargs["limited"]()))
        return {"country": "US", "area": "Wichita"}
    monkeypatch.setattr(place_reading, "read_place", fake)
    client = TestClient(main.app, base_url="https://testserver")

    def enter():
        assert client.post("/enter", data={"passphrase": "test passphrase"}, follow_redirects=False).status_code == 303

    def ask(text=HAIL, **more):
        return client.post("/api/place/read", json={"text": text}, headers={"origin": "https://testserver"}, **more)

    def switch(**changes):
        holder["settings"] = replace(SETTINGS, **changes)
        monkeypatch.setattr(main, "settings", holder["settings"])
    return type("Api", (), {"client": client, "enter": staticmethod(enter), "ask": staticmethod(ask),
                            "calls": calls, "switch": staticmethod(switch)})


def test_the_route_answers_the_place_for_someone_let_in(api):
    assert api.ask().status_code in (401, 403) and api.calls == []  # not let in: refused before anything is read
    api.enter()
    answer = api.ask()
    assert answer.status_code == 200 and answer.json() == {"place": {"country": "US", "area": "Wichita"}}
    assert api.calls == [(HAIL, False)]


def test_the_route_is_not_there_with_the_switch_off(api):
    api.enter()
    api.switch(place_reading_enabled=False)
    assert api.ask().status_code == 404 and api.calls == []


def test_the_route_needs_the_sites_own_origin_and_a_statement_that_fits(api):
    api.enter()
    assert api.client.post("/api/place/read", json={"text": HAIL},
                           headers={"origin": "https://elsewhere.example"}).status_code == 403
    assert api.ask("x" * 4001).status_code == 422
    assert api.calls == []


def test_the_route_has_an_allowance_of_its_own(api, monkeypatch):
    api.enter()
    monkeypatch.setattr(routes_place, "person_limit", KeyedLimit(1, 600))
    api.ask(); api.ask()
    assert [limited for _, limited in api.calls] == [False, True]
    monkeypatch.setattr(routes_place, "person_limit", KeyedLimit(1000, 600))
    monkeypatch.setattr(routes_place, "site_daily", DailyLimit(capacity=0))
    api.ask()
    assert api.calls[-1][1] is True
