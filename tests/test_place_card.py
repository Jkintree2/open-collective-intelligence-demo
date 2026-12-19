"""Phase 3, W3b: a place on each post, from the card's Place row (03_schema.md and 04_interface.md, "A place
on each post", "A place on the card"). Posting and editing write it only with PLACES_ENABLED; unset, a place
in the request is ignored and an edit leaves the post's place as it is. No database."""

from datetime import datetime, timezone

import pytest

from app.backup import InvalidBackup, properties
from app.extract import Candidates, CardPayload
from app.payload import NO_PLACE, PlaceItem, place_needs_country, resolve_place

CARD = {"text": "The river floods every spring.", "issues": [{"name": "River flooding"}]}
NEEDS_COUNTRY = "Please choose the country for this town or area."


def test_a_place_is_a_code_an_area_kept_only_with_a_country_and_its_key():
    assert resolve_place(PlaceItem(country="US", area="  St. Louis ")) == {
        "place_country": "US", "place_area": "St. Louis", "place_area_key": "st louis"}
    # A name or an alias is read as its code, as places.country_code() reads an account's country.
    assert resolve_place(PlaceItem(country="Germany"))["place_country"] == "DE"
    assert resolve_place(PlaceItem(country="usa", area=""))["place_area"] is None
    assert len(resolve_place(PlaceItem(country="DE", area="x" * 120))["place_area"]) == 80
    # "Not about one place", an unknown country, or no row: no place at all, the town included.
    for item in (PlaceItem(), PlaceItem(country="", area="Springfield"), PlaceItem(country="Atlantis"), None):
        assert resolve_place(item) == NO_PLACE
    # A town with no key of its own is kept as typed, with no key.
    assert resolve_place(PlaceItem(country="FR", area="Y")) == {"place_country": "FR", "place_area": "Y",
                                                                 "place_area_key": None}


def test_a_town_with_no_country_needs_one():
    assert place_needs_country(PlaceItem(area="Springfield"))
    assert place_needs_country(PlaceItem(country="Atlantis", area="Springfield"))
    assert not place_needs_country(PlaceItem(country="US", area="Springfield"))
    assert not place_needs_country(PlaceItem(country=None, area="  "))
    assert not place_needs_country(None)
    # Junk from a hand made request is read as text or nothing, never an error.
    assert PlaceItem.model_validate({"country": 5, "area": ["x"]}) == PlaceItem()


@pytest.fixture
def places_on(member_app, switch, monkeypatch):
    monkeypatch.setattr(member_app.main.graph, "candidates", Candidates.empty)
    member_app.sign_in()
    switch(places_enabled=True)
    return member_app


def test_the_place_list_without_the_accounts_country(places_on):
    # John, 9 November 2026: a new post starts at "Not about one place", so the account's country is not sent.
    places_on.accounts["acct:ada"]["country"] = "U.S.A."
    answer = places_on.client.get("/api/place").json()
    assert answer["not_one_place"] == "Not about one place"
    assert answer["choices"][0] == ["AF", "Afghanistan"] and ["US", "United States"] in answer["choices"]
    assert "country" not in answer


def test_the_place_list_is_not_there_with_the_switch_off(member_app):
    member_app.sign_in()
    assert member_app.client.get("/api/place").status_code == 404


def test_posting_writes_the_place_from_the_card(places_on):
    result = places_on.client.post("/api/posts", json={**CARD, "place": {"country": "US", "area": "St. Louis"}})
    assert result.status_code == 201
    assert places_on.writes[0][1]["place"] == {"place_country": "US", "place_area": "St. Louis",
                                               "place_area_key": "st louis"}


def test_not_about_one_place_and_no_row_write_no_place(places_on, monkeypatch):
    from app.auth import PostSpacing
    for body in ({**CARD, "place": {"country": None, "area": None}}, CARD):
        monkeypatch.setattr(places_on.main, "post_spacing", PostSpacing())
        assert places_on.client.post("/api/posts", json=body).status_code == 201
    assert places_on.writes[0][1]["place"] == NO_PLACE
    assert places_on.writes[1][1]["place"] is None


def test_a_statement_made_from_the_lines_leaves_the_place_out(places_on):
    """The list under the card ends with the place (John, 2 November 2026), but the place shows under the
    post, so a statement written from the lines when the box is empty does not repeat it."""
    body = {**CARD, "text": "", "place": {"country": "US", "area": "St. Louis"}}
    lines = places_on.client.post("/api/preview", json=body).json()["sentences"]
    assert lines == ["Ada Tester claims River flooding", "Place: St. Louis, United States"]
    assert places_on.client.post("/api/posts", json=body).status_code == 201
    assert places_on.writes[0][0][4] == "Ada Tester claims River flooding."


def test_a_town_with_no_country_holds_the_post_back(places_on):
    body = {**CARD, "place": {"country": None, "area": "Springfield"}}
    preview = places_on.client.post("/api/preview", json=body).json()
    assert preview["valid"] is False and preview["dropped"] == []
    result = places_on.client.post("/api/posts", json=body)
    assert result.status_code == 422 and result.json() == {"message": NEEDS_COUNTRY}
    assert places_on.writes == []
    assert places_on.client.post("/api/preview", json={**body, "place": {"country": "US", "area": "Springfield"}}
                                 ).json()["valid"] is True


def test_with_the_switch_off_a_place_in_the_request_is_ignored(member_app, monkeypatch):
    monkeypatch.setattr(member_app.main.graph, "candidates", Candidates.empty)
    member_app.sign_in()
    body = {**CARD, "place": {"country": None, "area": "Springfield"}}
    assert member_app.client.post("/api/preview", json=body).json()["valid"] is True
    assert member_app.client.post("/api/posts", json=body).status_code == 201
    assert member_app.writes[0][1]["place"] is None


def test_the_write_page_loads_the_place_row_only_with_the_switch(member_app, switch):
    member_app.sign_in()
    assert "place.js" not in member_app.client.get("/").text
    switch(places_enabled=True)
    assert '<script src="/static/place.js?v=' in member_app.client.get("/").text


# Editing: the post's own place on the edit page (Q24), the edited place saved, kept when the switch is off.
NOW = datetime(2026, 10, 1, tzinfo=timezone.utc)
MINE = {"id": "mine-1", "text": "My statement", "anonymous": False, "created_at": NOW, "mine": True,
        "payload": '{"issues": [{"key": "flooding", "name": "Flooding"}], "solutions": [], "evidence": []}',
        "place_country": "DE", "place_area": "Hamburg"}
ROWS = [{"rel": "CLAIM", "from_label": "Person", "from_key": None, "from_name": "Ada Tester",
         "to_label": "Issue", "to_key": "flooding", "to_name": "Flooding", "home_key": None}]


@pytest.fixture
def editing(member_app, switch, monkeypatch):
    monkeypatch.setattr("app.graph_own_posts.post_owner", lambda me, pid: dict(MINE) if pid == "mine-1" else None)
    g = member_app.main.graph
    monkeypatch.setattr(g, "candidates", Candidates.empty)
    monkeypatch.setattr(g, "post_structure", lambda ids: {"mine-1": ROWS} if ids == ["mine-1"] else {})
    monkeypatch.setattr(g, "issue_header", lambda key: {"key": "flooding", "name": "Flooding", "parent_key": None,
                                                         "parent_name": None, "children": []} if key == "flooding" else None)
    saved = []
    monkeypatch.setattr("app.graph_own_posts.edit_own_post", lambda me, pid, payload, **kw: not saved.append(kw))
    member_app.sign_in()
    member_app.saved, member_app.switch = saved, switch
    return member_app


def _edit_data(page: str) -> dict:
    import json
    start = page.index('<script id="edit-post" type="application/json">') + len('<script id="edit-post" type="application/json">')
    return json.loads(page[start:page.index("</script>", start)])


def test_the_edit_page_carries_the_posts_place_only_with_the_switch(editing):
    assert "place" not in _edit_data(editing.client.get("/posts/mine-1/edit").text)
    editing.switch(places_enabled=True)
    assert _edit_data(editing.client.get("/posts/mine-1/edit").text)["place"] == {"country": "DE", "area": "Hamburg"}


def test_saving_an_edit_writes_the_place_from_the_card(editing):
    editing.switch(places_enabled=True)
    body = {"text": "Flooding again", "issues": [{"name": "Flooding"}], "place": {"country": "DE", "area": "Bremen"}}
    assert editing.client.post("/api/posts/mine-1", json=body).status_code == 200
    assert editing.saved[0]["place"] == {"place_country": "DE", "place_area": "Bremen", "place_area_key": "bremen"}
    # A card with no Place row, or a save without JavaScript, keeps the post's place.
    assert editing.client.post("/api/posts/mine-1", json={**body, "place": None}).status_code == 200
    editing.client.post("/posts/mine-1/edit", data={"text": "Flooding again, typo fixed"})
    assert [kw["place"] for kw in editing.saved[1:]] == [None, None]
    refused = editing.client.post("/api/posts/mine-1", json={**body, "place": {"country": "", "area": "Bremen"}})
    assert refused.status_code == 422 and refused.json() == {"message": NEEDS_COUNTRY}
    assert editing.client.post("/api/posts/mine-1/preview", json={**body, "place": {"area": "Bremen"}}
                               ).json()["valid"] is False
    assert len(editing.saved) == 3


def test_the_edit_list_shows_the_place_saving_leaves_and_its_statement_leaves_it_out(editing):
    editing.switch(places_enabled=True)
    body = {"text": "", "issues": [{"name": "Flooding"}], "place": {"country": "DE", "area": "Bremen"}}
    lines = ["Ada Tester claims Flooding", "Place: Bremen, Germany"]
    assert editing.client.post("/api/posts/mine-1/preview", json=body).json()["sentences"] == lines
    assert editing.client.post("/api/posts/mine-1", json=body).status_code == 200
    assert editing.saved[0]["text"] == "Ada Tester claims Flooding."
    # A card whose Place row never loaded keeps the post's place on saving, so the list shows that one.
    assert editing.client.post("/api/posts/mine-1/preview", json={**body, "place": None}).json()["sentences"] == [
        lines[0], "Place: Hamburg, Germany"]
    # With the switch off there is no place to show.
    editing.switch(places_enabled=False)
    assert editing.client.post("/api/posts/mine-1/preview", json={**body, "place": None}).json()["sentences"] == lines[:1]


def test_with_the_switch_off_an_edit_keeps_the_place(editing):
    body = {"text": "Flooding again", "issues": [{"name": "Flooding"}], "place": {"country": None, "area": None}}
    assert editing.client.post("/api/posts/mine-1", json=body).status_code == 200
    assert editing.saved[0]["place"] is None


def test_a_copy_checks_the_place_properties():
    assert properties({"place_country": "US", "place_area": "St. Louis", "place_area_key": "st louis"})
    for bad in ({"place_country": "us"}, {"place_country": "USA"}, {"place_country": 1},
                {"place_area": "x" * 81}, {"place_area": ["x"]}, {"place_area_key": 5}):
        with pytest.raises(InvalidBackup):
            properties(bad)


def test_the_place_indexes_are_made_only_with_the_switch(monkeypatch):
    """Startup runs the schema statements; with PLACES_ENABLED unset the two place indexes are not among them."""
    import asyncio
    import importlib
    from types import SimpleNamespace

    from app import graph
    ran = []
    monkeypatch.setattr(graph, "driver", lambda: SimpleNamespace(execute_query=lambda q, **kw: ran.append(q)))
    monkeypatch.setattr(graph, "database", lambda: "neo4j")
    graph.ensure_constraints()
    assert ran == list(graph.CONSTRAINTS) and not any("place" in statement for statement in ran)
    ran.clear()
    graph.ensure_constraints(places=True)
    assert ran == list(graph.CONSTRAINTS + graph.PLACE_INDEXES)

    # The app's startup passes the switch.
    from dataclasses import replace
    main = importlib.import_module("app.main")
    asked = []
    monkeypatch.setattr(graph, "open_driver", lambda settings: None)
    monkeypatch.setattr(graph, "close_driver", lambda: None)
    monkeypatch.setattr(graph, "ensure_constraints", lambda places=False, asking=False: asked.append(places))

    async def start(enabled):
        monkeypatch.setattr(main, "settings", replace(main.settings, places_enabled=enabled))
        async with main.lifespan(main.app):
            pass
    asyncio.run(start(False)); asyncio.run(start(True))
    assert asked == [False, True]


# John, 28 October: the questions' key and index, like the places', are made only with their switch.
def test_the_question_indexes_are_made_only_with_the_ask_switch(monkeypatch):
    import asyncio
    import importlib
    from types import SimpleNamespace

    from app import graph
    ran = []
    monkeypatch.setattr(graph, "driver", lambda: SimpleNamespace(execute_query=lambda q, **kw: ran.append(q)))
    monkeypatch.setattr(graph, "database", lambda: "neo4j")
    graph.ensure_constraints()
    assert not any("Question" in statement for statement in ran)
    ran.clear()
    graph.ensure_constraints(asking=True)
    assert ran == list(graph.CONSTRAINTS + graph.QUESTION_INDEXES)

    from dataclasses import replace
    main = importlib.import_module("app.main")
    asked = []
    monkeypatch.setattr(graph, "open_driver", lambda settings: None)
    monkeypatch.setattr(graph, "close_driver", lambda: None)
    monkeypatch.setattr(graph, "ensure_constraints", lambda places=False, asking=False: asked.append(asking))

    async def start(enabled):
        monkeypatch.setattr(main, "settings", replace(main.settings, ask_enabled=enabled))
        async with main.lifespan(main.app):
            pass
    asyncio.run(start(False)); asyncio.run(start(True))
    assert asked == [False, True]


# The Place row filled in for the writer (John, 19 December 2026, "Location"), phase A: the place earlier statements
# on the same issue agree on (Q72 and places.agreed_place), offered through GET /api/place/suggest.
def _rows(country, area=None, n=1):
    return [{"country": country, "area": area, "area_key": area and area.lower().replace(".", ""),
             "created_at": NOW} for _ in range(n)]


@pytest.fixture
def prefill_on(places_on, switch, monkeypatch):
    issues = {"blu city condominiums": _rows("US", "St. Louis", 3), "st louis transit": _rows("US", "St. Louis", 2),
              "hamburg harbour": _rows("DE", "Hamburg", 2), "climate change": _rows("US", "Austin") + _rows(None, n=19),
              "missouri roads": _rows("US", "Kansas City") + _rows("US")}
    asked = []
    monkeypatch.setattr("app.graph_places.issue_post_places", lambda key: asked.append(key) or issues.get(key, []))
    switch(places_enabled=True, place_prefill_enabled=True)
    places_on.asked = asked
    return places_on


def suggest(app, query):
    return app.client.get("/api/place/suggest?" + query)


def test_the_place_list_says_which_fillings_are_on_only_when_they_are(places_on, switch):
    # Switched off, the list's answer is as it was before, byte for byte.
    assert set(places_on.client.get("/api/place").json()) == {"not_one_place", "choices"}
    switch(places_enabled=True, place_prefill_enabled=True)
    answer = places_on.client.get("/api/place").json()
    assert answer["prefill"] is True and "reading" not in answer
    switch(places_enabled=True, place_prefill_enabled=False, place_reading_enabled=True)
    answer = places_on.client.get("/api/place").json()
    assert answer["reading"] is True and "prefill" not in answer


def test_the_suggestion_is_not_there_with_the_switch_off(places_on):
    assert suggest(places_on, "issue=Blu+City+Condominiums").status_code == 404


def test_one_issue_with_an_agreed_place_gives_it(prefill_on):
    assert suggest(prefill_on, "issue=Blu+City+Condominiums").json() == {
        "place": {"country": "US", "area": "St. Louis"}, "source": "issue"}
    assert prefill_on.asked == ["blu city condominiums"]


def test_an_unknown_or_empty_issue_or_one_place_among_many_gives_nothing(prefill_on):
    for query in ("issue=No+such+issue", "issue=", "", "issue=Climate+change", "issue=%20%20"):
        assert suggest(prefill_on, query).json() == {"place": None, "source": None}, query


def test_two_issues_must_agree(prefill_on):
    # Two issues placed in different places: nothing from issues.
    assert suggest(prefill_on, "issue=Blu+City+Condominiums&issue=Hamburg+harbour").json() == {
        "place": None, "source": None}
    # One with no place leaves the other's.
    assert suggest(prefill_on, "issue=Climate+change&issue=Hamburg+harbour").json() == {
        "place": {"country": "DE", "area": "Hamburg"}, "source": "issue"}
    # Two that agree, written two ways.
    assert suggest(prefill_on, "issue=Blu+City+Condominiums&issue=St+Louis+transit").json()["place"] == {
        "country": "US", "area": "St. Louis"}
    # The same country but not the same town is not the same place: nothing.
    assert suggest(prefill_on, "issue=Blu+City+Condominiums&issue=Missouri+roads").json()["place"] is None


def test_at_most_three_issues_are_read_each_cut_to_300_characters(prefill_on):
    query = "&".join(["issue=Climate+change"] * 3 + ["issue=Hamburg+harbour"])
    assert suggest(prefill_on, query).json() == {"place": None, "source": None}
    assert prefill_on.asked == ["climate change"]
    prefill_on.asked.clear()
    suggest(prefill_on, "issue=" + "a" * 400)
    assert prefill_on.asked == ["a" * 300]


def test_a_signed_out_request_is_refused_as_the_place_list_is(prefill_on):
    prefill_on.client.cookies.clear()
    refused, listed = suggest(prefill_on, "issue=Blu+City+Condominiums"), prefill_on.client.get("/api/place")
    assert refused.status_code == listed.status_code != 200
    assert prefill_on.asked == []


# Phase B: the reading's place, offered to the form as payload.place_suggested (PLACE_READING_ENABLED).
@pytest.fixture
def reading_on(places_on, switch, monkeypatch):
    import json
    from app.extract import Extraction, PlaceItem as Item
    replies = {}

    def extract(text, name, candidates, settings, **kwargs):
        reply = replies["reply"]
        payload = CardPayload.model_validate({k: v for k, v in reply.items() if k != "place"})
        result = Extraction(payload, json.dumps(reply), "reader", 5)
        result.place = places_on.main.reading.reading_place(json.dumps(reply)) if settings.place_reading_enabled else None
        replies["place_flag"] = kwargs.get("place")
        return result
    monkeypatch.setattr(places_on.main.reading, "extract", extract)
    places_on.replies = replies
    places_on.read = lambda reply: (replies.__setitem__("reply", reply),
                                    places_on.client.post("/api/extract", json={"text": "Hail in Austin"}).json())[1]
    places_on.Item = Item
    return places_on


FOUND = {"found": True, "language_ok": True, "issues": [{"name": "Hail storms"}], "solutions": [], "evidence": []}


def test_with_the_switch_off_the_reading_suggests_no_place(reading_on):
    body = reading_on.read({**FOUND, "place": {"country": "United States", "area": "Austin"}})
    assert "place_suggested" not in body["payload"] and "place_suggested" not in body


def test_with_the_switch_on_the_reading_suggests_the_place(reading_on, switch):
    switch(places_enabled=True, place_reading_enabled=True)
    body = reading_on.read({**FOUND, "place": {"country": "United States", "area": "Austin"}})
    assert body["payload"]["place_suggested"] == {"country": "US", "area": "Austin"}
    assert reading_on.read({**FOUND, "place": {"country": "Germany", "area": None}})["payload"]["place_suggested"] == {
        "country": "DE", "area": None}
    long = reading_on.read({**FOUND, "place": {"country": "US", "area": "x" * 2000}})["payload"]["place_suggested"]
    assert long["country"] == "US" and len(long["area"]) == 80


@pytest.mark.parametrize("place", [None, "United States", 5, ["US"], {"area": "Springfield"}, {"country": "Atlantis"},
                                   {"country": 7, "area": "Austin"}])
def test_a_place_that_is_not_one_suggests_nothing(reading_on, switch, place):
    switch(places_enabled=True, place_reading_enabled=True)
    body = reading_on.read({**FOUND, "place": place})
    assert "place_suggested" not in body["payload"]


def test_a_reading_that_found_nothing_suggests_no_place(reading_on, switch):
    switch(places_enabled=True, place_reading_enabled=True)
    nothing = {"found": False, "language_ok": True, "issues": [], "solutions": [], "evidence": [],
               "place": {"country": "US"}}
    assert "place_suggested" not in reading_on.read(nothing)["payload"]
    assert "place_suggested" not in reading_on.read({**nothing, "language_ok": False})["payload"]


# Phase C: the place earlier statements about a piece of evidence agree on (Q73). Evidence beats issues.
@pytest.fixture
def evidence_on(prefill_on, monkeypatch):
    evidence = {"hail storm in wichita": _rows("US", "Wichita", 3), "crop records": _rows(None, n=2),
                "flood gauge": _rows("DE", "Hamburg", 2), "storm photos": _rows("US", "Wichita", 1)}
    asked = []
    monkeypatch.setattr("app.graph_places.evidence_post_places", lambda key: asked.append(key) or evidence.get(key, []))
    known = Candidates(evidence={"hail storm in wichita": "Hail storm in Wichita", "crop records": "Crop records",
                                 "flood gauge": "Flood gauge", "storm photos": "Storm photos"},
                       evidence_links={"example.org/hail": "hail storm in wichita"})
    monkeypatch.setattr(prefill_on.main.graph, "candidates", lambda: known)
    prefill_on.evidence_asked = asked
    return prefill_on


def test_evidence_that_agrees_beats_an_issue_that_agrees_elsewhere(evidence_on):
    assert suggest(evidence_on, "issue=Blu+City+Condominiums&evidence=Hail+storm+in+Wichita").json() == {
        "place": {"country": "US", "area": "Wichita"}, "source": "evidence"}
    # Evidence with no agreed place leaves the issue's.
    assert suggest(evidence_on, "issue=Blu+City+Condominiums&evidence=Crop+records").json() == {
        "place": {"country": "US", "area": "St. Louis"}, "source": "issue"}
    # Two pieces of evidence must agree as issues must.
    assert suggest(evidence_on, "issue=Blu+City+Condominiums&evidence=Hail+storm+in+Wichita&evidence=Flood+gauge"
                   ).json() == {"place": {"country": "US", "area": "St. Louis"}, "source": "issue"}
    assert suggest(evidence_on, "evidence=Hail+storm+in+Wichita&evidence=Storm+photos").json()["source"] == "evidence"


def test_new_evidence_is_ignored_and_a_known_link_finds_its_evidence(evidence_on):
    assert suggest(evidence_on, "evidence=A+new+report").json() == {"place": None, "source": None}
    assert evidence_on.evidence_asked == []
    # The link already in the database finds its evidence whatever name was typed.
    assert suggest(evidence_on, "evidence=Some+other+name&link=https%3A%2F%2Fwww.example.org%2Fhail%2F").json() == {
        "place": {"country": "US", "area": "Wichita"}, "source": "evidence"}
    assert evidence_on.evidence_asked == ["hail storm in wichita"]
    assert suggest(evidence_on, "link=https%3A%2F%2Fexample.org%2Fnew").json() == {"place": None, "source": None}


def test_at_most_five_evidence_names_and_five_links_are_read(evidence_on):
    query = "&".join(["evidence=Crop+records"] * 5 + ["evidence=Hail+storm+in+Wichita"])
    assert suggest(evidence_on, query).json() == {"place": None, "source": None}
    query = "&".join(["link=https%3A%2F%2Fexample.org%2Fnew"] * 5 + ["link=https%3A%2F%2Fexample.org%2Fhail"])
    assert suggest(evidence_on, query).json() == {"place": None, "source": None}
    assert "hail storm in wichita" not in evidence_on.evidence_asked


def test_no_evidence_asked_reads_no_names(prefill_on, monkeypatch):
    monkeypatch.setattr(prefill_on.main.graph, "candidates", lambda: pytest.fail("no evidence, no names read"))
    assert suggest(prefill_on, "issue=Blu+City+Condominiums").json()["source"] == "issue"
