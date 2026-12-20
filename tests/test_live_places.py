"""Phase 3, places in the record (W4), on the disposable Neo4j: Q43 (issues near a place, the prefill) and Q44
(places of a page of posts). Posts are written through the write path; their place properties are set
straight onto them, as W3b's card will write them."""

import importlib
from datetime import datetime, timedelta, timezone

import pytest

from app import graph_places, places
from app.config import Settings
from app.extract import CardPayload, resolve_payload

pytestmark = pytest.mark.live
NOW = datetime(2026, 10, 8, 12, 0, tzinfo=timezone.utc)
SET_PLACE = """
MATCH (post:Post {id: $id})
SET post.place_country = $country, post.place_area = $area, post.place_area_key = $area_key
"""


def post(graph, person, text, *, minutes=0, anonymous=False, country=None, area=None, **fields):
    name = None if anonymous else person.split(":")[1].capitalize()
    card = resolve_payload(CardPayload.model_validate(fields), graph.candidates())
    post_id = graph.merge_post(person, name, anonymous, name, text, card, created_at=NOW + timedelta(minutes=minutes))
    if country:
        area = places.clean_area(area)
        graph.driver().execute_query(SET_PLACE, id=post_id, country=country, area=area, area_key=places.area_key(area),
                                     database_=graph.database())
    return post_id


def part_of(graph, post_id, child, parent):
    """The PART_OF an older post wrote: a post writes none since 2 November 2026, but a record may still hold one."""
    graph.driver().execute_query(graph.MERGE_PART_OF, issue_key=child, parent_key=parent, post_id=post_id, now=NOW,
                                 database_=graph.database())


def test_places_of_a_page_of_posts(live_graph):
    town = post(live_graph, "acct:ada", "Rents rose", country="US", area="St. Louis", issues=[{"name": "Rent"}])
    land = post(live_graph, "acct:bob", "The veto", country="DE", issues=[{"name": "Veto"}])
    none = post(live_graph, "acct:cy", "Floods", issues=[{"name": "Flooding"}])
    found = graph_places.post_places([town, land, none, "no such post"])
    assert found == {town: {"id": town, "country": "US", "area": "St. Louis"},
                     land: {"id": land, "country": "DE", "area": None}}
    assert places.place_text(found[town]["country"], found[town]["area"]) == "St. Louis, United States"
    assert graph_places.post_places([]) == {}


def test_near_by_area_matches_the_key_and_by_country_every_area(live_graph):
    post(live_graph, "acct:ada", "Rents rose", country="US", area="St. Louis", issues=[{"name": "Rent"}])
    post(live_graph, "acct:bob", "Lead pipes", country="US", area="st louis", issues=[{"name": "Lead pipes"}])
    post(live_graph, "acct:cy", "Heat waves", country="US", area="Phoenix", issues=[{"name": "Heat"}])
    post(live_graph, "acct:di", "Bus fares", country="US", issues=[{"name": "Bus fares"}])
    post(live_graph, "acct:ed", "The veto", country="DE", area="St. Louis", issues=[{"name": "Veto"}])
    post(live_graph, "acct:fay", "Rent again", issues=[{"name": "Flooding"}])
    assert graph_places.issues_near("US", "st louis") == {"rent", "lead pipes"}
    assert graph_places.issues_near("US", None) == {"rent", "lead pipes", "heat", "bus fares"}
    assert graph_places.issues_near("DE", None) == {"veto"}
    assert graph_places.issues_near("FR", None) == set()
    assert graph_places.issues_near("US", "springfield") == set()


def test_a_stance_on_a_solution_makes_its_issue_near(live_graph):
    post(live_graph, "acct:ada", "Seawalls for floods", issues=[{"name": "Flooding"}],
         solutions=[{"name": "Seawalls", "for_issue": "Flooding"}])
    bob = post(live_graph, "acct:bob", "I back seawalls", country="NL", area="Rotterdam",
               solutions=[{"name": "Seawalls", "for_issue": "Flooding", "stance": "approve"}])
    touching = live_graph.driver().execute_query(
        "MATCH (:Issue)-[r]-() WHERE r.post_id = $id RETURN count(r) AS n", id=bob,
        database_=live_graph.database()).records[0]["n"]
    stance = live_graph.driver().execute_query(
        "MATCH (:Person)-[r:APPROVE]->(:Solution {key: 'seawalls'}) WHERE r.post_id = $id RETURN count(r) AS n",
        id=bob, database_=live_graph.database()).records[0]["n"]
    assert touching == 0 and stance == 1   # only the stance carries Bob's post
    assert graph_places.issues_near("NL", "rotterdam") == {"flooding"}


def test_a_near_sub_issue_shows_under_its_parent_with_whole_counts(live_graph, monkeypatch):
    # app.main reads its settings on import; these are never used to open anything.
    monkeypatch.setattr("app.config.get_settings", lambda: Settings("unused", "unused", "unused", "neo4j://x", "neo4j", "x"))
    main = importlib.import_module("app.main")
    post(live_graph, "acct:ada", "Floods", issues=[{"name": "Flooding"}])
    part_of(live_graph, post(live_graph, "acct:bob", "Coastal floods", issues=[{"name": "Coastal floods"}]),
            "coastal floods", "flooding")
    part_of(live_graph, post(live_graph, "acct:cy", "Berlin floods", country="DE", area="Berlin",
                             issues=[{"name": "Floods in Berlin"}]), "floods in berlin", "flooding")
    post(live_graph, "acct:di", "Rent", issues=[{"name": "Rent"}])
    keys = graph_places.issues_near("DE", "berlin")
    assert "floods in berlin" in keys and "rent" not in keys and "coastal floods" not in keys
    full = live_graph.group_issues(live_graph.list_issues(), "people")
    near = main._only_near(full, keys)
    assert [(i["name"], [c["name"] for c in i["children"]]) for i in near] == [("Flooding", ["Floods in Berlin"])]
    flooding = next(i for i in full if i["key"] == "flooding")
    assert (near[0]["people"], near[0]["claims"]) == (flooding["people"], flooding["claims"]) == (3, 3)


def test_the_prefill_is_the_members_newest_placed_post(live_graph):
    assert graph_places.last_place("acct:ada") is None
    post(live_graph, "acct:ada", "Rents rose", minutes=1, country="US", area="St. Louis", issues=[{"name": "Rent"}])
    post(live_graph, "acct:ada", "Quietly", minutes=2, anonymous=True, country="DE", area="Berlin",
         issues=[{"name": "Veto"}])
    post(live_graph, "acct:ada", "No place", minutes=3, issues=[{"name": "Heat"}])
    post(live_graph, "acct:bob", "Elsewhere", minutes=4, country="FR", issues=[{"name": "Heat"}])
    # The anonymous post counts: it is Ada's own place, shown only to her.
    assert graph_places.last_place("acct:ada") == {"country": "DE", "area": "Berlin"}
    assert graph_places.last_place("acct:bob") == {"country": "FR", "area": None}
    assert graph_places.last_place("acct:nobody") is None


# The first Q43 (26 October): every issue against every collected post id. Kept as the reference the
# post-first Q43 must agree with.
FIRST_Q43 = """
MATCH (post:Post)
WHERE post.place_country = $country
  AND ($area_key IS NULL OR post.place_area_key = $area_key)
WITH collect(post.id) AS ids
MATCH (i:Issue)
WHERE EXISTS { MATCH (i)-[r]-() WHERE r.post_id IN ids }
   OR EXISTS { MATCH (i)-[:HAVE_PROPOSED]->(:Solution)<-[r:APPROVE|OPPOSE]-(:Person)
               WHERE r.post_id IN ids OR r.last_post_id IN ids }
RETURN i.key AS key
"""


def test_post_first_q43_finds_what_the_first_one_found(live_graph):
    from app.graph_runtime import _read
    post(live_graph, "acct:ada", "Floods and rent", issues=[{"name": "Flooding"}, {"name": "Rent"}],
         solutions=[{"name": "Seawalls", "for_issue": "Flooding"}])
    part_of(live_graph, post(live_graph, "acct:bob", "Berlin floods", country="DE", area="Berlin",
                             issues=[{"name": "Floods in Berlin"}]), "floods in berlin", "flooding")
    # A proposal only, for an issue the post does not claim.
    post(live_graph, "acct:cy", "Rent caps", country="DE", area="Berlin",
         solutions=[{"name": "Rent caps", "for_issue": "Rent"}])
    # Evidence only, about an issue the post does not claim.
    ev = post(live_graph, "acct:di", "A report", country="DE", area="Hamburg",
              evidence=[{"name": "Flood report", "about": "Flooding", "stance": "supports"}])
    # A stance by an unplaced post, then taken again by a placed one (last_post_id).
    post(live_graph, "acct:ed", "Seawalls yes", solutions=[{"name": "Seawalls", "for_issue": "Flooding", "stance": "approve"}])
    post(live_graph, "acct:ed", "Seawalls still", country="DE", area="Munich", minutes=5,
         solutions=[{"name": "Seawalls", "for_issue": "Flooding", "stance": "approve"}])
    post(live_graph, "acct:fay", "Heat", country="FR", issues=[{"name": "Heat"}])
    supports = live_graph.driver().execute_query(
        "MATCH (:Evidence)-[r:SUPPORTS]->(:Issue {key: 'flooding'}) WHERE r.post_id = $id RETURN count(r) AS n",
        id=ev, database_=live_graph.database()).records[0]["n"]
    assert supports == 1
    for country, area_key in (("DE", None), ("DE", "berlin"), ("DE", "hamburg"), ("DE", "munich"),
                              ("FR", None), ("US", None)):
        first = {row["key"] for row in _read(FIRST_Q43, country=country, area_key=area_key)}
        assert graph_places.issues_near(country, area_key) == first, (country, area_key)
    assert graph_places.issues_near("DE", "hamburg") == {"flooding"}
    assert graph_places.issues_near("DE", "munich") == {"flooding"}
    assert graph_places.issues_near("DE", "berlin") == {"floods in berlin", "flooding", "rent"}


def test_q43_reads_only_the_newest_placed_posts_and_caps_the_issues(live_graph, monkeypatch):
    post(live_graph, "acct:ada", "Old", minutes=1, country="DE", issues=[{"name": "Rent"}])
    post(live_graph, "acct:bob", "New", minutes=2, country="DE", issues=[{"name": "Heat"}, {"name": "Veto"}])
    monkeypatch.setattr(graph_places, "NEAR_POSTS", 1)
    assert graph_places.issues_near("DE", None) == {"heat", "veto"}
    monkeypatch.setattr(graph_places, "NEAR_ISSUES", 1)
    assert len(graph_places.issues_near("DE", None)) == 1


def test_q72_reads_every_post_tied_to_an_issue_placed_or_not(live_graph):
    # The Place row filled in (John, 19 December 2026), phase A: the posts behind an issue, by the edges that carry
    # their id, a claim, evidence about it, or a solution proposed for it.
    for minutes, person in enumerate(("acct:ada", "acct:bob", "acct:cy")):
        post(live_graph, person, "Floods again", minutes=minutes, country="US", area="St. Louis",
             issues=[{"name": "River flooding"}])
    post(live_graph, "acct:di", "A report", minutes=5, country="US", area="st louis",
         evidence=[{"name": "Flood gauge readings", "about": "River flooding", "stance": "supports"}])
    post(live_graph, "acct:ed", "Floods, no place", minutes=6, issues=[{"name": "River flooding"}])
    post(live_graph, "acct:fay", "The veto", minutes=7, country="DE", issues=[{"name": "Veto"}],
         evidence=[{"name": "Flood gauge readings", "about": "Veto", "stance": "supports"}])
    rows = graph_places.issue_post_places("river flooding")
    assert len(rows) == 5
    assert sum(row["country"] == "US" for row in rows) == 4
    assert all(row["country"] in ("US", None) for row in rows)
    assert [row["created_at"] for row in rows] == sorted((row["created_at"] for row in rows), reverse=True)
    # The newest placed post spells the town; clean_area() tidies "st louis" as it tidies any name.
    assert places.agreed_place(rows) == {"country": "US", "area": "St louis"}
    assert graph_places.issue_post_places("no such issue") == []


def test_q72_counts_a_proposal_for_the_issue_and_not_a_stance(live_graph):
    post(live_graph, "acct:ada", "Seawalls", minutes=1, country="NL", area="Rotterdam",
         solutions=[{"name": "Seawalls", "for_issue": "Flooding"}], issues=[{"name": "Flooding"}])
    post(live_graph, "acct:bob", "Seawalls too", minutes=2, country="NL",
         solutions=[{"name": "Seawalls", "for_issue": "Flooding"}])
    post(live_graph, "acct:cy", "I back seawalls", minutes=3, country="FR",
         solutions=[{"name": "Seawalls", "for_issue": "Flooding", "stance": "approve"}])
    rows = graph_places.issue_post_places("flooding")
    # Cy's stance on a solution already in the record proposes nothing, so it is not one of the issue's posts.
    assert sorted(row["country"] for row in rows) == ["NL", "NL"]


def test_q73_reads_the_posts_that_submit_a_piece_of_evidence_or_speak_to_it(live_graph):
    # Phase C (John, 19 December 2026): "Future statements about that evidence could have the location prefilled."
    hail = {"name": "Hail storm in Wichita", "about": "Climate change", "stance": "supports"}
    climate = [{"name": "Climate change"}]
    post(live_graph, "acct:ada", "Hail", minutes=1, country="US", area="Wichita", issues=climate, evidence=[hail])
    post(live_graph, "acct:bob", "Hail again", minutes=2, country="US", area="wichita", evidence=[hail])
    post(live_graph, "acct:cy", "Not that bad", minutes=3, country="US", area="Wichita",
         evidence=[{"name": "Crop insurance records", "about": "Hail storm in Wichita", "stance": "refutes"}])
    post(live_graph, "acct:di", "Elsewhere", minutes=4, country="DE", issues=climate,
         evidence=[{"name": "Crop insurance records", "about": "Climate change", "stance": "supports"}])
    rows = graph_places.evidence_post_places("hail storm in wichita")
    assert len(rows) == 3 and {row["country"] for row in rows} == {"US"}
    assert places.agreed_place(rows) == {"country": "US", "area": "Wichita"}
    assert graph_places.evidence_post_places("no such evidence") == []
