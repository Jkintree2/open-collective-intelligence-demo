# v0.4 Small Language Models on Phones Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let a phone app that runs a small language model find, read and post in the prototype, compare small models on the project's own material, get Ask and Write working on John's phones, and produce a two-sided sheet that introduces the project.

**Architecture:** One new endpoint, `POST /mcp`, speaks the Model Context Protocol over Streamable HTTP, written by hand as stateless JSON (no new dependency, no event streams, no sessions). It is opened by a personal key that any member makes on My account, held as a hash on the member's own record. Its three tools reuse the reads Ask already uses and the write path the form already uses, so nothing is sent to DeepSeek and no second way of writing exists.

**Tech Stack:** Python 3.12, FastAPI, Neo4j 5 (local Docker for all building and testing), pytest, the MCP Inspector as the standard test client, Hanami in an Android emulator, Ollama for running small models on a computer.

**Spec:** The agreed scope for v0.4 (revision 2, 9 December 2026), held by the builder outside this repository. Its requirements are restated in "What was agreed" below, so this plan can be followed without it.

## What was agreed

**Part 1, a door for phone apps and small models.**
* A personal key, made and withdrawn on the Account page. It is shown once, stops working the moment it is withdrawn, and never carries administrator rights. A new key can only read. Writing is switched on separately and can be switched off again. Any member can make one (John, 9 December 2026: other people with Android phones should be able to connect).
* Three actions: find the records that match a question, open one issue, solution or piece of evidence, and post a statement.
* A question returns a short set of matching records drawn from the issues, solutions, evidence and statements that Ask uses, each with a link to its page. Nothing is sent to DeepSeek. Anonymous statements stay anonymous.
* The door has its own daily limits on questions and posts. Posts made through it are marked as such and can be edited or deleted on the website like any other.
* A short written description of the door, so another app or model can be connected later.
* Complete when the three actions work from a standard MCP test client.

**Part 2, small models side by side.** LFM3 Omni and up to two other small models, run on a computer. Each gets the same five test statements, supplied by John, and fills in the form for each (issue, solutions, evidence). The forms are posted to a fresh local copy of the database, then the model answers the same agreed set of up to twenty questions. Nothing reaches the shared database. One document sets the forms and answers side by side, with the prototype's own for comparison.

**Part 3, Ask and Write on the phone.** The best model from Part 2 that Hanami can run. Written setup steps, followed by John on the OnePlus 11 and the Galaxy S26, with the time each phone takes noted. Ask: the phone fetches matching records through the door and its model writes the answer. Write: the model suggests the form, the app shows it for approval, and the saved statement appears like any other. If no small model fills in the form well enough, the phone sends the statement as written and its form is completed on the website. Everything is checked in an Android emulator first.

**Part 4, an introduction sheet for newcomers.** One sheet, printed on both sides, designed to catch the eye of people who have never heard of the project. It says what the project is, what it already does and how to try it, with pictures of the prototype in use. A PDF ready to print or send, plus text to paste into an email. Two rounds of changes.

**Not in v0.4:** an app of our own, the Play Store, iPhones, phones working together over Wi-Fi, reading annual reports, IPFS, places, evidence checks and follow-up questions for statements posted from the phone, posting without approval, use with no Internet, a copy of the database on the phone, training a model.

## Global Constraints

* John's word is "form", never "card", wherever a person can read it (John, 9 December 2026). Code names such as `CardPayload` stay.
* Never write node, edge, graph, Cypher, model, extraction or entity where a member can read it, except John's own "language model". No dashes in text a member reads. No page says "the record" (`tests/test_wording.py`).
* Interface words come from `docs/planning/04_interface.md`. The copy in Task 3 is proposed and goes live only after John agrees to it.
* Cypher lives in `graph*.py` modules only. New statements are Q62 to Q66 and are written into `docs/planning/03_schema.md` in the task that adds them.
* No new dependency. The endpoint is hand written on FastAPI.
* Secrets never reach the repository, a log or a template. A key is shown once and only its SHA-256 hash is stored. A log line may carry the request id, the tool's name, sizes and counts.
* Nothing personal to the builder and no commercial terms in this repository (`tests/test_docs.py`).
* Every new file in `app/`, `scripts/`, `app/static/` and `app/templates/` is named in `docs/code-map.md` in the task that creates it (`tests/test_docs.py`).
* **Two phases, kept apart.** Building and testing happen on branch `v0.4-door` against the local Docker database only, with `DOOR_ENABLED` unset everywhere else. Nothing is pushed to `main` and nothing is switched on at the live site except on the builder's word, in Task 13, one step at a time with a read-back after each.
* A push to `main` deploys. Before any push: `pytest -q -m "not live"` and `node --test tests/*.cjs` green, and the local site opened.
* Protocol versions served: `2025-03-26`, `2025-06-18` and `2025-11-25` (the three Hanami's documents list).
* Hanami promotes at most 4 tools whose definitions fit in 4,096 bytes, and asks the user to confirm every tool call. The door has 3 tools, and their definitions must stay under 4,096 bytes.

## Decisions the builder should confirm before Task 1

These are choices this plan made where the scope is silent. Each has a default so work is not blocked.

1. **Daily limits per key:** 200 finds and opens together, 20 posts, plus the site's existing 20 seconds between posts. Site wide: 2,000 door calls a day.
2. **How a door post is marked:** `Post.source` is `"door"`. Nothing new is drawn on the public pages; the back room can read it. Showing a mark to members would need copy from John.
3. **Copy for My account** (Task 3), which John has not seen.
4. **Running small models on the computer with Ollama.** Whether LFM3 Omni can be run this way is not yet checked (Task 10, Step 1).
6. **The other two models (11 December 2026).** Agreed with John by email on 11 December 2026: LFM3-1.7B (Liquid's text only model, same license as LFM3 Omni, and Hanami's README says it runs any official quantized LFM3 file) and Gemma 4 E4B (another maker, Apache 2.0, about twice the size; Google's own 4 bit GGUF, `gemma-4-E4B_q4_0-it.gguf`, about 5.2 GB, its hash recorded). Found on 11 December 2026: Hanami opens only files whose architecture is `lfm3`, so Gemma is compared on a computer only and cannot be the model for Part 3. Qwen was looked at and left out: its own page lists no current model of 4B or under.
5. **Downloads for the emulator** (Android command line tools, a system image, Hanami's package and a model, roughly 4 GB) need the builder's go before Task 6.

## Needed from John

* The five test statements (Part 2).
* A say on the set of up to twenty questions, drafted by the builder from questions John has already asked.
* Agreement to the My account copy in Task 3.
* About an hour with each phone for Task 14.

## File Structure

| File | Responsibility |
|---|---|
| `app/config.py` (modify) | `door_enabled`, from `DOOR_ENABLED`, off by default, never on without accounts |
| `app/door_keys.py` (create) | making a key, hashing it, reading it from an `Authorization` header; no I/O |
| `app/graph_door.py` (create) | Q62 to Q66: the member a key belongs to, make, withdraw, the write switch, a key's state |
| `app/graph.py` (modify) | one constraint, `person_door_key` |
| `app/backup.py` (modify) | the three key properties join `SECRET_PROPERTIES` |
| `app/door.py` (create) | the three tools as plain functions, their definitions, their limits and their sentences; no Cypher, no HTTP |
| `app/routes_door.py` (create) | `POST /mcp` (JSON-RPC in and out) and the three My account posts |
| `app/templates/account.html` (modify) | the "Phone app key" section |
| `scripts/model_trial.py` (create) | Part 2: runs one model through the statements and questions against a local site |
| `scripts/trial_report.py` (create) | Part 2: lays the saved runs side by side as one document |
| `docs/door.md` (create) | the written description of the door, for whoever connects the next app |
| `docs/phone-setup.md` (create) | John's setup steps for Hanami |
| `docs/planning/03_schema.md`, `04_interface.md`, `docs/code-map.md`, `docs/operators-guide.md` (modify) | kept in step, task by task |
| `tests/test_door_keys.py`, `test_door_account.py`, `test_door_mcp.py`, `test_door_tools.py`, `test_live_door.py`, `test_model_trial.py` (create) | as named in each task |

## Review Focus

The scope does not mention these, and a person will meet them.

1. **A withdrawn or replaced key is used again.** It must be refused at once with 401, and making a new key must kill the old one. (Task 4)
2. **A member whose account is switched off still holds a key.** The key must stop working, as the cookie does. (Tasks 2 and 4)
3. **A small model sends a malformed tool call:** arguments missing, a number where text belongs, a link to another site, text far over the limit. Each gets a short plain sentence back as a tool error, never a 500. (Tasks 5, 7 and 8)
4. **A lost key is hammered.** The limits hold per key and site wide, and a refused call is not counted twice. (Task 5)
5. **A statement by a member who posts anonymously comes back through the door.** Their name never appears in a find or an open. (Tasks 5 and 7)

---

### Task 1: The switch and the key

**Files:**
- Modify: `app/config.py`
- Create: `app/door_keys.py`
- Test: `tests/test_config.py` (add), `tests/test_door_keys.py`
- Modify: `docs/code-map.md`

**Interfaces:**
- Produces: `Settings.door_enabled: bool`. `door_keys.new_key() -> tuple[str, str]` (the key, its hash). `door_keys.key_hash(key: str) -> str`. `door_keys.bearer(header: str | None) -> str | None`. `door_keys.PREFIX = "oci_"`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_config.py
def test_the_door_is_off_unless_set_and_never_on_without_accounts():
    base = {**REQUIRED_ENV}  # the file's existing minimal environment
    assert load_settings(base).door_enabled is False
    assert load_settings({**base, "DOOR_ENABLED": "true"}).door_enabled is False
    on = {**base, "DOOR_ENABLED": "true", "ACCOUNTS_ENABLED": "true", "SITE_URL": "https://x.example"}
    assert load_settings(on).door_enabled is True

# tests/test_door_keys.py
def test_a_key_is_long_prefixed_and_never_stored_as_itself():
    key, stored = door_keys.new_key()
    assert key.startswith("oci_") and len(key) >= 47
    assert stored == door_keys.key_hash(key) and key not in stored and len(stored) == 64

def test_two_keys_differ():
    assert door_keys.new_key()[0] != door_keys.new_key()[0]

@pytest.mark.parametrize("header", [None, "", "Basic abc", "Bearer", "Bearer  ", "Bearer nope", "bearer oci_x y"])
def test_a_header_that_is_not_a_bearer_key_is_no_key(header):
    assert door_keys.bearer(header) is None

def test_a_bearer_key_is_read_whatever_the_case_of_bearer():
    assert door_keys.bearer("bearer oci_abc") == "oci_abc"
```

- [ ] **Step 2: Run them and see them fail**

Run: `.venv/bin/python -m pytest tests/test_door_keys.py tests/test_config.py -q`
Expected: FAIL, no module `app.door_keys` and no attribute `door_enabled`.

- [ ] **Step 3: Implement**

`door_enabled = _on(env, "DOOR_ENABLED") and accounts_enabled` in `load_settings`. In `door_keys.py`: the key is `PREFIX + secrets.token_urlsafe(32)`, the hash is `hashlib.sha256(key.encode()).hexdigest()`, and `bearer` accepts only one token that starts with `PREFIX`.

- [ ] **Step 4: Run the tests, then name `door_keys.py` in `docs/code-map.md`**

Run: `.venv/bin/python -m pytest tests/test_door_keys.py tests/test_config.py tests/test_docs.py -q`
Expected: PASS

- [ ] **Step 5: Commit** on branch `v0.4-door`: `Door: the switch and the key (v0.4, part 1)`

---

### Task 2: Where a key is kept

**Files:**
- Create: `app/graph_door.py`
- Modify: `app/graph.py` (the `CONSTRAINTS` tuple), `app/backup.py` (`SECRET_PROPERTIES`), `docs/planning/03_schema.md`, `docs/code-map.md`, `CLAUDE.md` (rule 6 names the new module)
- Test: `tests/test_live_door.py`, `tests/test_backup.py` (add)

**Interfaces:**
- Consumes: `door_keys.key_hash`.
- Produces, all in `graph_door`:
  - `member_by_key(key_hash: str) -> dict | None` with `key, name, email, write`. Only an active, accepted member (Q62).
  - `set_key(person_key: str, key_hash: str, now: datetime) -> None`. Replaces any earlier key and sets writing off (Q63).
  - `withdraw_key(person_key: str) -> None` (Q64).
  - `set_write(person_key: str, on: bool) -> bool`. False when the member has no key (Q65).
  - `key_state(person_key: str) -> dict | None` with `made_at, write`; None with no key (Q66).
- Properties on `Person`: `door_key_hash`, `door_key_made_at`, `door_write`. Constraint: `CREATE CONSTRAINT person_door_key IF NOT EXISTS FOR (p:Person) REQUIRE p.door_key_hash IS UNIQUE`.

- [ ] **Step 1: Write the failing tests**

```python
# tests/test_live_door.py  (pytestmark = pytest.mark.live; uses the live_graph fixture and an accepted member)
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
    graph_door.set_key(member, "hash-two", NOW)
    assert graph_door.member_by_key("hash-two")["write"] is False

def test_a_withdrawn_key_finds_nobody_and_writing_cannot_be_switched_on_without_a_key(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    graph_door.withdraw_key(member)
    assert graph_door.member_by_key("hash-one") is None
    assert graph_door.key_state(member) is None
    assert graph_door.set_write(member, True) is False

def test_a_member_who_is_switched_off_has_no_working_key(live_graph, member):
    graph_door.set_key(member, "hash-one", NOW)
    graph_accounts.set_active(member, False)
    assert graph_door.member_by_key("hash-one") is None

# tests/test_backup.py
def test_a_copy_never_holds_a_door_key():
    assert {"door_key_hash", "door_key_made_at", "door_write"} <= backup.SECRET_PROPERTIES
```

- [ ] **Step 2: Run them and see them fail**

Run: `OCI_TEST_NEO4J_URI=neo4j://localhost:7688 .venv/bin/python -m pytest tests/test_live_door.py tests/test_backup.py -q`
Expected: FAIL, no module `app.graph_door`.

- [ ] **Step 3: Implement Q62 to Q66, the constraint and the three secret properties.** `member_by_key` returns `admin` nowhere: a key never carries administrator rights.

- [ ] **Step 4: Write Q62 to Q66 and the three properties into `03_schema.md`, name `graph_door.py` in `code-map.md` and in `CLAUDE.md` rule 6, then run**

Run: `OCI_TEST_NEO4J_URI=neo4j://localhost:7688 .venv/bin/python -m pytest tests/test_live_door.py tests/test_backup.py tests/test_docs.py tests/test_graph.py -q`
Expected: PASS

- [ ] **Step 5: Commit:** `Door: a key is kept as a hash on its member (Q62 to Q66)`

---

### Task 3: Making and withdrawing a key on My account

**Files:**
- Create: `app/routes_door.py`
- Modify: `app/templates/account.html`, `app/routes_accounts.py` (`_account_page` passes the key's state), `docs/planning/04_interface.md`, `docs/code-map.md`
- Test: `tests/test_door_account.py`

**Interfaces:**
- Consumes: `graph_door.set_key`, `withdraw_key`, `set_write`, `key_state`; `door_keys.new_key`; `members.require_member`, `require_same_origin`.
- Produces: `POST /account/key` (make or replace), `POST /account/key/withdraw`, `POST /account/key/write` (form field `on`, `"1"` or `""`). Each needs a signed-in member and the same origin, and each answers 404 with the door off. `routes_door.door_on()` is the dependency that gives that 404.

**Proposed copy, for John to agree before it goes live** (then written into `04_interface.md` word for word):

> **Phone app key**
> A key lets an app on your phone read the database for you. It can only read until you let it post.
> [Make a key]
>
> After making one, once: "This is your key. Copy it into the app now. It will not be shown again."
> With a key: "You made a key on 9 December 2026." [Make a new key] [Withdraw the key]
> "A new key stops the old one working."
> Writing off: "This key can only read." [Let this key post statements]
> Writing on: "This key can post statements as you." [Stop this key posting]

- [ ] **Step 1: Write the failing tests** (the `member_app` fixture; `graph_door` functions replaced by fakes that record their calls)

```python
def test_the_section_is_absent_with_the_door_off(member_app): ...       # GET /account has no "Phone app key"; POST /account/key is 404
def test_making_a_key_shows_it_once(door_app):
    page = door_app.client.post("/account/key", headers=SAME_ORIGIN)
    key = re.search(r"oci_[\w-]{43,}", page.text).group()
    assert door_app.calls == [("set_key", "acct:ada", door_keys.key_hash(key))]
    assert key not in door_app.client.get("/account").text
def test_the_page_is_never_cached(door_app): ...                         # the response carries Cache-Control: no-store
def test_a_key_is_never_logged(door_app, caplog): ...                    # no log record holds the key or its hash
def test_writing_is_switched_on_and_off(door_app): ...                   # ("set_write", "acct:ada", True) then False
def test_withdrawing_calls_withdraw(door_app): ...
def test_each_post_refuses_another_site(door_app): ...                   # sec-fetch-site: cross-site gives RELOAD_AND_RETRY
def test_signed_out_goes_to_sign_in(door_app): ...
def test_the_section_says_form_never_card_and_has_no_dash(door_app): ...
```

- [ ] **Step 2: Run:** `.venv/bin/python -m pytest tests/test_door_account.py -q` and see FAIL.

- [ ] **Step 3: Implement.** The page that shows a new key is drawn by the POST itself (no redirect carrying the key, nothing in the address), through `routes_accounts._account_page` with `private=True`.

- [ ] **Step 4: Run** `.venv/bin/python -m pytest tests/test_door_account.py tests/test_wording.py tests/test_docs.py tests/test_seams.py -q`, expect PASS. Then open `http://localhost:8000/account` with `DOOR_ENABLED=true` in the local `.env`, make a key, reload, and see that it is gone from the page.

- [ ] **Step 5: Commit:** `Door: a member makes and withdraws a key on My account`

---

### Task 4: The endpoint answers a standard client

**Files:**
- Modify: `app/routes_door.py`
- Create: `app/door.py` (only `TOOLS = []`, `SERVER_INSTRUCTIONS` and `call()` raising `UnknownTool`, filled in by Tasks 5, 7 and 8)
- Test: `tests/test_door_mcp.py`

**Interfaces:**
- Consumes: `door_keys.bearer`, `key_hash`; `graph_door.member_by_key`.
- Produces: `POST /mcp`. `door.DoorMember(key: str, name: str, write: bool)`. `door.call(member: DoorMember, name: str, arguments: dict, *, site_url: str, request_id: str | None) -> str`, which raises `door.UnknownTool` or `door.Refused(message)`.

**Rules the tests pin** (from the protocol's transport, lifecycle and tools pages):

| Case | Answer |
|---|---|
| Door off | 404 |
| `GET /mcp` | 405 |
| No key, a wrong key, a withdrawn key | 401 with `WWW-Authenticate: Bearer`, checked before the body is read |
| `Origin` present and not this site's host | 403 |
| `MCP-Protocol-Version` present and not one of the three | 400 |
| Body is not JSON, or not a JSON-RPC 2.0 message | 400, error code `-32700` or `-32600` |
| A notification (no `id`), such as `notifications/initialized` | 202, empty body |
| `initialize` | `protocolVersion` as asked when it is one of the three, otherwise `2025-11-25`; `capabilities: {"tools": {}}`; `serverInfo: {"name": "open-collective-intelligence", "version": "0.4"}`; `instructions: door.SERVER_INSTRUCTIONS` |
| `ping` | `result: {}` |
| `tools/list` | `{"tools": door.TOOLS}` |
| `tools/call`, unknown tool | JSON-RPC error `-32602`, "Unknown tool: NAME" |
| `tools/call`, `door.Refused` | a result with `isError: true` and the sentence as one text item |
| `tools/call`, success | `{"content": [{"type": "text", "text": ...}], "isError": false}` |
| Any other method | JSON-RPC error `-32601` |
| An array of messages (allowed in `2025-03-26` only) | each answered in order, as an array; all notifications gives 202 |

Every answer with a body is `Content-Type: application/json`. No session id is issued. The endpoint reads no cookie and does not use `require_same_origin`. Body limit: 64 KB, over that 413.

`SERVER_INSTRUCTIONS = "Open Collective Intelligence is a shared database of issues, solutions and evidence that people have written. Use search_records before answering a question about it, and give the links it returns."`

- [ ] **Step 1: Write one failing test per row of the table,** plus `test_a_key_is_never_logged` and `test_the_member_a_key_names_is_never_an_administrator` (the `DoorMember` passed to `door.call` has no `admin` attribute even when the account is John's).

- [ ] **Step 2: Run:** `.venv/bin/python -m pytest tests/test_door_mcp.py -q` and see FAIL.

- [ ] **Step 3: Implement** `mcp(request)` as one route that parses, authenticates, and hands each message to a small `_answer(message, member, request) -> dict | None`.

- [ ] **Step 4: Run** the file again, expect PASS, and the whole offline set: `.venv/bin/python -m pytest -q -x -m "not live" && node --test tests/*.cjs`.

- [ ] **Step 5: Commit:** `Door: POST /mcp answers initialize, ping and tools/list`

---

### Task 5: Find the records that match a question

**Files:**
- Modify: `app/door.py`
- Test: `tests/test_door_tools.py`

**Interfaces:**
- Consumes: `search.question_query`, `graph_search.search_names`, `graph_search.search_posts`, `graph.post_structure`, `auth.KeyedLimit`, `auth.DailyLimit`.
- Produces: the tool `search_records` with one argument, `question` (text, required). `door.reads_per_key = KeyedLimit(200, 86400)`, `door.site_daily = DailyLimit(capacity=2000)`, `door.take_read(member_key) -> None`, which raises `Refused(LIMIT_REACHED)` and gives the per key use back when the site's limit refused it. `door.link(site_url, label, key) -> str`.

**What it returns,** as plain text, at most 3,000 characters, cut at a line end:

```
Issues:
- Affordable housing https://SITE/issues/affordable-housing
Solutions:
- Build more social housing https://SITE/solutions/build-more-social-housing
Evidence:
- Rent rose 30 percent in five years https://SITE/evidence/...
Statements:
- Ada Tester, 3 November 2026: Rents in my street have doubled since... https://SITE/issues/affordable-housing
- Anonymous, 5 November 2026: ...
```

At most 8 names across the first three groups in score order, and at most 5 statements, each cut to 200 characters. A statement's link is the first issue it claims, and it has none when it claims none. An empty group is left out. Nothing found: `NOTHING_FOUND = "Nothing in the database matches that question."`

`LIMIT_REACHED = "This key has reached today's limit. Please try again tomorrow."`

- [ ] **Step 1: Write the failing tests**

```python
def test_names_come_grouped_with_links_to_their_pages(stub_search): ...
def test_a_statement_links_to_the_issue_it_claims(stub_search): ...
def test_an_anonymous_statement_never_names_its_writer(stub_search):
    stub_search.posts = [{"id": "p1", "text": "Rents doubled.", "display_name": "Ada Tester",
                          "anonymous": True, "created_at": DAY}]
    out = door.call(MEMBER, "search_records", {"question": "rents"}, site_url=SITE, request_id=None)
    assert "Anonymous" in out and "Ada" not in out
def test_a_question_with_no_usable_words_finds_nothing(stub_search): ...   # "?", "", "the of and"
def test_the_answer_never_passes_3000_characters(stub_search): ...
@pytest.mark.parametrize("arguments", [{}, {"question": 7}, {"question": None}, {"q": "rents"}])
def test_a_malformed_call_gets_a_plain_sentence(arguments): ...            # Refused("Please give a question in words.")
def test_the_201st_read_of_a_day_is_refused_and_the_next_key_is_not(stub_search): ...
def test_a_read_the_site_limit_refuses_is_not_counted_against_the_key(stub_search): ...
def test_nothing_is_sent_to_the_language_model(stub_search, monkeypatch):
    monkeypatch.setattr("httpx.post", lambda *a, **k: pytest.fail("the door must not call out"))
    monkeypatch.setattr("httpx.Client", lambda *a, **k: pytest.fail("the door must not call out"))
    door.call(MEMBER, "search_records", {"question": "rents"}, site_url=SITE, request_id=None)
def test_the_three_definitions_fit_hanamis_budget():   # passes with one tool now, and guards the next two
    assert len(json.dumps(door.TOOLS)) <= 4096 and len(door.TOOLS) <= 4
```

- [ ] **Step 2: Run:** `.venv/bin/python -m pytest tests/test_door_tools.py -q` and see FAIL.

- [ ] **Step 3: Implement.** The tool's description, which a small model reads: `"Find issues, solutions, evidence and statements in the database that match a question. Returns names with links."`

- [ ] **Step 4: Run** the file, expect PASS.

- [ ] **Step 5: Commit:** `Door: find the records that match a question`

---

### Task 6: The early check with Hanami

This is a check, not code. It runs before the other two tools are built, because Part 3 rests on it. It needs the builder's go for the downloads (decision 5).

**Files:**
- Create: `docs/handoffs/2026-12-XX-hanami-check.md` (what was seen, with the date it was run)

- [ ] **Step 1:** Run the local site with `DOOR_ENABLED=true`, make a key, and connect the MCP Inspector (`npx @modelcontextprotocol/inspector`) to `http://localhost:8000/mcp` with the key as a bearer token. Expected: it initializes, lists `search_records`, and a call returns the text of Task 5.
- [ ] **Step 2:** Install the Android emulator and Hanami (check the package's SHA-256 against the release page before installing), and download one model.
- [ ] **Step 3:** In Hanami, add the door as an MCP server at `http://10.0.2.2:8000/mcp` with the key. Record: does it connect, does it list the tool, does it ask for confirmation, does the model call the tool for a typed question, and what it does with the answer.
- [ ] **Step 4:** If Hanami refuses plain `http` to that address, expose the local site over `https` with a tunnel for this check only, using a local database that holds nothing private, and record that.
- [ ] **Step 5: Write the handoff note and stop for the builder** if Hanami cannot connect or cannot list the tool. The scope says the next step for Part 3 is then agreed before any further work; Parts 1, 2 and 4 carry on.

---

### Task 7: Open one issue, solution or piece of evidence

**Files:**
- Modify: `app/door.py`
- Test: `tests/test_door_tools.py`

**Interfaces:**
- Consumes: `ask.issue_digest(key, cap=...)`, `ask.solution_digest`, `ask.evidence_digest` (each returns a `Digest` with `.text`, or None for an unknown key); `door.take_read`.
- Produces: the tool `open_item` with one argument, `link` (text, required): a link `search_records` returned. `ITEM_CHARS = 4000`.

A small model copies a link more reliably than a kind and a key, so the tool takes the link. Only this site's own `/issues/KEY`, `/solutions/KEY` and `/evidence/KEY` are read; the host must be the site's, or absent.

- [ ] **Step 1: Write the failing tests**

```python
def test_each_kind_of_link_opens_what_ask_reads_capped_at_4000(stub_digests): ...
def test_a_link_with_a_percent_encoded_key_is_read(stub_digests): ...
@pytest.mark.parametrize("link", ["", "https://evil.example/issues/x", "https://SITE/admin", "/issues/",
                                  "javascript:alert(1)", 12, "https://SITE/issues/a/b"])
def test_any_other_link_gets_a_plain_sentence(link): ...     # Refused("Please give a link that search_records returned.")
def test_an_unknown_key_says_so(stub_digests): ...           # Refused("Nothing in the database is at that link.")
def test_an_open_counts_as_a_read(stub_digests): ...
```

- [ ] **Step 2: Run** and see FAIL. **Step 3: Implement.** Description: `"Open one issue, solution or piece of evidence by a link that search_records returned."` **Step 4: Run,** expect PASS. **Step 5: Commit:** `Door: open one issue, solution or piece of evidence`

---

### Task 8: Post a statement

**Files:**
- Modify: `app/door.py`
- Test: `tests/test_door_tools.py`, `tests/test_live_door.py` (add), `tests/test_seams.py` (add)

**Interfaces:**
- Consumes: `payload.CardPayload`, `payload.resolve_payload`, `graph.candidates`, `graph.merge_post`, `members.posting_identity`, `auth.post_spacing`, `main.TEXT_MAX` and `main.WAIT_BEFORE_POSTING` (move both to `app/pages.py` if importing `main` from `door` makes a circle).
- Produces: the tool `post_statement`. `door.posts_per_key = KeyedLimit(20, 86400)`.

**Arguments:** `text` (required, the statement as the person wrote it), `issue` (text), `solutions` (list of text), `evidence` (list of text; an item that is an http or https link is kept as the link), `anonymous` (true or false). Only `text` is required.

**What it does:**
1. With writing off for this key: `Refused("This key can only read. Let it post from My account on the website.")`.
2. Empty or over `TEXT_MAX`: a plain sentence.
3. With `issue`, `solutions` or `evidence` given, build a `CardPayload` (each solution `for_issue` the issue and stance `none`; each piece of evidence `about` the issue and stance `supports`) and resolve it exactly as `main.post_card` does. Rows the resolver drops come back as `Refused("Please check the form: ...")` naming them, and nothing is saved.
4. With none given, the statement is saved as written (`ResolvedPayload()`), to be completed on the website. This is the fallback route of Part 3.
5. The write is `graph.merge_post(..., source="door", one_stance=settings.accounts_enabled)` with no checks and no place. The identity is `posting_identity(member, anonymous)`.
6. Limits in this order: the key's 20 a day, then the 20 seconds between posts shared with the website. A refused or failed post gives both back.
7. It returns `"Added to the database. " + link`, the link being the first issue's page, or the site's home when there is none.

- [ ] **Step 1: Write the failing tests**

```python
def test_a_key_that_can_only_read_cannot_post(stub_write): ...
def test_a_statement_with_a_form_is_resolved_and_written_as_a_door_post(stub_write):
    door.call(WRITER, "post_statement", {"text": "Rents doubled.", "issue": "Affordable housing",
              "solutions": ["Build more social housing"], "evidence": ["https://example.org/rents"]},
              site_url=SITE, request_id="r1")
    (args, kwargs), = stub_write.writes
    assert kwargs["source"] == "door" and kwargs["checks"] is None and kwargs["place"] is None
    assert args[0] == WRITER.key
def test_a_statement_with_no_form_is_saved_as_written(stub_write): ...
def test_anonymous_hides_the_name_and_keeps_the_account(stub_write): ...
@pytest.mark.parametrize("arguments", [{}, {"text": ""}, {"text": 5}, {"text": "x" * (TEXT_MAX + 1)},
                                       {"text": "ok", "solutions": "not a list"},
                                       {"text": "ok", "evidence": [{"a": 1}]}])
def test_a_malformed_post_gets_a_plain_sentence_and_writes_nothing(stub_write, arguments): ...
def test_the_21st_post_of_a_day_is_refused(stub_write): ...
def test_a_second_post_inside_20_seconds_is_refused_and_a_failed_write_gives_its_turn_back(stub_write): ...
# tests/test_seams.py
def test_a_door_post_writes_its_edges_through_write_payload(monkeypatch): ...   # as the existing seam test does for /api/posts
# tests/test_live_door.py
def test_a_door_post_is_listed_edited_and_deleted_like_any_other(live_graph, member): ...
```

- [ ] **Step 2: Run** and see FAIL. **Step 3: Implement.** Description: `"Post a statement to the database, with the issue, solutions and evidence it names. Only the text is required."` **Step 4: Run** the offline and live sets, expect PASS, and `test_the_three_definitions_fit_hanamis_budget` still passes with all three tools. **Step 5: Commit:** `Door: post a statement, as written or with its form`

---

### Task 9: The description of the door, and Part 1's finish

**Files:**
- Create: `docs/door.md`
- Modify: `docs/operators-guide.md`, `docs/code-map.md`, `.env.example` (`DOOR_ENABLED`), `CLAUDE.md` (the Deploy section names the switch). `render.yaml` is left as it is, as `CLAUDE.md` says: the switch is set in the Render dashboard only.
- Test: `tests/test_docs.py` (add)

- [ ] **Step 1: Write** `test_the_door_is_described`: `docs/door.md` names the address (`/mcp`), the three tools with their arguments, how a key is made and withdrawn, the limits, the three protocol versions, and that nothing is sent to a language model; the operators' guide has a "Phone app key" part in plain words that says "form" and never "card".
- [ ] **Step 2: Write both documents.** `docs/door.md` is one page, for a developer connecting another app. The guide's part is for John.
- [ ] **Step 3: Run everything:** `.venv/bin/python -m pytest -q -x -m "not live" && node --test tests/*.cjs`, then the live set against port 7688. Expected: PASS.
- [ ] **Step 4: Part 1's finish, from the standard test client.** With the MCP Inspector against the local site: find, open the first link it returns, and post a statement with writing on. Then withdraw the key on My account and see the Inspector's next call refused with 401. Save the Inspector's three results in `docs/handoffs/` as the evidence for John.
- [ ] **Step 5: Commit:** `Door: its written description, and the guide`. Open a pull request from `v0.4-door` to `main` and stop. It is merged only on the builder's word, and merging switches nothing on.

---

### Task 10: Part 2, the trial harness

**Files:**
- Create: `scripts/model_trial.py`, `tests/test_model_trial.py`, `tests/fixtures/trial_statements.json` (John's five), `tests/fixtures/trial_questions.json` (the agreed set)
- Modify: `docs/code-map.md`

**Interfaces:**
- Produces: `python -m scripts.model_trial --model NAME --site http://localhost:8000 --key-file PATH --out runs/NAME.json`. It needs a site on this machine (it refuses any other host) and a model server that speaks the OpenAI chat format with tools (Ollama's does).
- `run_statement(chat, tools, statement) -> dict` and `run_question(chat, tools, question) -> dict`, each taking `chat(messages, tools) -> message` so tests can pass a fake.
- Saved for each statement: the tool calls the model made, the arguments of its `post_statement` call, the door's reply, seconds taken. For each question: the tool calls, the final answer, the links it gave, seconds taken.

- [ ] **Step 1: Check that the models can be run.** Find LFM3 Omni for Ollama or as a GGUF file, confirm its license allows this use, and confirm it accepts tool definitions. The other two are in decision 6 above, agreed with John; check each the same way. If LFM3 Omni cannot be run on a computer, stop for the builder.
- [ ] **Step 2: Write the failing tests** with a fake `chat`: a model that calls `post_statement` once has its arguments saved; a model that answers without calling any tool is saved as such (not an error); a model that loops is stopped after 6 tool calls; a model that returns malformed arguments has the door's sentence saved; the script refuses a site that is not on this machine.
- [ ] **Step 3: Implement,** then run the tests, expect PASS.
- [ ] **Step 4: One run for each model, each on a fresh database.** For each model: wipe the local trial database (its own Docker container and port, never 7687), load the seed, start the site, make a key with writing on, run the script. The prototype's own run is made the same way through `scripts/cards.py` and `scripts/asks.py` on the same statements and questions.
- [ ] **Step 5: Commit** the script, the tests and the fixtures. The runs themselves stay out of the repository.

---

### Task 11: Part 2, the comparison document

**Files:**
- Create: `scripts/trial_report.py`
- Modify: `docs/code-map.md`

- [ ] **Step 1:** `python -m scripts.trial_report runs/*.json --out comparison.html` lays out, for each statement, the form each model filled in beside the prototype's, and for each question, each answer beside the prototype's, with the time taken. A fake pair of runs in the test gives a page that holds every statement, every question and every model's name.
- [ ] **Step 2:** Read all of it and write the short note by hand: which model does best, where each falls short, and whether any fills in the form well enough for Part 3's first route. Note for each model whether it runs in Hanami.
- [ ] **Step 3:** Print to PDF and send to John through the builder. Part 3's model is chosen from this.

---

### Task 11A: The emulator check, each model inside Hanami

Added 11 December 2026. Tasks 10 and 11 try the models on a computer, through the door's tools. This task tries the same models where Part 3 will use them: in Hanami, in the emulator `oci_hanami`, against the local site. It needs no statements from John, so it can run before Task 10. What was learned on 10 December with LFM3 Omni is in `docs/handoffs/2026-12-10-inspector-and-hanami-check.md` and is the first row of this task's table.

**Files:**
- Create: `docs/handoffs/<date>-emulator-model-check.md` (the results; no runs, keys or pictures in the repository)
- Modify: nothing in `app/`. If a model needs the search address to answer differently, stop for the builder: the wording is held by `tests/test_door_search.py`.

**Rules for every step:** the local site and the local test database only, a key made on a local test account, `example.org` addresses, and the same Hanami version for all three models (v0.36.0, the one the 10 December runs used) so the rows can be compared. Each download is named to the builder first (file, source, size) and waits for the builder's go. Speed in an emulator says nothing about a phone and is not compared.

- [ ] **Step 1: Get each model into Hanami.** LFM3 Omni 2B (Q4_K_M) is there. Add LFM3-1.7B (Q4_K_M, from Liquid's own GGUF repository) and Gemma 4 E4B (Google's own 4 bit GGUF; record its SHA-256). Gemma's file is about 5.2 GB, so first raise the emulator's data partition above 8 GB and its memory above 6 GB, and note both figures. Load each through Settings, Model. Note whether it loads, how much memory the emulator needs, and whether a plain chat answer comes back.
- [ ] **Step 2: Ask through the search address.** Hanami's Search setting points at `GET /mcp/search` with the key, and the door's MCP server is removed, as on 10 December. The same five questions the database holds something on, three runs each, then the two it holds nothing on (unicorns, football hooligans), three runs each. For each run note: was an answer written, how many searches, did the answer use what the database holds, did it add the model's own knowledge, were the links shown. LFM3 Omni's row is already there: 19 written in 19, and the nothing held case unreliable.
- [ ] **Step 3: Does Hanami read the model's tool calls at all?** Hanami's documents describe Liquid's own formats and plain JSON only. For Gemma, look at the Trace panel on a question that should search. If the model asks for a search in a form Hanami does not read, record "loads in Hanami, cannot use the door there" and stop this task for that model. It stays in Tasks 10 and 11, with that note beside it.
- [ ] **Step 4: Write through the door's tools.** Add the door as an MCP server with a key that may post. Three seed style statements, one run each: does the model call `post_statement`, what does it put in each field, does Hanami's approval form show it correctly, does the post arrive in the local database. On 10 December LFM3 Omni put the whole sentence in one field; record the same for the others.
- [ ] **Step 5: Both set at once.** With the Search setting and the MCP server both on, ask one question and write one statement. Note which route the model takes for each. On 10 December LFM3 Omni took the MCP tool for a question and stopped at the approval form. If no model can hold both, Part 3's setup steps (Task 12) need a way round it, and that is a decision for the builder before Task 12. Found on 12 December 2026: no model can, because Hanami stops every MCP tool at its approval form. The way round is on the branch: `POST /mcp/post`, the door with `post_statement` alone, beside the Search setting. It is kept, on the builder's word of 12 December 2026 to build by best practice. With it LFM3 Omni did both (`docs/handoffs/2026-12-11-emulator-model-check.md`).
- [ ] **Step 6: Write the results** as one table, a row a model, in the handoff note, with what the emulator could not show. Carry "runs in Hanami: yes, no, or loads but cannot use the door" into Task 11's note for each model.
- [ ] **Step 7: Once John's questions are agreed,** repeat Step 2 with them for the models still standing, so Part 3's choice rests on his questions and not only on the five from 10 December.
- [x] **Step 8 (12 December 2026, Hanami 0.39.0 with LFM3 Omni: no difference from 0.36.0 in the settings or in asking and posting; the emulator note has the runs): Before Task 12,** run Step 2 once more for the chosen model on Hanami's newest release, since the setup steps will send John there. A difference from the v0.36.0 row is recorded and goes to the builder.

---

### Task 12: Part 3, the setup steps

**Files:**
- Create: `docs/phone-setup.md`
- Test: `tests/test_docs.py` (add: plain words, "form" never "card", no dash)

- [x] **Step 1 (12 December 2026, `docs/phone-setup.md`; the pictures are of Hanami's settings, an answer and the approval form, and the install and download steps have none yet):** Write the steps from what Task 6 showed, with a picture of each screen from the emulator: installing Hanami, downloading the model once over Wi-Fi, making a key on My account, entering the address and the key, asking a first question, and switching writing on before a first statement.
- [x] **Step 2 (12 December 2026; Hanami's data wiped, steps 3, 5, 6 and the two first tries followed; two steps fixed; the install, the download and making the key on the phone itself were not followed):** Follow the steps from nothing in a fresh emulator, exactly as written, against the local site. Fix every step that was not enough.
- [ ] **Step 3:** In the emulator, with the model and the settings Task 11A found to work, check Ask (a typed and a spoken question, with the links shown) and Write by both routes: the model fills in the form and the app asks for approval; and the statement sent as written, then completed on the website. Note what the emulator could not show.

---

### Task 13: Switching the door on at the live site

**This task is production. It starts only on the builder's word, after Tasks 1 to 12 are green, and each step is followed by a read-back.**

- [ ] **Step 1:** Merge the pull request from Task 9. Read back: the deploy is green on Render, `scripts/smoke.py` passes, and `POST /mcp` on the live site answers 404 (the door is still off).
- [ ] **Step 2:** John agrees to the My account copy.
- [ ] **Step 3:** The builder sets `DOOR_ENABLED=true` in the Render dashboard (the `readback` skill's checklist). Read back: `POST /mcp` with no key answers 401, and My account shows "Phone app key".
- [ ] **Step 4:** From the MCP Inspector with a key made on the builder's own account, writing off: one find and one open. Read back the two results. No post is made at the live site by the builder.
- [ ] **Step 5:** Withdraw that key. Read back: the Inspector's next call is refused with 401.
- [ ] **Undo:** unset `DOOR_ENABLED`. Keys stay stored and stop working, and no page changes.

---

### Task 14: Part 3, on John's phones

- [ ] **Step 1:** Send John `docs/phone-setup.md`. He sets up the OnePlus 11 and the Galaxy S26 himself.
- [ ] **Step 2:** John asks three of the agreed questions on each phone and writes one statement by each route. For each he notes the seconds from sending to the answer.
- [ ] **Step 3:** Record the times and anything that went wrong in `docs/handoffs/`, fix what is ours to fix, and note what belongs to Hanami or to the model.

---

### Task 15: Part 4, the introduction sheet

**Files:** kept outside this repository until John has agreed the words; the final PDF and its source then go where John wants them.

- [ ] **Step 1:** Take the words from the project's own descriptions: `README.md`, `ROADMAP.md`, `app/guiding/purpose.txt` and the About page. Nothing is claimed that the prototype does not do today.
- [ ] **Step 2:** Take pictures of the prototype in use from the local site with seed data: Home with a statement being written, a filled in form, an issue page, an answer with its sources, and a phone asking a question.
- [ ] **Step 3:** Lay out two sides at US Letter size (John prints in the United States). Side one catches the eye and says what it is in one sentence. Side two shows what it already does and how to try it.
- [ ] **Step 4:** Write the same content as plain text for an email.
- [ ] **Step 5:** Two rounds of changes with John, each taken as one list.

---

## Order of work

Tasks 1 to 5, then the Hanami check (6), then 7 to 9: Part 1. Task 15 can run beside any of them, since it shares no files. Tasks 10 and 11 need Part 1 and John's statements. Task 11A (the emulator check) needs Part 1 only, so its Steps 1 to 6 can run while John's statements are awaited; its Step 7 needs his questions. Tasks 12 to 14 need the model chosen in Task 11, among those Task 11A showed Hanami can use.
