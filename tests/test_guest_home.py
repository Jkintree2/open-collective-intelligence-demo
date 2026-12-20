"""Guests on Home (GUEST_HOME_ENABLED, 17 December 2026; John, 16 and 17 December). Off, everything is as with
GUEST_VIEW_ENABLED alone: a signed-out visitor is sent from Home to sign in and a guest's own addresses are not found.
On (only with GUEST_VIEW_ENABLED), a guest opens Home, asks a question and gets it answered with no member's name and
nothing kept, and sees the form the language model fills in from a statement, with no way to post it: every address
that writes still sends them to sign in. Each call to the language model counts against the guests' own limits. No
database and no language model: the reads, the reading and the answer are stubbed."""

import json
from datetime import datetime, timezone

import pytest

from app import ask, graph_questions, guest_home, routes_ask
from app.auth import DailyLimit, KeyedLimit, MinuteBucket
from app.config import (DEFAULT_GUEST_HOME_PERSON_DAILY, DEFAULT_GUEST_HOME_SITE_DAILY, load_settings)
from app.extract import CardPayload, Extraction
from app.guest import A_MEMBER
from test_guest_view import BAND, NOINDEX, SAME_SITE, sends_to_sign_in
from test_phase3_switches import REQUIRED

WHEN = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
POSTS = [{"id": "p1", "text": "The veto blocks action.", "display_name": "Bob Writer", "anonymous": False,
          "seed": False, "created_at": WHEN},
         {"id": "p2", "text": "Reform the veto.", "display_name": None, "anonymous": True, "seed": False,
          "created_at": WHEN}]
STRUCTURE = {"p1": [{"post_id": "p1", "from_label": "Person", "from_key": "bob", "from_name": "Bob Writer",
                     "rel": "CLAIM", "to_label": "Issue", "to_key": "veto", "to_name": "Security Council veto",
                     "anonymous": False, "payload": None, "homes": []}]}
DIGEST = ask.Digest("{}", {"P1": ask.Source("P1", "post", A_MEMBER, "2026-10-30", "The veto blocks action.",
                                            "/issues/veto", "Security Council veto", "post-1")},
                    posts_in=1, posts_left_out=0, issue_keys=["veto"])
ANSWERED = ask.Answer("answered", [{"text": "One writer says the veto blocks action.", "refs": [1]}],
                      list(DIGEST.sources.values()))
READING = {"found": True, "language_ok": True, "issues": [{"name": "Security Council veto"}],
           "solutions": [{"name": "Reform the veto", "for_issue": "Security Council veto", "stance": "approve"}],
           "evidence": []}
QUESTION, STATEMENT = "Why do people oppose the veto?", "The veto blocks action, so reform it."
GUEST_API = ("/api/guest/kind", "/api/guest/extract", "/api/guest/preview", "/api/guest/ask")


@pytest.fixture
def home_off(member_app, switch, monkeypatch):
    """GUEST_VIEW_ENABLED alone, with Ask, Home for members and a language model: the site as it is today."""
    graph = member_app.main.graph
    monkeypatch.setattr(member_app.main, "relative_time", lambda then, now=None: "2 weeks ago")
    monkeypatch.setattr(graph, "list_posts", lambda limit: [dict(post) for post in POSTS])
    monkeypatch.setattr(graph, "post_structure", lambda ids: json.loads(json.dumps(
        {key: rows for key, rows in STRUCTURE.items() if key in ids})))
    monkeypatch.setattr(guest_home, "visitor_limit", KeyedLimit(DEFAULT_GUEST_HOME_PERSON_DAILY, 86400))
    monkeypatch.setattr(guest_home, "site_daily", DailyLimit(DEFAULT_GUEST_HOME_SITE_DAILY))
    monkeypatch.setattr(guest_home, "site_minute", MinuteBucket(capacity=1000, period=60.0))
    # The members' own limits: a guest must never draw on them.
    monkeypatch.setattr(routes_ask, "person_limit", KeyedLimit(30, 86400))
    monkeypatch.setattr(routes_ask, "site_daily", DailyLimit(capacity=300))
    monkeypatch.setattr(routes_ask, "site_minute", MinuteBucket(capacity=1000, period=60.0))
    calls = []
    monkeypatch.setattr(ask, "record_digest", lambda question, **kw: calls.append(("digest", kw)) or DIGEST)
    monkeypatch.setattr(ask, "answer", lambda question, earlier, digest, settings, **kw:
                        calls.append(("answer", question, kw)) or ANSWERED)
    monkeypatch.setattr(member_app.main.reading, "extract", lambda text, name, candidates, settings, **kw:
                        calls.append(("extract", name, kw)) or Extraction(
                            CardPayload.model_validate(READING), json.dumps(READING), "fake", 1))
    # Nothing a guest does is kept, and no page behind a link is read for them.
    for name in ("keep", "keep_unanswered"):
        monkeypatch.setattr(graph_questions, name, lambda *args, **kwargs: pytest.fail("a guest's question kept"))
    monkeypatch.setattr(graph_questions, "recent", lambda *args, **kwargs: pytest.fail("kept questions read"))
    monkeypatch.setattr("app.routes_evidence.read_link", lambda *args, **kwargs: pytest.fail("a link read"))
    monkeypatch.setattr(graph, "create_raw_post", lambda *args, **kwargs: pytest.fail("a guest's post written"))
    member_app.calls = calls
    switch(guest_view_enabled=True, ask_enabled=True, about_enabled=True, home_enabled="on", llm_api_key="test-key",
           evidence_check_enabled=True, follow_ups_enabled=True, places_enabled=True)
    return member_app


@pytest.fixture
def guest(home_off, switch):
    switch(guest_home_enabled=True)
    return home_off


def api(client, path, body, **headers):
    return client.post(path, json=body, headers={**SAME_SITE, **headers})


def uses(app):
    return [call[0] for call in app.calls if call[0] in ("answer", "extract")]


# The switch and its settings.

def test_the_switch_is_off_unless_set_and_never_on_without_guest_view():
    assert load_settings(REQUIRED).guest_home_enabled is False
    accounts = {**REQUIRED, "ACCOUNTS_ENABLED": "true", "SITE_URL": "https://x.example"}
    assert load_settings({**accounts, "GUEST_HOME_ENABLED": "true"}).guest_home_enabled is False
    assert load_settings({**REQUIRED, "GUEST_VIEW_ENABLED": "true", "GUEST_HOME_ENABLED": "true"}).guest_home_enabled is False
    viewing = {**accounts, "GUEST_VIEW_ENABLED": "true"}
    assert load_settings(viewing).guest_home_enabled is False
    for value, expected in (("true", True), ("1", True), ("yes", True), ("", False), ("no", False)):
        assert load_settings({**viewing, "GUEST_HOME_ENABLED": value}).guest_home_enabled is expected, value


def test_the_daily_limits_have_defaults_and_can_be_changed():
    settings = load_settings(REQUIRED)
    assert (settings.guest_home_person_daily, settings.guest_home_site_daily) == (10, 100) == (
        DEFAULT_GUEST_HOME_PERSON_DAILY, DEFAULT_GUEST_HOME_SITE_DAILY)
    changed = load_settings({**REQUIRED, "GUEST_HOME_PERSON_DAILY": " 3 ", "GUEST_HOME_SITE_DAILY": "0"})
    assert (changed.guest_home_person_daily, changed.guest_home_site_daily) == (3, 0)
    for wrong in ("many", "-1", "2.5", ""):
        assert load_settings({**REQUIRED, "GUEST_HOME_PERSON_DAILY": wrong}).guest_home_person_daily == 10, wrong


# Off: as today.

def test_off_home_sends_a_visitor_to_sign_in_and_the_guest_addresses_are_not_found(home_off):
    client = home_off.client
    assert sends_to_sign_in(client.get("/", follow_redirects=False))
    assert sends_to_sign_in(client.head("/", follow_redirects=False))
    for path in GUEST_API:
        assert api(client, path, {"text": STATEMENT, "question": QUESTION}).status_code == 404, path
    assert client.get("/api/guest/candidates").status_code == 404
    assert client.post("/guest/home", data={"text": QUESTION}, headers=SAME_SITE).status_code == 404
    assert home_off.calls == []


def test_off_the_guest_pages_keep_their_menu_and_band(home_off):
    page = home_off.client.get("/issues").text
    nav = page.split("<nav>", 1)[1].split("</nav>", 1)[0]
    assert nav == '<a href="/issues">Issues</a><a href="/about">About</a><a href="/sign-in?next=/issues">Sign in</a>'
    assert '<a class="site-name" href="/issues">' in page
    assert "To post, approve or ask a question, write to John Kintree at" in page


def test_off_a_member_is_not_found_at_the_guest_addresses_either(home_off):
    home_off.sign_in()
    assert api(home_off.client, "/api/guest/ask", {"question": QUESTION}).status_code == 404
    assert home_off.calls == []


# On: Home for a guest.

def test_a_guest_opens_home_with_the_box_the_band_and_noindex(guest):
    response = guest.client.get("/", follow_redirects=False)
    page = response.text
    assert response.status_code == 200 and response.headers.get("cache-control") == "no-store"
    assert NOINDEX in page and BAND in page
    assert f'<p class="sentence">{guest_home.SENTENCE}</p>' in page
    assert "then added to a database everyone here shares" not in page
    assert 'action="/guest/home"' in page and 'data-api="/api/guest"' in page and 'data-home-ask' in page
    assert 'data-ask-url="/api/guest/ask"' in page and 'data-member="A guest"' in page
    assert ">Read my statement or question</button>" in page
    assert "Write or dictate your statement or question in the box." in page
    # The band no longer says a question needs an account.
    assert "To post or approve, write to John Kintree at" in page and "approve or ask a question" not in page
    nav = page.split("<nav>", 1)[1].split("</nav>", 1)[0]
    assert nav == ('<a href="/">Home</a><a href="/issues">Issues</a><a href="/about">About</a>'
                   '<a href="/sign-in?next=/">Sign in</a>')
    assert '<a class="site-name" href="/">' in page
    assert guest.client.head("/").status_code == 200


def test_home_shows_a_guest_no_way_to_post(guest):
    page = guest.client.get("/").text
    # The form's script looks for the two buttons, so they are in the page, hidden and switched off, with no words.
    assert '<button type="button" id="post" hidden disabled></button>' in page
    assert '<button type="button" id="plain" hidden disabled></button>' in page
    assert ">Post</button>" not in page and "Post my words only" not in page and "Post anonymously" not in page
    assert "Your name" not in page and "Post it" not in page and "Posting adds" not in page
    assert "This is the form the language model fills in from a statement." in page
    assert "nothing here is added to the database. To post, write to John Kintree at " \
           '<a href="mailto:jkintree@gmail.com">jkintree@gmail.com</a> and ask to be entered.' in page
    assert '<h3 id="sentences-title">What this would add</h3>' in page
    assert 'action="/posts"' not in page and 'action="/home"' not in page
    # No reading of evidence links, no follow-up questions, no place, for a guest.
    for script in ("evidence_check.js", "followups.js", "place.js"):
        assert script not in page, script
    assert "data-evidence-check" not in page
    for script in ("card.js", "app.js", "ask.js", "home.js"):
        assert f"/static/{script}?v=" in page, script


def test_home_lists_the_statements_for_a_guest_with_no_names_and_no_questions(guest):
    page = guest.client.get("/").text
    assert "The veto blocks action." in page and "Bob Writer" not in page
    assert f'<p class="byline">{A_MEMBER} · ' in page and '<p class="byline">Anonymous · ' in page
    assert f"<li>{A_MEMBER} claims Security Council veto</li>" in page
    assert 'class="post question"' not in page and "/edit" not in page


def test_the_other_guest_pages_gain_home_in_the_menu(guest):
    page = guest.client.get("/issues").text
    assert '<nav><a href="/">Home</a><a href="/issues">Issues</a>' in page
    assert "To post or approve, write to John Kintree at" in page


def test_a_member_still_gets_their_own_home(guest, switch, monkeypatch):
    monkeypatch.setattr(graph_questions, "recent", lambda *args, **kwargs: [])
    switch(places_enabled=False)  # the place under a post is a read of its own, not stubbed here
    guest.sign_in()
    page = guest.client.get("/").text
    assert BAND not in page and NOINDEX not in page and 'action="/home"' in page
    assert 'data-member="Ada Tester"' in page and "data-api" not in page and "data-ask-url" not in page
    assert '<button type="button" id="post" class="primary" disabled>Post</button>' in page
    assert "Bob Writer" in page and "evidence_check.js" in page


def test_without_ask_a_guest_home_only_reads_statements(guest, switch):
    switch(ask_enabled=False)
    page = guest.client.get("/").text
    assert f'<p class="sentence">{guest_home.SENTENCE_NO_ASK}</p>' in page
    assert "data-home-ask" not in page and "home.js" not in page
    assert api(guest.client, "/api/guest/ask", {"question": QUESTION}).status_code == 404
    assert api(guest.client, "/api/guest/kind", {"text": QUESTION}).json() == {"kind": "statement"}


# On: a guest asks.

def test_a_guest_question_is_answered_with_no_names_and_never_kept(guest):
    response = api(guest.client, "/api/guest/ask", {"question": QUESTION, "earlier": ["What is the veto?"]})
    body = response.json()
    assert response.status_code == 200 and body["status"] == "answered"
    assert body["paragraphs"] == [{"text": "One writer says the veto blocks action.", "refs": [1]}]
    assert body["sources"][0]["name"] == A_MEMBER and "post_id" not in body["sources"][0]
    assert body["question_id"] is None  # nothing kept, so nothing to link to (the keep stubs fail the test)
    digest, answer = guest.calls
    # The digest the language model reads is built without names; questions about the site stay the members'.
    assert digest == ("digest", {"with_names": False})
    assert answer[1] == QUESTION and answer[2]["scope"] == "record" and answer[2]["site_questions"] is False


def test_a_members_question_still_reads_names(guest, monkeypatch):
    monkeypatch.setattr(graph_questions, "keep", lambda *args, **kwargs: "0f" * 16)
    guest.sign_in()
    assert api(guest.client, "/api/ask", {"question": QUESTION}).json()["question_id"] == "0f" * 16
    assert guest.calls[0] == ("digest", {"with_names": True})
    assert guest_home.site_daily.used == 0 and routes_ask.site_daily.used == 1


def test_the_digest_built_for_a_guest_holds_no_members_name():
    posts = [({"id": "p1", "text": "The veto blocks action.", "display_name": "Bob Writer", "anonymous": False,
               "created_at": WHEN}, "veto"),
             ({"id": "p2", "text": "Reform it.", "display_name": "Cy Prover", "anonymous": True, "created_at": WHEN},
              "veto")]
    issues = [{"key": "veto", "name": "Security Council veto", "people": 2}]
    named = ask.build(None, issues, [], [], posts)
    assert "Bob Writer" in named.text and named.sources["P1"].name == "Bob Writer"
    unnamed = ask.build(None, issues, [], [], posts, with_names=False)
    assert "Bob Writer" not in unnamed.text and "Cy Prover" not in unnamed.text
    assert sorted(source.name for source in unnamed.sources.values()) == [A_MEMBER, "Anonymous"]


def test_a_guest_question_about_an_item_is_put_to_the_whole_database(guest):
    """A guest's box is Home's alone: an issue, solution or piece of evidence sent with the question is not read."""
    body = api(guest.client, "/api/guest/ask", {"question": QUESTION, "issue": "veto", "solution": "reform"}).json()
    assert body["status"] == "answered" and guest.calls[0][0] == "digest"


def test_a_guest_asking_about_themselves_is_told_to_sign_in(guest):
    body = api(guest.client, "/api/guest/ask", {"question": "Who am I?"}).json()
    assert "you are not signed in" in body["message"] and body.get("personal") is True
    assert uses(guest) == [] and guest_home.site_daily.used == 0


def test_a_guest_question_the_database_holds_nothing_on_is_not_kept_or_counted(guest, monkeypatch):
    monkeypatch.setattr(ask, "record_digest", lambda question, **kw: ask.Digest("{}", {}, 0, 0, []))
    body = api(guest.client, "/api/guest/ask", {"question": QUESTION}).json()
    assert body["status"] == "empty" and body["message"] == ask.EMPTY
    assert guest_home.site_daily.used == 0


def test_a_guest_question_without_javascript_is_answered_on_home(guest):
    response = guest.client.post("/guest/home", data={"text": QUESTION}, headers=SAME_SITE)
    page = response.text
    assert response.status_code == 200 and BAND in page and NOINDEX in page
    assert f'<p class="ask-question">{QUESTION}</p>' in page
    assert "One writer says the veto blocks action." in page and f"<li>{A_MEMBER}, 30 October 2026: " in page
    assert 'id="home-ask" data-ask data-ask-url="/api/guest/ask" aria-label="Answers"' in page  # shown, not hidden
    assert uses(guest) == ["answer"]


# On: a guest's statement and the form.

def test_a_guest_statement_fills_in_the_form_and_writes_nothing(guest):
    response = api(guest.client, "/api/guest/extract", {"text": STATEMENT, "display_name": "Mallory",
                                                        "issue": "veto"})
    body = response.json()
    assert response.status_code == 200 and body["source"] == "model"
    assert body["payload"]["issues"][0]["name"] == "Security Council veto"
    assert body["payload"]["solutions"][0]["name"] == "Reform the veto"
    # Read under "A guest", one attempt, about no item, whatever the request says.
    # A guest's form has no Place row, so the reading is never asked for a place (19 December 2026).
    assert guest.calls == [("extract", "A guest", {"request_id": guest.calls[0][2]["request_id"], "attempts": 1,
                                                   "place": False})]
    assert guest.writes == []


def test_the_form_sentences_for_a_guest_name_a_guest(guest):
    card = {"text": STATEMENT, "display_name": "Mallory", "issues": [{"name": "Security Council veto"}],
            "solutions": [{"name": "Reform the veto", "for_issue": "Security Council veto", "stance": "approve"}],
            "evidence": []}
    body = api(guest.client, "/api/guest/preview", card).json()
    assert body["sentences"] == ["A guest claims Security Council veto", "A guest proposes solution Reform the veto",
                                 "Security Council veto has proposed Reform the veto",
                                 "A guest approves Reform the veto"]
    assert "Mallory" not in json.dumps(body)
    assert guest.writes == [] and uses(guest) == []
    assert api(guest.client, "/api/guest/preview", {"text": 5}).status_code == 422


def test_the_names_the_form_offers_a_guest_hold_no_stances(guest):
    body = guest.client.get("/api/guest/candidates").json()
    assert body["held"] == {} and {"issues", "solutions", "evidence"} <= set(body)


def test_the_site_says_what_a_guests_text_is_without_the_language_model(guest):
    assert api(guest.client, "/api/guest/kind", {"text": QUESTION}).json() == {"kind": "question"}
    assert api(guest.client, "/api/guest/kind", {"text": STATEMENT}).json() == {"kind": "statement"}
    assert guest.calls == []


def test_a_guest_statement_without_javascript_comes_back_with_a_line_and_no_reading(guest):
    response = guest.client.post("/guest/home", data={"text": STATEMENT}, headers=SAME_SITE)
    assert response.status_code == 200 and guest_home.NEEDS_SCRIPT in response.text
    assert f">{STATEMENT}</textarea>" in response.text
    assert guest.calls == [] and guest.writes == []
    unsure = guest.client.post("/guest/home", data={"text": "Tell the council."}, headers=SAME_SITE).text
    assert "Is this a statement, or a question to ask?" in unsure and ">Read it as a statement</button>" in unsure
    assert 'id="home-unsure" class="home-unsure">' in unsure


def test_without_a_language_model_the_form_opens_empty_and_nothing_is_counted(guest, switch, monkeypatch):
    switch(llm_api_key=None)
    monkeypatch.setattr(guest.main.reading, "extract", lambda *args, **kwargs: None)
    body = api(guest.client, "/api/guest/extract", {"text": STATEMENT}).json()
    assert body == {"payload": {"found": False}, "message": guest.main.NOT_ANSWERING, "source": "manual"}
    assert api(guest.client, "/api/guest/ask", {"question": QUESTION}).json() == {"message": routes_ask.NO_SERVICE}
    assert guest_home.site_daily.used == 0


def test_a_guest_statement_too_long_or_empty_is_refused_before_the_language_model(guest):
    assert api(guest.client, "/api/guest/extract", {"text": "x" * 4001}).status_code == 413
    assert api(guest.client, "/api/guest/extract", {"text": "  "}).status_code == 422
    assert guest.calls == []


# On: every way to write stays shut.

@pytest.mark.parametrize("path, data", [
    ("/posts", {"text": STATEMENT}),
    ("/home", {"text": STATEMENT}),
    ("/home", {"text": STATEMENT, "kind": "statement"}),
    ("/ask", {"question": QUESTION}),
    ("/solutions/reform/stance", {"choice": "approve", "issue": "veto"}),
    ("/posts/p1/edit", {"text": "Changed."}),
    ("/posts/p1/delete", {}),
    ("/people", {"name": "New Person", "email": "new@example.org"}),
    ("/account/details", {"name": "Guest", "country": "US"}),
    ("/issues/veto/rename", {"new_name": "Renamed"}),
])
def test_every_write_route_still_sends_a_guest_to_sign_in(guest, path, data):
    response = guest.client.post(path, data=data, headers=SAME_SITE, follow_redirects=False)
    assert sends_to_sign_in(response), (path, response.status_code)
    assert guest.writes == [] and guest.calls == []


@pytest.mark.parametrize("path", ["/api/posts", "/api/preview", "/api/extract", "/api/ask", "/api/home/kind",
                                  "/api/check-evidence", "/api/follow-ups", "/api/posts/p1", "/api/posts/p1/preview"])
def test_the_members_page_script_addresses_still_refuse_a_guest(guest, path):
    card = {"text": STATEMENT, "question": QUESTION, "issues": [{"name": "Security Council veto"}],
            "url": "https://example.org/study", "about": "Security Council veto"}
    response = api(guest.client, path, card)
    assert response.status_code == 401 and response.json()["redirect"] == "/sign-in", path
    assert guest.writes == [] and guest.calls == []


@pytest.mark.parametrize("path", ["/api/guest/posts", "/api/guest/check-evidence", "/api/guest/follow-ups",
                                  "/api/guest/place", "/guest/posts"])
def test_there_is_no_guest_address_for_posting_or_for_reading_links(guest, path):
    card = {"text": STATEMENT, "issues": [{"name": "Security Council veto"}], "url": "https://example.org/study",
            "about": "Security Council veto"}
    assert api(guest.client, path, card).status_code == 404
    assert guest.writes == [] and guest.calls == []


@pytest.mark.parametrize("path", ["/feed", "/api/candidates", "/api/place", "/ask", "/ask/answers/" + "0f" * 16,
                                  "/my-posts", "/my-statements", "/account", "/people", "/changes",
                                  "/posts/p1/edit", "/?done=welcome&x=1"])
def test_the_members_own_pages_stay_closed_to_a_guest(guest, path):
    response = guest.client.get(path, follow_redirects=False)
    if path == "/?done=welcome&x=1":  # Home itself opens, as a guest's, with no notice meant for a member
        assert response.status_code == 200 and "You are signed in" not in response.text
    elif path.startswith("/api/"):
        assert response.status_code == 401 and response.json()["redirect"] == "/sign-in"
    else:
        assert sends_to_sign_in(response), (path, response.status_code)


def test_a_guest_address_refuses_a_call_from_another_site(guest):
    for path in GUEST_API:
        response = guest.client.post(path, json={"text": STATEMENT, "question": QUESTION},
                                     headers={"sec-fetch-site": "cross-site"})
        assert response.status_code == 403, path
    assert guest.calls == []


def test_a_signed_in_member_at_a_guest_address_is_served_as_a_guest(guest):
    """A page left open from before signing in: nothing is done in the member's name."""
    guest.sign_in()
    body = api(guest.client, "/api/guest/ask", {"question": QUESTION}).json()
    assert body["question_id"] is None and guest.calls[0] == ("digest", {"with_names": False})
    assert guest_home.site_daily.used == 1 and routes_ask.site_daily.used == 0


# On: the limits.

def test_a_visitor_gets_ten_uses_a_day_questions_and_statements_together(guest):
    for n in range(10):
        if n % 2:
            assert api(guest.client, "/api/guest/ask", {"question": QUESTION}).status_code == 200, n
        else:
            assert api(guest.client, "/api/guest/extract", {"text": STATEMENT}).status_code == 200, n
    line = guest_home.VISITOR_LIMIT.format(count=10, email="jkintree@gmail.com")
    refused = api(guest.client, "/api/guest/ask", {"question": QUESTION})
    assert refused.status_code == 429 and refused.json() == {"message": line}
    refused = api(guest.client, "/api/guest/extract", {"text": STATEMENT})
    assert refused.status_code == 429 and refused.json() == {"message": line}
    assert len(uses(guest)) == 10 and guest_home.site_daily.used == 10
    # Another visitor (another address) still has theirs, and the members' limits were never drawn on.
    other = api(guest.client, "/api/guest/ask", {"question": QUESTION}, **{"x-forwarded-for": "203.0.113.9, 10.0.0.1"})
    assert other.status_code == 200
    assert routes_ask.site_daily.used == 0 and guest.main.reading_limit.used == 0


def test_all_visitors_together_have_a_daily_limit(guest, switch):
    switch(guest_home_site_daily=3, guest_home_person_daily=2)
    for n in range(3):
        assert api(guest.client, "/api/guest/ask", {"question": QUESTION},
                   **{"x-forwarded-for": f"203.0.113.{n}"}).status_code == 200
    refused = api(guest.client, "/api/guest/ask", {"question": QUESTION}, **{"x-forwarded-for": "203.0.113.50"})
    assert refused.status_code == 429
    assert refused.json() == {"message": guest_home.SITE_LIMIT.format(email="jkintree@gmail.com")}
    # A use the site refused is not counted against the visitor.
    assert guest_home.visitor_limit.uses.get(guest_home.visitor_key_for("203.0.113.50")) is None
    assert len(uses(guest)) == 3
    # A member's asking is untouched by the guests' day being full.
    guest.sign_in()
    assert api(guest.client, "/api/extract", {"text": STATEMENT}).status_code == 200


def test_a_busy_minute_asks_a_guest_to_wait(guest, monkeypatch):
    monkeypatch.setattr(guest_home, "site_minute", MinuteBucket(capacity=1, period=3600.0))
    assert api(guest.client, "/api/guest/ask", {"question": QUESTION}).status_code == 200
    refused = api(guest.client, "/api/guest/extract", {"text": STATEMENT})
    assert refused.status_code == 429 and refused.json() == {"message": guest_home.BUSY}


def test_a_limit_of_none_lets_no_guest_use_the_language_model(guest, switch):
    switch(guest_home_site_daily=0)
    assert api(guest.client, "/api/guest/ask", {"question": QUESTION}).status_code == 429
    assert uses(guest) == []


def test_the_limit_shows_on_home_without_javascript(guest, switch):
    switch(guest_home_person_daily=0)
    response = guest.client.post("/guest/home", data={"text": QUESTION}, headers=SAME_SITE)
    assert response.status_code == 429
    assert "which is as far as a visit without an account goes." in response.text
    assert f">{QUESTION}</textarea>" in response.text


def test_the_log_line_holds_no_address(guest, caplog):
    with caplog.at_level("INFO", logger="oci"):
        api(guest.client, "/api/guest/ask", {"question": QUESTION}, **{"x-forwarded-for": "203.0.113.77"})
    lines = [json.loads(record.message) for record in caplog.records if '"guest_home"' in record.message]
    assert lines and lines[0]["use"] == "question" and lines[0]["status"] == "ok" and len(lines[0]["visitor"]) == 6
    assert "203.0.113.77" not in caplog.text and QUESTION not in caplog.text


# The copy and the docs.

def test_the_guests_copy_has_no_dashes_and_none_of_the_inner_words():
    banned = ("node", "edge", "graph", "cypher", "extraction", "entity", "—", "–", " - ")
    for line in (guest_home.SENTENCE, guest_home.SENTENCE_NO_ASK, guest_home.VISITOR_LIMIT, guest_home.SITE_LIMIT,
                 guest_home.BUSY, guest_home.NEEDS_SCRIPT, guest_home.GUEST_NAME):
        assert [word for word in banned if word in line.lower()] == [], line
