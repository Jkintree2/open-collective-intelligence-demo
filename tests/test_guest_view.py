"""Looking without an account (GUEST_VIEW_ENABLED, 15 December 2026). Off, a signed-out visitor is sent to sign in
from every page, as before. On (only with accounts), they may read the Issues list, an issue's page, a solution's and
a piece of evidence's page, About and the sign-in page, each with the guest band and noindex and with no member's
name; everything else still sends them to sign in, and nothing they post is taken. No database: the reads are stubbed."""

import json
from datetime import datetime, timezone

import pytest

from app import graph_item_pages
from app.config import DEFAULT_GUEST_CONTACT_EMAIL, load_settings
from app.guest import A_MEMBER
from app.routes_guest import ROBOTS
from test_phase3_switches import REQUIRED

SAME_SITE = {"sec-fetch-site": "same-origin"}
BAND = "You are looking around without an account."
NOINDEX = '<meta name="robots" content="noindex">'
WHEN = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
# Every name a member has in this record; none may reach a guest.
NAMES = ("Bob Writer", "Ada Tester", "Cy Prover", "Dee Submitter")
POSTS = [{"id": "p1", "text": "The veto blocks action.", "display_name": "Bob Writer", "anonymous": False,
          "seed": False, "created_at": WHEN},
         {"id": "p2", "text": "Reform the veto.", "display_name": None, "anonymous": True, "seed": False,
          "created_at": WHEN}]
STRUCTURE = {"p1": [{"post_id": "p1", "from_label": "Person", "from_key": "bob", "from_name": "Bob Writer",
                     "rel": "CLAIM", "to_label": "Issue", "to_key": "veto", "to_name": "Security Council veto",
                     "anonymous": False, "payload": None, "homes": []},
                    {"post_id": "p1", "from_label": "Person", "from_key": "bob", "from_name": "Bob Writer",
                     "rel": "APPROVE", "to_label": "Solution", "to_key": "reform", "to_name": "Reform the veto",
                     "anonymous": False, "payload": None, "homes": []}],
             "p2": [{"post_id": "p2", "from_label": "Person", "from_key": "anon", "from_name": None,
                     "rel": "PROPOSE", "to_label": "Solution", "to_key": "reform", "to_name": "Reform the veto",
                     "anonymous": True, "payload": None, "homes": []}]}
ISSUE = {"key": "veto", "name": "Security Council veto", "parent_key": None, "parent_name": None, "children": []}
ISSUE_ROW = {"key": "veto", "name": "Security Council veto", "seed": False, "parent_key": None, "parent_name": None,
             "claims": 3, "people": 2, "person_keys": ["bob", "ada"], "solutions": 1, "evidence": 1,
             "evidence_keys": ["study"], "last_activity": WHEN}
SOLUTION_ROW = {"key": "reform", "name": "Reform the veto", "proposers": 2, "approves": 3, "opposes": 1,
                "my_stance": None, "evidence": []}
SOLUTION_PAGE = {"key": "reform", "name": "Reform the veto", "proposers": 2,
                 "proposed_by": ["Cy Prover", "Anonymous"], "approves": 3, "opposes": 1, "my_stance": None,
                 "issues": [{"key": "veto", "name": "Security Council veto", "parent_key": None, "parent_name": None}],
                 "evidence": []}
EVIDENCE_ROW = {"key": "study", "name": "Veto study", "url": "https://example.org/study", "stance": "SUPPORTS",
                "submitted_by": ["Dee Submitter"], "created_at": WHEN}
EVIDENCE_PAGE = {"key": "study", "name": "Veto study", "url": "https://example.org/study",
                 "submitted_by": ["Dee Submitter", "Anonymous"], "personal": None, "answers_key": None,
                 "answers_name": None, "source_known": False, "source_type": None, "source_primary": None,
                 "source_published": None, "source_cites": None, "evidence": [],
                 "targets": [{"kind": "issue", "key": "veto", "name": "Security Council veto", "stance": "SUPPORTS",
                              "home_key": None, "home_name": None, "parent_key": None, "parent_name": None}]}
OPEN = ("/issues", "/issues/veto", "/solutions/reform", "/evidence/study")
# Pages a guest may not open: each still sends them to sign in.
CLOSED = ("/", "/ask", "/ask/answers/abc123", "/my-statements", "/my-posts", "/account", "/people", "/changes",
          "/feed", "/api/candidates", "/posts/p1/edit", "/posts/p1/delete", "/issues/veto/merge?other=x")


@pytest.fixture
def record(member_app, monkeypatch):
    """One issue with a named and an anonymous post, a solution and a piece of evidence, each read with names."""
    graph = member_app.main.graph
    monkeypatch.setattr(member_app.main, "relative_time", lambda then, now=None: "2 weeks ago")
    monkeypatch.setattr(graph, "list_issues", lambda: [dict(ISSUE_ROW)])
    monkeypatch.setattr(graph, "issue_header", lambda key: dict(ISSUE) if key == "veto" else None)
    monkeypatch.setattr(graph, "issue_claimants", lambda key: {"claims": 3, "people": 2,
                                                               "names": ["Bob Writer", "Ada Tester"]})
    monkeypatch.setattr(graph, "issue_solutions", lambda key, me=None, ranked=False: [dict(SOLUTION_ROW)])
    monkeypatch.setattr(graph, "issue_evidence", lambda key: [dict(EVIDENCE_ROW)])
    monkeypatch.setattr(graph, "issue_posts", lambda key, limit: [dict(post) for post in POSTS])
    monkeypatch.setattr(graph, "post_structure", lambda ids: json.loads(json.dumps(
        {key: rows for key, rows in STRUCTURE.items() if key in ids})))
    monkeypatch.setattr(graph_item_pages, "solution", lambda key, me=None: json.loads(json.dumps(SOLUTION_PAGE))
                        if key == "reform" else None)
    monkeypatch.setattr(graph_item_pages, "solution_posts", lambda key, limit=60: [dict(post) for post in POSTS])
    monkeypatch.setattr(graph_item_pages, "evidence", lambda key: json.loads(json.dumps(EVIDENCE_PAGE))
                        if key == "study" else None)
    monkeypatch.setattr(graph_item_pages, "evidence_posts", lambda key, limit=60: [dict(POSTS[0])])
    monkeypatch.setattr("app.graph_search.search_names", lambda query: [])
    monkeypatch.setattr("app.graph_search.search_posts", lambda query, **params: [dict(POSTS[0])])
    monkeypatch.setattr("app.graph_accounts.who_entered", lambda key: None)
    return member_app


@pytest.fixture
def guest_on(record, switch):
    switch(guest_view_enabled=True)
    return record


def sends_to_sign_in(response, path=None):
    location = response.headers.get("location", "")
    return response.status_code == 303 and location.startswith("/sign-in") and (path is None or path in location)


# The switch.

def test_the_switch_is_off_unless_set_and_never_on_without_accounts():
    assert load_settings(REQUIRED).guest_view_enabled is False
    assert load_settings({**REQUIRED, "GUEST_VIEW_ENABLED": "true"}).guest_view_enabled is False
    accounts = {**REQUIRED, "ACCOUNTS_ENABLED": "true", "SITE_URL": "https://x.example"}
    assert load_settings(accounts).guest_view_enabled is False
    for value, expected in (("true", True), ("1", True), ("yes", True), ("", False), ("no", False)):
        assert load_settings({**accounts, "GUEST_VIEW_ENABLED": value}).guest_view_enabled is expected, value


def test_the_address_in_the_band_has_a_default_and_can_be_changed():
    assert load_settings(REQUIRED).guest_contact_email == DEFAULT_GUEST_CONTACT_EMAIL == "jkintree@gmail.com"
    assert load_settings({**REQUIRED, "GUEST_CONTACT_EMAIL": " someone@example.org "}).guest_contact_email == \
        "someone@example.org"


# Off: as before.

@pytest.mark.parametrize("path", OPEN)
def test_off_every_reading_page_sends_a_visitor_to_sign_in(record, path):
    assert sends_to_sign_in(record.client.get(path, follow_redirects=False))


def test_off_no_robots_file_and_the_sign_in_page_as_before(record):
    assert record.client.get("/robots.txt").status_code == 404
    page = record.client.get("/sign-in").text
    assert NOINDEX not in page and BAND not in page and "Look around without an account" not in page


def test_on_but_passphrase_site_is_unchanged(record, switch):
    """Without accounts the setting never comes on, so the passphrase gate stays shut."""
    settings = switch(accounts_enabled=False, guest_view_enabled=False)
    assert settings.guest_view_enabled is False
    response = record.client.get("/issues", follow_redirects=False)
    assert response.status_code == 303 and response.headers["location"].startswith("/enter")


# On: what a guest reads.

@pytest.mark.parametrize("path", OPEN)
def test_on_a_guest_reads_the_open_pages_with_the_band_noindex_and_no_names(guest_on, path):
    response = guest_on.client.get(path, follow_redirects=False)
    page = response.text
    assert response.status_code == 200, (path, response.status_code)
    assert NOINDEX in page and BAND in page
    assert 'href="mailto:jkintree@gmail.com">jkintree@gmail.com</a> and ask to be entered.' in page
    assert f'<a href="/sign-in?next={path}">Sign in</a>' in page
    assert [name for name in NAMES if name in page] == []
    # No way to write, approve, oppose or ask from here.
    assert 'class="stance"' not in page and "write-issue" not in page and "stances.js" not in page
    assert "My account" not in page and "Enter a person" not in page
    # One address, a guest's copy and a member's: never cached (Fable's review, 15 December 2026).
    assert response.headers.get("cache-control") == "no-store"


def test_on_a_guest_reads_the_issue_with_its_counts(guest_on):
    page = guest_on.client.get("/issues/veto").text
    assert '<p class="claimed">Claimed by 2 people (3 claims)</p>' in page
    assert "proposed by 2 · approved by 3 · opposed by 1" in page
    assert '<a href="/solutions/reform">Reform the veto</a>' in page and "Veto study" in page
    assert "submitted by" not in page
    # The posts: a member's name reads "A member"; an anonymous post stays "Anonymous".
    assert f'<p class="byline">{A_MEMBER} · ' in page and '<p class="byline">Anonymous · ' in page
    assert f"<li>{A_MEMBER} claims Security Council veto</li>" in page
    assert f"<li>{A_MEMBER} approves Reform the veto</li>" in page
    assert "<li>Anonymous proposes solution Reform the veto</li>" in page


def test_on_a_guest_reads_the_solution_and_evidence_pages_with_counts_only(guest_on):
    solution = guest_on.client.get("/solutions/reform").text
    assert '<p class="claimed">Proposed by 2 people</p>' in solution
    assert "proposed by 2 · approved by 3 · opposed by 1" in solution
    evidence = guest_on.client.get("/evidence/study").text
    assert "Submitted by" not in evidence and "https://example.org/study" in evidence


def test_on_the_menu_has_issues_about_and_sign_in_only(guest_on, switch):
    switch(guest_view_enabled=True, ask_enabled=True, about_enabled=True)
    page = guest_on.client.get("/issues").text
    nav = page.split("<nav>", 1)[1].split("</nav>", 1)[0]
    assert nav == '<a href="/issues">Issues</a><a href="/about">About</a><a href="/sign-in?next=/issues">Sign in</a>'
    assert '<a class="site-name" href="/issues">' in page


def test_on_a_guest_gets_no_ask_box_and_no_kept_questions(guest_on, switch, monkeypatch):
    switch(guest_view_enabled=True, ask_enabled=True)
    monkeypatch.setattr("app.graph_questions.recent", lambda *args, **kwargs: pytest.fail("kept questions read"))
    for path in OPEN[1:]:
        page = guest_on.client.get(path).text
        assert 'class="ask"' not in page and "ask.js" not in page and "#ask-title" not in page, path


def test_on_search_on_the_issues_page_shows_no_names(guest_on):
    page = guest_on.client.get("/issues?q=veto").text
    assert "Results for veto" in page and "The veto blocks action." in page
    assert f'<p class="byline">{A_MEMBER} · ' in page and "Bob Writer" not in page


def test_on_about_and_sign_in_carry_noindex(guest_on, switch):
    switch(guest_view_enabled=True, about_enabled=True)
    about = guest_on.client.get("/about").text
    assert NOINDEX in about and BAND in about
    sign_in = guest_on.client.get("/sign-in").text
    assert NOINDEX in sign_in and BAND not in sign_in
    assert '<p><a href="/issues">Look around without an account</a></p>' in sign_in


def test_on_robots_file_keeps_search_engines_out(guest_on):
    response = guest_on.client.get("/robots.txt")
    assert response.status_code == 200 and response.text == ROBOTS == "User-agent: *\nDisallow: /\n"
    assert response.headers["content-type"].startswith("text/plain")


def test_on_head_requests_answer_like_get(guest_on):
    assert guest_on.client.head("/issues").status_code == 200
    assert sends_to_sign_in(guest_on.client.head("/", follow_redirects=False))


# On: what stays closed.

@pytest.mark.parametrize("path", CLOSED)
def test_on_closed_pages_still_send_a_guest_to_sign_in(guest_on, switch, path):
    switch(guest_view_enabled=True, ask_enabled=True, home_enabled="on")
    response = guest_on.client.get(path, follow_redirects=False)
    if path == "/api/candidates":
        assert response.status_code == 401 and response.json()["redirect"] == "/sign-in"
    else:
        assert sends_to_sign_in(response), (path, response.status_code)


def test_on_the_back_room_and_the_door_stay_shut(guest_on, switch):
    assert guest_on.client.get("/admin").status_code == 401
    assert guest_on.client.post("/mcp", json={}).status_code == 404  # DOOR_ENABLED unset
    switch(guest_view_enabled=True, door_enabled=True)
    assert guest_on.client.post("/mcp", json={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}).status_code == 401


@pytest.mark.parametrize("path, data", [
    ("/posts", {"text": "A guest's statement."}),
    ("/solutions/reform/stance", {"choice": "approve", "issue": "veto"}),
    ("/ask", {"question": "Why?", "issue": "veto"}),
    ("/home", {"text": "A guest's statement."}),
    ("/people", {"name": "New Person", "email": "new@example.org"}),
    ("/posts/p1/delete", {}),
    ("/issues/veto/rename", {"new_name": "Renamed"}),
    ("/account/details", {"name": "Guest", "country": "US"}),
])
def test_on_a_guest_cannot_post_approve_ask_or_change_anything(guest_on, switch, path, data):
    switch(guest_view_enabled=True, ask_enabled=True, home_enabled="on")
    response = guest_on.client.post(path, data=data, headers=SAME_SITE, follow_redirects=False)
    assert sends_to_sign_in(response), (path, response.status_code)
    assert guest_on.writes == []


@pytest.mark.parametrize("path", ["/api/posts", "/api/preview", "/api/extract", "/api/ask", "/api/home/kind"])
def test_on_a_guest_cannot_use_the_card_or_ask_from_a_page_script(guest_on, switch, path):
    switch(guest_view_enabled=True, ask_enabled=True, home_enabled="on")
    response = guest_on.client.post(path, json={"text": "A guest's statement.", "question": "Why?"},
                                    headers=SAME_SITE)
    assert response.status_code == 401 and response.json()["redirect"] == "/sign-in"
    assert guest_on.writes == []


# On: a member is a member.

def test_on_a_signed_in_member_sees_names_and_no_band(guest_on):
    guest_on.sign_in()
    page = guest_on.client.get("/issues/veto").text
    assert NOINDEX not in page and BAND not in page
    assert "Bob Writer, Ada Tester" in page and "submitted by Dee Submitter" in page
    assert 'class="stance"' in page and "My account" in page
    assert "Cy Prover" in guest_on.client.get("/solutions/reform").text


# The docs.

def test_the_switch_is_described_for_john_and_for_the_next_session():
    from test_docs import ROOT, section
    guide = section("docs/operators-guide.md", "Looking without an account")
    for words in ("`GUEST_VIEW_ENABLED`", "`ACCOUNTS_ENABLED`", "To switch it off", "A member", "noindex",
                  "`/robots.txt`", "`GUEST_CONTACT_EMAIL`", BAND, "Look around without an account"):
        assert words in guide, words
    assert "–" not in guide and "—" not in guide and " - " not in guide
    assert "GUEST_VIEW_ENABLED" in (ROOT / ".env.example").read_text(encoding="utf-8")
    assert "GUEST_VIEW_ENABLED" in section("CLAUDE.md", "Deploy")
    interface = (ROOT / "docs/planning/04_interface.md").read_text(encoding="utf-8")
    assert "## Looking without an account" in interface and BAND in interface


def test_on_a_guest_sees_no_place_under_a_post(guest_on, switch, monkeypatch):
    """Fable's review, 15 December 2026: with PLACES_ENABLED a post reads its place for members, never for a guest."""
    switch(guest_view_enabled=True, places_enabled=True)
    monkeypatch.setattr("app.graph_places.post_places", lambda ids: {i: {"country": "US", "area": "St. Louis"}
                                                                      for i in ids})
    assert "St. Louis" not in guest_on.client.get("/issues/veto").text
