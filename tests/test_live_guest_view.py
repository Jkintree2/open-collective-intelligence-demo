"""Looking without an account (GUEST_VIEW_ENABLED), on the fixture record (seed plus tests/fixtures/ask_record.json):
every page a guest may open answers through the members' own reads, and no member's name reaches it. Live: the
disposable Neo4j only."""

import importlib
from dataclasses import replace
from urllib.parse import quote

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from scripts.asks import load_fixture

pytestmark = pytest.mark.live

BAND = "You are looking around without an account."
NOINDEX = '<meta name="robots" content="noindex">'
NAMES = "MATCH (p:Person) WHERE p.name IS NOT NULL RETURN collect(DISTINCT p.name) AS names"
WORDS = """
CALL () { MATCH (post:Post) RETURN collect(post.text) AS texts }
CALL () { MATCH (n) WHERE n:Issue OR n:Solution OR n:Evidence RETURN collect(n.name) AS items }
RETURN texts + items AS words
"""
PAGES = """
CALL () { MATCH (i:Issue) RETURN collect('/issues/' + i.key) AS issues }
CALL () { MATCH (s:Solution) RETURN collect('/solutions/' + s.key) AS solutions }
CALL () { MATCH (e:Evidence) RETURN collect('/evidence/' + e.key) AS evidence }
RETURN issues + solutions + evidence AS paths
"""


@pytest.fixture
def guest_site(live_graph, monkeypatch):
    load_fixture()
    live_graph.driver().execute_query("CALL db.awaitIndexes(60)", database_=live_graph.database())
    settings = Settings("gate words", "member secret", "admin words", "neo4j://unused", "neo4j", "test",
                        app_env="local", accounts_enabled=True, site_url="https://record.example",
                        guest_view_enabled=True, ask_enabled=True, about_enabled=True, places_enabled=True)
    for target in ("app.config.get_settings", "app.auth.get_settings"):
        monkeypatch.setattr(target, lambda: settings)
    main = importlib.import_module("app.main")
    monkeypatch.setattr(main, "settings", settings)
    client = TestClient(main.app, raise_server_exceptions=False)  # no lifespan: live_graph holds the driver
    yield client, live_graph
    client.close()


def read(graph, statement, column):
    rows, _, _ = graph.driver().execute_query(statement, database_=graph.database())
    return rows[0][column]


def test_every_page_a_guest_may_open_answers_with_no_member_name(guest_site):
    client, graph = guest_site
    words = " ".join(read(graph, WORDS, "words"))
    # A name also written in a statement or an item's name may show as that text; every other name never does.
    names = [name for name in read(graph, NAMES, "names") if name not in words]
    assert len(names) >= 3
    about = client.get("/about")  # John's own text about the site, which names him; band and noindex only
    assert about.status_code == 200 and NOINDEX in about.text and BAND in about.text
    paths = ["/issues", "/issues?sort=recent", "/issues?q=carbon"] + \
        [quote(path, safe="/") for path in read(graph, PAGES, "paths")]
    assert len(paths) > 20
    for path in paths:
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 200, (path, response.status_code)
        page = response.text
        assert NOINDEX in page and BAND in page, path
        # The band names John on purpose, as the person to write to; the rest of the page names nobody.
        page = page.split('<aside class="guest-band"', 1)[0] + page.split("</aside>", 1)[1]
        assert [name for name in names if name in page] == [], path
        assert 'class="stance"' not in page and 'class="ask"' not in page, path


def test_a_guest_sees_a_member_in_place_of_a_writer(guest_site):
    client, _ = guest_site
    page = client.get("/issues/" + quote("global climate coordination")).text
    assert '<p class="byline">A member · ' in page
    assert "Claimed by " in page and "approved by " in page


def test_a_guest_writes_nothing(guest_site):
    client, graph = guest_site
    before = read(graph, "MATCH (n) RETURN count(n) AS n", "n")
    same = {"sec-fetch-site": "same-origin"}
    for path, data in (("/posts", {"text": "A guest was here."}), ("/ask", {"question": "Why?"}),
                       ("/solutions/" + quote("global carbon tax by referendum") + "/stance", {"choice": "approve"})):
        response = client.post(path, data=data, headers=same, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"].startswith("/sign-in"), path
    assert read(graph, "MATCH (n) RETURN count(n) AS n", "n") == before


def test_with_the_switch_off_a_visitor_is_sent_to_sign_in(guest_site, monkeypatch):
    client, _ = guest_site
    main = importlib.import_module("app.main")
    settings = replace(main.settings, guest_view_enabled=False)
    for target in ("app.config.get_settings", "app.auth.get_settings"):
        monkeypatch.setattr(target, lambda: settings)
    monkeypatch.setattr(main, "settings", settings)
    for path in ("/issues", "/issues/" + quote("global climate coordination")):
        response = client.get(path, follow_redirects=False)
        assert response.status_code == 303 and response.headers["location"].startswith("/sign-in"), path
