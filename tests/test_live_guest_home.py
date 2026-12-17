"""Guests on Home (GUEST_HOME_ENABLED), on the fixture record (seed plus tests/fixtures/ask_record.json): a guest
opens Home, asks a question and reads a statement into the form through the real reads, and nothing is written, no
question is kept and no member's name is sent to the language model or shown. The language model is the one thing
stubbed: its two calls answer from here. Live: the disposable Neo4j only."""

import importlib
import json

import pytest
from fastapi.testclient import TestClient

from app import ask, extract, guest_home
from app.auth import DailyLimit, KeyedLimit, MinuteBucket
from app.config import Settings
from app.extract import CardPayload, Extraction
from scripts.asks import load_fixture
from test_live_guest_view import BAND, NAMES, NOINDEX, WORDS, read

pytestmark = pytest.mark.live

SAME = {"sec-fetch-site": "same-origin"}
COUNTS = """
CALL () { MATCH (n) RETURN count(n) AS nodes }
CALL () { MATCH ()-[r]->() RETURN count(r) AS edges }
CALL () { MATCH (q:Question) RETURN count(q) AS questions }
RETURN [nodes, edges, questions] AS counts
"""
QUESTION = "What do people say about a carbon tax?"
STATEMENT = "A global carbon tax would cut emissions, and I approve of holding a referendum on it."
CARD = {"found": True, "language_ok": True, "issues": [{"name": "Global climate coordination"}],
        "solutions": [{"name": "Global carbon tax by referendum", "for_issue": "Global climate coordination",
                       "stance": "approve"}], "evidence": []}


@pytest.fixture
def guest_home_site(live_graph, monkeypatch):
    load_fixture()
    live_graph.driver().execute_query("CALL db.awaitIndexes(60)", database_=live_graph.database())
    settings = Settings("gate words", "member secret", "admin words", "neo4j://unused", "neo4j", "test",
                        app_env="local", accounts_enabled=True, site_url="https://record.example",
                        guest_view_enabled=True, guest_home_enabled=True, ask_enabled=True, about_enabled=True,
                        places_enabled=True, evidence_check_enabled=True, home_enabled="on", llm_api_key="test-key")
    for target in ("app.config.get_settings", "app.auth.get_settings"):
        monkeypatch.setattr(target, lambda: settings)
    main = importlib.import_module("app.main")
    monkeypatch.setattr(main, "settings", settings)
    monkeypatch.setattr(guest_home, "visitor_limit", KeyedLimit(10, 86400))
    monkeypatch.setattr(guest_home, "site_daily", DailyLimit(100))
    monkeypatch.setattr(guest_home, "site_minute", MinuteBucket(capacity=1000, period=60.0))
    sent = []

    def answering(messages, settings, **kw):  # cites the first two posts of whatever digest it was given
        sent.append(("ask", messages))
        return Extraction({"in_record": True, "answer": [{"text": "People differ on the tax.", "sources": ["P1", "P2"]}]},
                          "{}", "fake", 1)

    def reading(messages, settings, **kw):
        sent.append(("extract", messages))
        return Extraction(CardPayload.model_validate(CARD), json.dumps(CARD), "fake", 1)

    monkeypatch.setattr(ask, "call_model", answering)
    monkeypatch.setattr(extract, "call_model", reading)
    client = TestClient(main.app, raise_server_exceptions=False)  # no lifespan: live_graph holds the driver
    yield client, live_graph, sent
    client.close()


def member_names(graph):
    """Every member's name that is not also a word of some statement or item (those show as that text)."""
    words = " ".join(read(graph, WORDS, "words"))
    names = [name for name in read(graph, NAMES, "names") if name not in words]
    assert len(names) >= 3
    return names


def test_a_guest_uses_home_and_the_database_is_left_exactly_as_it_was(guest_home_site):
    client, graph, sent = guest_home_site
    before, names = read(graph, COUNTS, "counts"), member_names(graph)

    home = client.get("/")
    assert home.status_code == 200 and BAND in home.text and NOINDEX in home.text
    assert 'action="/guest/home"' in home.text and '<button type="button" id="post" hidden disabled></button>' in home.text
    # The band and the line in the form name John on purpose, as the person to write to; the rest names nobody.
    page = home.text.split('<aside class="guest-band"', 1)[0] + home.text.split("</aside>", 1)[1]
    note = page.split('<p class="notice guest-form-note">', 1)[1].split("</p>", 1)[0]
    page = page.replace(note, "")
    assert [name for name in names if name in page] == []
    assert '<p class="byline">A member · ' in page and 'class="post question"' not in page

    answer = client.post("/api/guest/ask", json={"question": QUESTION}, headers=SAME)
    body = answer.json()
    assert answer.status_code == 200 and body["status"] == "answered" and body["question_id"] is None
    assert len(body["sources"]) == 2 and {source["name"] for source in body["sources"]} <= {"A member", "Anonymous"}
    # What the language model was sent: posts by "A member" or "Anonymous", and no member's name anywhere.
    record = json.loads(sent[0][1][1]["content"])["record"]
    assert len(record["posts"]) >= 2 and {post["by"] for post in record["posts"]} <= {"A member", "Anonymous"}
    assert [name for name in names if name in sent[0][1][1]["content"]] == []
    assert [name for name in names if name in answer.text] == []

    offered = client.get("/api/guest/candidates").json()
    assert offered["held"] == {} and len(offered["issues"]) > 3
    read_in = client.post("/api/guest/extract", json={"text": STATEMENT}, headers=SAME).json()
    assert read_in["source"] == "model" and read_in["payload"]["solutions"][0]["name"] == "Global carbon tax by referendum"
    shown = client.post("/api/guest/preview", json={"text": STATEMENT, **{key: CARD[key] for key in (
        "issues", "solutions", "evidence")}}, headers=SAME).json()
    assert shown["sentences"] and any(line.startswith("A guest approves ") for line in shown["sentences"])

    without_script = client.post("/guest/home", data={"text": QUESTION}, headers=SAME)
    assert without_script.status_code == 200 and "People differ on the tax." in without_script.text

    assert [kind for kind, _ in sent] == ["ask", "extract", "ask"]
    assert guest_home.site_daily.used == 3
    assert read(graph, COUNTS, "counts") == before


def test_every_way_to_write_refuses_a_guest_and_writes_nothing(guest_home_site):
    client, graph, sent = guest_home_site
    before = read(graph, COUNTS, "counts")
    card = {"text": STATEMENT, **{key: CARD[key] for key in ("issues", "solutions", "evidence")}}
    for path in ("/api/posts", "/api/extract", "/api/preview", "/api/ask", "/api/check-evidence"):
        assert client.post(path, json={**card, "question": QUESTION, "url": "https://example.org/a",
                                       "about": "Global climate coordination"}, headers=SAME).status_code == 401, path
    for path in ("/api/guest/posts", "/api/guest/check-evidence", "/guest/posts"):
        assert client.post(path, json=card, headers=SAME).status_code == 404, path
    for path, data in (("/posts", {"text": STATEMENT}), ("/home", {"text": STATEMENT}), ("/ask", {"question": QUESTION}),
                       ("/solutions/global%20carbon%20tax%20by%20referendum/stance", {"choice": "approve"})):
        response = client.post(path, data=data, headers=SAME, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"].startswith("/sign-in"), path
    assert sent == [] and read(graph, COUNTS, "counts") == before


def test_a_question_the_language_model_finds_nothing_for_is_not_kept_for_a_guest(guest_home_site, monkeypatch):
    client, graph, _ = guest_home_site
    before = read(graph, COUNTS, "counts")
    monkeypatch.setattr(ask, "call_model", lambda messages, settings, **kw: Extraction(
        {"in_record": False, "answer": []}, "{}", "fake", 1))
    body = client.post("/api/guest/ask", json={"question": "What about the moons of Jupiter?"}, headers=SAME).json()
    assert body["status"] == "empty" and body["message"] == ask.EMPTY
    assert read(graph, COUNTS, "counts") == before
