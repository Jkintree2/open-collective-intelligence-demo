# Place Prefill Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The form's Place row fills itself in when the place is already known: from earlier statements on the same issue (phase A), from what the statement itself says (phase B), and from earlier statements about the same evidence (phase C). The writer can always change it.

**Architecture:** A place stays a property of a post, chosen or confirmed by the writer. Nothing new is stored. Phases A and C read the places of earlier posts with two new read queries and offer one place to the form through a new route. Phase B adds one optional `place` field to what the language model returns for a reading the site already makes, so it costs no extra call. `place.js` applies one suggestion with a fixed order of precedence and says where it came from.

**Tech Stack:** Python 3.12, FastAPI, pydantic, neo4j driver 6.x, vanilla JavaScript, pytest, `node --test`. No new dependency.

**Spec:** John Kintree's emails of 19 December 2026 (subject "Location"), quoted in full under "What John asked". This file is the spec and the plan together.

## What John asked

> I have posted several statements about the Blu City Condominiums in St. Louis, which is where I live. Each time I post a new statement about that issue, I have to manually enter both United States and St. Louis in the form. It would be nice if those fields were prefilled when previous postings for that issue have values in the location fields.

Asked whether the place should come from his own statements or anyone's, and whether "Not about one place" stays the default:

> Yes. [The builder's name], The default remains Not about one place. Many statements about Climate change will remain Not about one place.
>
> A statement about Climate change that provides evidence for a specific location, such as an unprecedented hail storm, might be changed to that location in the form by the prototype or by the person. Future statements about that evidence could have the location prefilled by the prototype.
>
> An issue, such as Blu City Condominiums in St. Louis, that has already had the location values entered, should have the location values prefilled.

## Decisions already made (do not reopen)

1. **Earlier statements means anyone's**, not only the writer's own. John did not narrow it.
2. **The agreement rule** (phases A and C). Take every post tied to the item. A place is offered only when both hold: the placed posts all name the same country, and the placed posts are **more than half** of all the posts tied to the item. The town or area is offered with the country only when every placed post has the same `place_area_key` (none of them null); its spelling is the newest post's `place_area`. Otherwise the country alone. This keeps Climate change at "Not about one place" when one post of twenty is about a hail storm, and fills in Blu City.
3. **Precedence in the form**, highest first: the writer's own choice on this form; the place of the post being edited; the statement's own place (B); the evidence's place (C); the issue's place (A); "Not about one place".
4. **Anonymous statements get the country only**, never the town, from any of the three sources. The existing reminder about towns stays.
5. **An edited post is never prefilled.** It keeps its own place.
6. **The language model never writes a place to the database.** It only suggests one in the form, and Post sends what the row shows.
7. **Guests and the door (MCP) are out of scope.** A guest's form has no place to save. A post through the door still has no place.
8. **Two switches, both off by default, both needing `PLACES_ENABLED`:** `PLACE_PREFILL_ENABLED` (phases A and C) and `PLACE_READING_ENABLED` (phase B). With both unset, every page, every response and the system prompt are byte for byte what they are on `origin/main` today.
9. **Queries live in `app/graph_places.py`**, no new module, so `CLAUDE.md`'s layout list and `tests/test_docs.py` need no new entry.

## Global Constraints

* Work in a new git worktree cut from `origin/main`, on a new branch `claude/place-prefill`. Do not use the main checkout (it is on `v0.4-door`) or any existing worktree.
* **Never push. Never open a pull request. Never merge. Never touch `main`.** Commit locally only. Every push to `main` deploys to the live site.
* Production is never a test target. Never read or write the Aura database. Live tests run only against a disposable local Neo4j through `OCI_TEST_NEO4J_URI` (see `tests/conftest.py`; it refuses port 7687). If none is running, start one with Docker on port 7688 or report the live tests as not run. Do not use the container `oci-neo4j-aboutme`; it belongs to other work.
* No new dependency, no CDN script.
* Cypher only in `app/graph*.py`. Labels and relationship types are never taken from user input.
* Client facing copy: no dashes, and never the words node, edge, graph, Cypher, model, extraction or entity where a tester reads them ("the language model" is the site's own wording and is allowed, as on Home). All new copy is a draft for John and is listed in `docs/planning/04_interface.md` marked as such.
* Secrets never reach the repo, logs or templates. Log counts and the request id, never statement text.
* Nothing personal to the builder in the repo.
* `app.js` stays under 400 lines and `graph.py` under 500. `place.js` is 54 lines today; if it passes 150, split the suggestion logic into `app/static/place_suggest.js` and name it in `CLAUDE.md`'s layout.
* Offline suite before every commit: `.venv/bin/python -m pytest -q -m "not live" -p no:cacheprovider` then `node --test tests/*.cjs`. Delete AppleDouble files first when on the external drive: `find . -name '._*' -not -path './.venv/*' -not -path './.git/*' -delete`.
* One commit per task, message in the repo's existing style, ending with the co-author line the session is given.

## File Structure

| File | Change |
|---|---|
| `app/config.py` | two settings, `place_prefill_enabled`, `place_reading_enabled`, each `_on(env, ...) and places_enabled`; add both to `switches()` only if the template needs them (it should not) |
| `.env.example`, `render.yaml` | the two variables, unset |
| `app/graph_places.py` | Q60 `ISSUE_POST_PLACES`, Q61 `EVIDENCE_POST_PLACES`, `issue_post_places()`, `evidence_post_places()` |
| `app/places.py` | `agreed_place(rows)`: the agreement rule, no I/O |
| `app/main.py` | `/api/place` gains two booleans; new `GET /api/place/suggest`; `reading_body` gains `place_suggested` |
| `app/extract.py` | `PLACE_RULE`, `system_prompt(place: bool)`, `Extraction.place`, parse of the reading's `place` |
| `app/static/place.js` | apply one suggestion by precedence, show its source line |
| `app/static/app.css` | one rule for the source line, only if `place-note` does not already fit |
| `tests/test_places.py`, `tests/test_place_card.py`, `tests/test_live_places.py`, `tests/test_place.cjs`, `tests/test_config.py`, `tests/test_phase3_switches.py` | extended |
| `tests/extraction_cases.json`, `scripts/case_checks.py`, `tests/test_case_checks.py` | a `place` check and six cases (phase B) |
| `docs/planning/03_schema.md`, `04_interface.md`, `05_extraction.md`, `docs/operators-guide.md` | entries for each phase |
| `docs/planning/PLAN_place_prefill.md` | a copy of this plan, with the builder's name and any personal detail left out |

## Review Focus

1. **An issue with one placed post among many unplaced ones** (Climate change, one hail storm): nothing is offered. Test in Task 2.
2. **Two issues on one form that agree on different places:** nothing is offered from issues. Test in Task 3.
3. **The writer changes the place, then the reading comes back:** the writer's choice stays. Test in Task 4.
4. **The language model returns a town with no country, a country that is not in the list, a number, or a paragraph:** no suggestion, no error. Test in Task 6.
5. **A statement that names the writer's home country in passing** ("As an American I think the UN should..."): the reading returns no place. Case in Task 7.
6. **"Post anonymously" ticked after a town was filled in:** the town is cleared, the country stays. Test in Task 4.
7. **Posts placed before the switch, or an issue with no posts at all:** nothing is offered and nothing fails. Test in Task 2.

---

## Phase A: the issue's place

### Task 1: The switches

**Files:** `app/config.py`, `.env.example`, `render.yaml`, `tests/test_config.py`, `tests/test_phase3_switches.py`

**Interfaces:**
- Produces: `Settings.place_prefill_enabled: bool`, `Settings.place_reading_enabled: bool`, both `False` unless the variable is on **and** `places_enabled` is true.

- [ ] Write failing tests in `tests/test_config.py`: each is false by default; false when its variable is `true` but `PLACES_ENABLED` is unset; true when both are on.
- [ ] Implement, following `guest_home_enabled=_on(env, "GUEST_HOME_ENABLED") and guest_view_enabled`.
- [ ] Add both variables, empty, to `.env.example` beside `PLACES_ENABLED`, and to `render.yaml` in the style of the other switches.
- [ ] Run the offline suite; `tests/test_phase3_switches.py` must pass with no fixture refreshed. Commit.

### Task 2: The agreement rule and the issue's posts (Q60)

**Files:** `app/places.py`, `app/graph_places.py`, `tests/test_places.py`, `tests/test_live_places.py`, `docs/planning/03_schema.md`

**Interfaces:**
- Produces: `places.agreed_place(rows: list[dict]) -> dict | None`, where each row is `{"country": str | None, "area": str | None, "area_key": str | None, "created_at": datetime}`, one per post, placed or not; returns `{"country": "US", "area": "St. Louis" | None}` or `None`.
- Produces: `graph_places.issue_post_places(key: str) -> list[dict]` in that row shape.

Q60 reads every post tied to the issue by an edge carrying its id: a `CLAIM` to the issue, a `SUBMIT` to evidence whose `SUPPORTS` or `REFUTES` with the same `post_id` points at the issue, and a `PROPOSE` to a solution whose `HAVE_PROPOSED` from the issue carries the same `post_id`. `CLAIM`, `SUBMIT` and `PROPOSE` are created once per post (`app/graph.py`, `MERGE_ISSUE_CLAIM`, `MERGE_EVIDENCE_SUBMIT`), so `post_id` on them names the post. Return distinct posts, newest first, `LIMIT 500`. Stance only posts are left out.

- [ ] Write failing unit tests for `agreed_place`:

```python
def test_agreed_place():
    at = lambda day: datetime(2026, 12, day, tzinfo=timezone.utc)
    us = lambda day, area="St. Louis", key="st louis": {"country": "US", "area": area, "area_key": key, "created_at": at(day)}
    none = lambda day: {"country": None, "area": None, "area_key": None, "created_at": at(day)}
    assert agreed_place([]) is None
    assert agreed_place([none(1), none(2)]) is None
    assert agreed_place([us(1), us(2), us(3)]) == {"country": "US", "area": "St. Louis"}
    # the newest spelling of the same town
    assert agreed_place([us(1, "st louis"), us(2, "St. Louis")]) == {"country": "US", "area": "St. Louis"}
    # one placed post among many: not more than half
    assert agreed_place([us(1)] + [none(d) for d in range(2, 21)]) is None
    # exactly half is not more than half
    assert agreed_place([us(1), none(2)]) is None
    # two of three placed and agreeing
    assert agreed_place([us(1), us(2), none(3)]) == {"country": "US", "area": "St. Louis"}
    # same country, different towns, or one with no town: the country alone
    assert agreed_place([us(1), us(2, "Kansas City", "kansas city")]) == {"country": "US", "area": None}
    assert agreed_place([us(1), us(2, None, None)]) == {"country": "US", "area": None}
    # different countries: nothing
    assert agreed_place([us(1), {**us(2), "country": "DE"}]) is None
```

- [ ] Implement `agreed_place`. Run, pass.
- [ ] Write a failing live test in `tests/test_live_places.py` (pattern: `tests/test_live_place_card.py`): three posts on "River flooding" placed in St. Louis, one evidence only post about that issue placed there, one unplaced post, one post on another issue placed in Germany; `issue_post_places("river flooding")` returns five rows, four placed, none from the other issue; an unknown key returns `[]`.
- [ ] Implement Q60 and `issue_post_places`. Run the live test if a disposable Neo4j is available.
- [ ] Add "Q60. The places of an issue's posts" to `03_schema.md` after Q44's entry, with the Cypher and the agreement rule in words. Commit.

### Task 3: The suggestion route

**Files:** `app/main.py`, `tests/test_place_card.py`

**Interfaces:**
- Consumes: `agreed_place`, `issue_post_places`.
- Produces: `GET /api/place` response gains `"prefill": bool` and `"reading": bool` (the two settings).
- Produces: `GET /api/place/suggest?issue=<name>&issue=<name>&evidence=<name>&link=<url>`, same dependencies as `/api/place`. 404 unless `place_prefill_enabled`. At most 3 `issue`, 5 `evidence`, 5 `link` values are read, each cut to 300 characters; names are keyed with `text.make_key`. Response: `{"place": {"country": "US", "area": "St. Louis"} | null, "source": "issue" | "evidence" | null}`. In this task only `issue` is used: each named issue gives `agreed_place(issue_post_places(key))`; the answer is the one place all issues with a place agree on (country and area compared after `places.area_key`), else `null`.

- [ ] Write failing tests with `graph_places.issue_post_places` monkeypatched (pattern: the `places_on` fixture): 404 with the switch off; one issue with an agreed place returns it with `"source": "issue"`; an unknown or empty `issue` returns `{"place": null, "source": null}`; two issues agreeing on different places return null; two issues where one has no place return the other's; a 4th `issue` value is ignored; a signed out request is refused as `/api/place` is.
- [ ] Implement. Run, pass. Commit.

### Task 4: The Place row fills itself in

**Files:** `app/static/place.js`, `app/static/app.css`, `tests/test_place.cjs`, `docs/planning/04_interface.md`

**Interfaces:**
- Consumes: `/api/place` (`prefill`, `reading`), `/api/place/suggest`, the `opened(payload, meta)` hook, `state.groups.issues` (each row has `name.value`).
- Produces inside `place.js`: `offer(source, place)` where `source` is `'statement' | 'evidence' | 'issue'`; the highest ranked offer held for this form is shown unless `chosen` is set. Tasks 6 and 9 call it.

Behaviour: when the form opens for a new statement and `prefill` is true, collect the issue row names, request `/api/place/suggest`, and call `offer('issue', place)`. An offer sets the country and, unless "Post anonymously" is ticked, the town, and shows one line under the row. Any change by the writer sets `chosen`, removes the line and stops later offers for this form. Ticking "Post anonymously" clears an offered town and keeps the country; unticking brings the town back if the writer has not chosen. `posted()` clears the offers. A failed or late request changes nothing. With `prefill` false no request is made.

Draft copy for John (one line, `place-note` style):

> Filled in from earlier statements about this issue. Change it if this statement is about somewhere else.

- [ ] Write failing tests in `tests/test_place.cjs` using the existing `page()` helper: with `prefill: false` no `/api/place/suggest` request is made and the row starts empty; with `prefill: true` and a card opened on issue "Blu City Condominiums" the request carries that name, and resolving `{place: {country: 'US', area: 'St. Louis'}, source: 'issue'}` sets both fields, shows the line, and Post sends `{country: 'US', area: 'St. Louis'}`; the writer picking Germany before the response arrives keeps Germany and shows no line; anonymous ticked gives `US` with an empty town; an edited post keeps its own place and makes no request; after `posted()` the next form starts empty; a rejected request leaves the row as it was.
- [ ] Implement. Run both suites.
- [ ] Add "A place filled in for you" to `04_interface.md` after "A place on the card", with the copy marked as a draft for John and the precedence order. Commit.

### Task 5: Phase A in the operator's guide, and a check in the browser

**Files:** `docs/operators-guide.md`, `tests/test_docs.py`

- [ ] In "Places and Near", correct two sentences that are already out of date on `main` ("A statement under the writer's name starts with the account's country" and "An anonymous one starts empty"): since 9 November every new statement starts at "Not about one place". Add a paragraph for `PLACE_PREFILL_ENABLED`: what it does, the more than half rule in plain words with the Blu City and Climate change examples, that it costs nothing on the language model, and an "After switching it on" check. Extend `test_the_operators_guide_covers_phase_3` to require the variable's name.
- [ ] Run the site locally against the local development database with `PLACES_ENABLED=true PLACE_PREFILL_ENABLED=true`, post three statements on one issue placed in one town, open a fourth, and confirm the row fills in and the line shows. Record what was seen in the final report. Commit.

---

## Phase B: the statement's own place

### Task 6: The reading may name a place

**Files:** `app/extract.py`, `app/main.py`, `tests/test_reading.py` (or the file that already tests `parse_payload` and `build_messages`), `tests/test_place_card.py`, `docs/planning/05_extraction.md`

**Interfaces:**
- Produces: `extract.system_prompt(place: bool = False) -> str`; with `False` it returns today's `SYSTEM_PROMPT` unchanged, with `True` it appends `PLACE_RULE`.
- Produces: `Extraction.place: PlaceItem | None = None`, read from the reply's top level `"place"` object, never stored on `CardPayload` (`PostRequest.place` is the writer's choice and must not collide).
- Produces: `reading_body(result)` adds `"place_suggested": {"country": "US", "area": "Austin" | None}` only when `place_reading_enabled` and `payload.resolve_place(result.place)` yields a country; otherwise the key is absent.
- `build_messages` and `extract` take the flag from `settings.place_reading_enabled`.

`PLACE_RULE` (starting text; tune it only against the cases in Task 7):

```
Also return "place". When the statement itself says where the thing it describes is or happened,
return {"country": the country's English name, "area": the town or area, or null}. Return a town
only with its country, and only when the statement makes the country certain. Return "place": null
when the statement is about the world, about more than one country, or names no place; when a
place appears only in the writer's description of themselves or in the name of an organisation,
a law or a document; and whenever you are unsure. Never take a place from the writer's name, the
language, or the candidate names.
```

- [ ] Write failing tests: `system_prompt()` equals today's `SYSTEM_PROMPT` exactly; `system_prompt(True)` ends with `PLACE_RULE`; with the switch off `build_messages` sends today's prompt and `reading_body` has no `place_suggested` even when the reply carries a place; with it on, a reply with `"place": {"country": "United States", "area": "Austin"}` gives `{"country": "US", "area": "Austin"}`; replies with `"place"` as null, a string, a number, a list, `{"area": "Springfield"}`, `{"country": "Atlantis"}`, or a 2,000 character area give no `place_suggested` (the area is cut to 80 by `resolve_place` when the country is good) and never raise; a reply with `found: false` gives none.
- [ ] Implement. `place.js`: when `reading` is true, `opened(payload, meta)` receives the suggestion and calls `offer('statement', place)`. Check how `card.js` passes the reading's body to `openCard` and carry `place_suggested` in `meta`, without changing what is posted. Add a `.cjs` test: a reading that suggests Austin beats an issue suggestion of St. Louis; the writer's choice beats both.

Draft copy for John:

> Read from your statement. Change it if it is wrong.

- [ ] Add "A place read from the statement" to `05_extraction.md` with the rule and the contract, and the line of copy to `04_interface.md`. Run both suites. Commit.

### Task 7: Cases for the place rule

**Files:** `scripts/case_checks.py`, `tests/test_case_checks.py`, `tests/extraction_cases.json`, `scripts/cards.py` if it must pass the flag

**Interfaces:**
- Produces: a check `{"place": {"country": "US", "area": "austin"}}` (area matched by `places.area_key`, optional) and `{"place": null}`. The check is skipped, not failed, when the run is made without the place rule.

- [ ] Write failing unit tests for the new check in `tests/test_case_checks.py`, then implement it in `_kind`, `_check_one` and `_holds`.
- [ ] Add six cases, numbered after the last one, each with the place rule on: an unprecedented hail storm in a named town and country, as evidence for Climate change (place expected); a statement about a named condominium in "St. Louis, Missouri" (US, St. Louis); a statement on a global carbon tax (null); "As an American I think the Security Council veto should end" (null); a statement naming "Springfield" with no country or state (null); a statement about a law in Germany with no town (DE, no area).
- [ ] If `LLM_API_KEY` is present in the local `.env`, run `python -m scripts.cards --check` for the new cases and the whole existing set with the rule on, and confirm no existing case changes its result. Tune `PLACE_RULE` only if a new case fails, and re run the whole set after each change. If there is no key, say so in the final report and leave the cases unrun; do not ask for a key. Commit.

### Task 8: Phase B in the operator's guide

**Files:** `docs/operators-guide.md`, `tests/test_docs.py`

- [ ] Replace "It is never read from the statement" with wording that holds for both settings. Add a paragraph for `PLACE_READING_ENABLED`: the language model may suggest a place when the statement names one, the writer sees it and can change it before posting, nothing extra is sent to the outside company and no extra request is made, and an "After switching it on" check. Require the variable's name in the test. Commit.

---

## Phase C: the evidence's place

### Task 9: The evidence's posts (Q61) and its suggestion

**Files:** `app/graph_places.py`, `app/main.py`, `app/static/place.js`, `tests/test_live_places.py`, `tests/test_place_card.py`, `tests/test_place.cjs`, `docs/planning/03_schema.md`, `docs/planning/04_interface.md`, `docs/operators-guide.md`

**Interfaces:**
- Produces: `graph_places.evidence_post_places(key: str) -> list[dict]`, same row shape as Task 2: every post with a `SUBMIT` to that evidence carrying its id, plus every post whose own evidence `SUPPORTS` or `REFUTES` that evidence with the same `post_id`. `LIMIT 500`.
- `/api/place/suggest` now reads `evidence` and `link`: a `link` is turned into an evidence key through `graph.candidates().evidence_links[payload.link_key(url)]`; an `evidence` name through `make_key`, kept only when it is a key of `candidates.evidence`. All evidence with an agreed place must agree, as issues must. Evidence beats issues: when evidence gives a place the answer is that, with `"source": "evidence"`.

- [ ] Write failing tests: live, two posts submitting the same evidence placed in one town and one post refuting that evidence from the same town give three placed rows; route, evidence that agrees beats an issue that agrees elsewhere, new evidence (not in candidates) is ignored, a link already in the database finds its evidence whatever name was typed, 6th value ignored.
- [ ] Implement Q61, the route change, and in `place.js` send the evidence rows' names and links with the issue names and pass the answer's `source` to `offer`.

Draft copy for John:

> Filled in from earlier statements about this evidence. Change it if this statement is about somewhere else.

- [ ] Add "Q61. The places of a piece of evidence's posts" to `03_schema.md`, the line of copy to `04_interface.md`, and one sentence to the `PLACE_PREFILL_ENABLED` paragraph in the guide. Run both suites and the live tests. Commit.

### Task 10: The whole thing together

- [ ] Copy this plan to `docs/planning/PLAN_place_prefill.md` on the branch, with nothing personal to the builder in it (rule 8), and commit.
- [ ] Run the offline suite, the node suite and the live suite one last time. With all four place switches on, walk through in a browser against the local development database: Blu City (issue), hail storm (statement, only with a key), a second statement on that evidence (evidence), an anonymous statement, an edit. With `PLACE_PREFILL_ENABLED` and `PLACE_READING_ENABLED` unset, confirm the form behaves exactly as on `main`.
- [ ] Final report, in plain sentences: the branch and worktree path, the commits, what each suite printed, what was seen in the browser, what was not run and why, every line of new copy that waits for John, and anything in this plan that turned out wrong and how it was handled. Do not push.

## Order of work

Tasks 1 to 5 are phase A and stand alone: the branch is shippable after Task 5. Tasks 6 to 8 are phase B and need only Task 4's `offer`. Task 9 is phase C and needs Tasks 2 to 4. Task 10 is last.

## As built (19 December 2026)

Where the build differs from the plan above, the code was followed and the plan's decisions kept:

* **Query numbers.** Q60 and Q61 were already taken (kept questions, v0.3), so the issue's query is **Q72** and the evidence's **Q73** (03_schema.md).
* **Q72's proposals.** A `PROPOSE` counts when its `post_id` is the `HAVE_PROPOSED` edge's `post_id` or `last_post_id`: the edge is merged, so a later post proposing the same solution for the issue is found too.
* **`/api/place`** names `prefill` and `reading` only when they are on, so with both switches unset its answer is byte for byte as before (decision 8).
* **Two issues** that name the same country but different towns are not one place: nothing is offered from issues (the plan's "the one place all issues agree on").
* **The reading's place** first reached the form as `payload.place_suggested` inside the reading's answer; since 20 December 2026 it is the answer of `POST /api/place/read` (below). A guest is never read for a place.
* **`render.yaml`** lists no switches at all and is left as it is (CLAUDE.md: a change to it may make Render apply the whole file to the live service).
* **The place rule** was tuned against cases 35 to 40; with it on, case 25 lost its issue row in some runs. So on 20 December 2026 phase B was rebuilt as a request of its own (`app/place_reading.py`, `POST /api/place/read`; 05_extraction.md, "A place read from the statement"): the reading prompt has no place rule, `Extraction.place`, `system_prompt()` and `payload.place_suggested` are gone, and the form asks for the place after a reading has filled it in. Tasks 6 and 7 above describe the first build.
