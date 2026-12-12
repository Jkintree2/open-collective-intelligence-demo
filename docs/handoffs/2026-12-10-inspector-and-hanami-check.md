# v0.4: the standard test client, and the early check with Hanami (10 December 2026)

Two checks that were waiting for downloads were run on 10 December 2026, both against a local site on port 8004 with `DOOR_ENABLED=true`, the seed loaded into the disposable database on port 7688, and one local test account. Nothing was run against the live site, and `main` is unchanged.

Branch `v0.4-door` is pushed and pull request 94 is open against `main`. It is not merged.

## Part 1's finish: the three actions from the MCP Inspector (Task 9, Step 4)

The client was the MCP Inspector from npm (`npx @modelcontextprotocol/inspector`, which prints version 2.13.0), in its command line mode, over the Streamable HTTP transport, with the key as a bearer token. Its web page was not used.

| Step | What the Inspector returned |
|---|---|
| `tools/list` with `--strict` | The three tools, `search_records`, `open_item`, `post_statement`, 1,318 bytes, and no complaint about their schemas. |
| `search_records`, "What can be done about climate change?" | `Issues:` Global climate coordination with its link, and `Statements:` one seed statement with its link. `isError` false. |
| `open_item` on that link | The issue as one JSON object, 2,118 characters: 1 issue, 1 solution, 2 pieces of evidence, 3 statements. `isError` false. |
| `post_statement` while the key could only read | "This key can only read. Let it post from My account on the website." `isError` true. |
| `post_statement` after "Let this key post statements" on My account | "Added to the database." with the issue's link. The statement showed on the issue's page under the account's name, with Edit and Delete. |
| A second `post_statement` straight after | "Please wait a moment before posting again." `isError` true. |
| Any call after "Withdraw the key" on My account | The Inspector reported `auth_required`. The same key with curl got 401. |

So the scope's finish line for Part 1 is met locally: the three actions work from a standard MCP test client.

## The early check with Hanami (Task 6)

**What was installed.** The Android emulator 37.3.10, platform tools 37.0.3 and the Android 14 system image for arm64 (`default`, revision 4), all from Google's own repository, each matching the SHA-1 Google lists. Hanami v0.36.0 (`Hanami-v0.36.0-arm64-v8a-cpu.apk`) from its release page, matching the SHA-256 the release lists. The model LFM3-Omni-2B, 4 bit (`LFM3-Omni-2B-Q4_K_M.gguf`, 1.1 GB), from Liquid AI's page on Hugging Face, matching the SHA-256 listed there. Its projector file was downloaded and not loaded, so the model ran as text only. The emulated phone had 6 GB of memory. About 2.6 GB was downloaded in all.

No Java is installed on this computer, so the emulated phone was set up by hand (two small settings files) and not with Google's `avdmanager`.

**What was seen, step by step.**

1. **The address.** Hanami's own documents and source say plain `http` is allowed only to `127.0.0.1` and `localhost`. So `http://10.0.2.2:8004/mcp`, the address the plan names, was not tried. Instead `adb reverse tcp:8004 tcp:8004` made the emulated phone's own port 8004 reach the local site, and the address entered was `http://localhost:8004/mcp`. No tunnel was needed. On a real phone the live site is `https`, which Hanami accepts.
2. **Adding the server.** Settings, Advanced, "MCP Servers", "Add MCP server": a name, the address, and the key in "Optional Bearer token / API key". Saved without complaint.
3. **Does it connect and list the tools?** Yes. "Sync tools" answered "Synced 3 tool(s) from OCI." The site's log shows `initialize` 200, `notifications/initialized` 202, `tools/list` 200, and one `GET /mcp` answered 405, which Hanami took in its stride. Hanami sends no `Origin` header.
4. **Does the model call a tool for a typed question?** Not for a bare question. "What can be done about climate change?" was answered from the model's own knowledge, with no tool call. "Search the database: what can be done about climate change?" did make it call `search_records` with the question, in about 10 seconds.
5. **Does it ask for confirmation?** Yes, every time. A card shows the tool, the server, the address and the arguments, with Reject and Approve.
6. **What it does with the answer.** After Approve, the door's text is shown on the card, links included. **The model does not then write an answer from it.** The chat's reply stays "Action ready: MCP tool. Review and approve above." A follow up, "What did the search find? Answer in two sentences and give the link.", got a made up summary and a made up link, so the door's text had not reached the model. Hanami's source agrees: a tool that needs approval ends the turn, and every MCP tool needs approval.
7. **Posting.** With posting switched on for the key, "Post this statement to the database about the issue Global climate coordination: Schools should teach how carbon pricing works." made the model call `post_statement`. The card showed the text correctly, but the model put the whole sentence into `issue` as well ("Global climate coordination: Schools should teach how carbon pricing works."). After Approve the door answered "Added to the database." with a link, and so made a new issue with that long name. The approval card is where a person would catch this.

`open_item` was not tried from Hanami.

**What this means for Part 3.** Hanami connects to the door, lists its tools and calls them with approval, so Part 3 is not blocked at the door. Two things do not match the scope's words for Part 3 and are for the builder to decide before Task 12:

* **Ask.** The scope says the phone fetches matching records and its model writes the answer. In Hanami v0.36.0 the person sees the matching records and their links on the card, and the model writes nothing from them.
* **Asking in the first place.** The model reaches for the door only when the question says to search the database.

Hanami is changing fast (four releases on 9 and 10 December 2026), so both may differ in a later version.

**What the emulator could not show.** Speed on a phone, spoken questions, and the OnePlus 11 and Galaxy S26 themselves.

## A second route for Ask: Hanami's Search switch (tried the same day)

Hanami has a second way to reach a site: Settings, "Web search", SearXNG, with an address and an optional bearer token. Read in its source at v0.36.0 and then run: it sends `GET <address>?q=<words>&format=json` with `Authorization: Bearer <token>`, reads `results[]` with `title`, `content` and `url`, keeps the first five, gives them to the model, and lists them under the answer as [1], [2]. Plain `http` is allowed to `localhost`. A search needs no approval, and the model writes its answer from what comes back.

To try it without touching the site, a small script outside the repository answered at `http://localhost:8014/search`. For each search it called the door's own `search_records` and then `open_item` with the key Hanami sent, and returned one result for the issue (its solutions with their counts, and its evidence) and up to four of its statements.

* "Test search" in Hanami connected, with the key.
* With the door's MCP server also added, the model called the MCP tool `search_records` and stopped at the approval card as before. The search route was only used after the MCP server was removed from Hanami. So the two compete for a question.
* With only the search route, and results that were one short line each, one run in three gave a written answer, mostly from the model's own knowledge.
* With the fuller results, three questions in four got an answer written from the database's own statements and solutions, with the issue's link listed under it, in 8 to 14 seconds in the emulator. "Why do some people want a global carbon tax?" was answered from the seed statements both times it was asked. "What does the database say about world government?" named the three solutions under that issue.
* "What can be done about climate change?" came back with no text in most runs, each time after the model had searched twice with its own keywords.
* **Why the answer was empty** (from Hanami's Trace panel and its source). Hanami allows two searches a turn. When the model asks for a third, Hanami tells it to answer in plain words and runs it once more. The model then writes yet another search request in place of an answer, Hanami strips that from what it shows, and nothing is left. So an empty answer means the model was not satisfied by two searches.
* **What stopped it.** A sentence in the first result saying the results were complete changed nothing (two searches every time, two empty in four). Putting each proposed solution first, as its own result with its counts and the statement that proposed it, did: thirteen runs over four questions, one search each, thirteen written answers. The script as it stood is kept beside the repository.
* The answers still mix in the model's own general knowledge beside what the database holds, and cite the database's link for both.
* The model does not send the question as typed. It sends keywords of its own ("global carbon tax supporters arguments").

So Part 3's Ask looks reachable in Hanami as John has it, through one more read only address on the site that answers in this shape, with posting left on the MCP door. That address is not built and is not in the agreed scope's three actions. How it shapes its results decides whether the model answers at all, so it wants its own tests with a real model. All for the builder to decide. The MCP server was left removed in the emulator's Hanami.

## The search address, built into the door (the same day, on the builder's go)

`GET /mcp/search?q=` is now on the branch, behind `DOOR_ENABLED` like the rest: the same key, read only, one read a search, at most five results. `app/door_search.py` makes the results, `app/routes_door.py` answers the address, `tests/test_door_search.py` and one live test hold it, and `docs/door.md` describes it. All tests pass: 1,828 offline, 198 live, 171 page scripts. The throwaway script is no longer running.

Tried from Hanami in the emulator, with its Search switch set to `http://localhost:8004/mcp/search` and the key as the bearer token:

* **The wording matters as much as the order.** The first build kept the order (solutions first) but used shorter words ("Solution: ...", "A solution proposed for the issue ..."). Four answers in ten came back empty. With the script's own wording ("Solution proposed in the database for ...", "People using <the site's name> proposed this solution: ...") 19 answers in 19 were written, over five questions the database holds something on. The tests now hold the words as well as the order.
* **When the database holds nothing** the list is empty. Asked about unicorns, the model said three times in three that it found nothing. Asked about football hooligans, it showed nothing twice in two. A result that said "nothing found" in words was tried in two wordings and was worse: one written answer in nine. So this case is not solved.
* A question that matches only a statement now gets that statement among the five, and "Should cities plant street trees?" was answered from it, citing it.
* The answers on climate still mix the model's own general knowledge with what the database holds.
* The site's name in the results comes from `SITE_NAME`.

Not done: Write through Hanami still needs the MCP server set up beside the Search switch, and with both set the model picked the MCP tool for questions. How the two live together is not tried.

## Where things are

* Pictures of the Hanami screens and the Inspector's saved results are kept beside this repository, not in it.
* The Android tools are in the user's `Library/Android/sdk`, the Hanami package and the model in `Library/Android/hanami`, and the emulated phone is named `oci_hanami`.
* The local site (launch entry `oci-door`), the container `oci-neo4j-test` and the emulator were left running at the end of the session. The database holds the seed, the test account, and two statements posted through the door.
* The `._` files inside `.git/objects/pack` are still there and still make git print "non-monotonic index" errors.

## Still open

* The builder's word on the choices listed in `2026-12-10-v04-door-built.md` ("Choices made while building" and "After the branch review").
* What Part 3's Ask should be, given point 6 above and the Search switch route.
* John's yes on the My account copy and the two sentences an app may read.
* John's five test statements, for Part 2.
* Pull request 94 is merged only on the builder's word.

## Restart prompt

> You are picking up v0.4 of the Open Collective Intelligence prototype. Part 1 is built on branch `v0.4-door` (pull request 94, open, not merged) and its finish line was met locally with the MCP Inspector. The early check with Hanami was run in an emulator.
>
> 1. `git checkout v0.4-door`. Read `docs/handoffs/2026-12-10-inspector-and-hanami-check.md`, then `docs/handoffs/2026-12-10-v04-door-built.md`, then `docs/planning/PLAN_v0.4.md`.
> 2. Clear the drive's stray files with `find . -name '._*' -not -path './.venv/*' -not -path './.git/*' -delete`, then run `.venv/bin/python -m pytest -q -m "not live"` and `node --test tests/*.cjs` and see them green before changing anything.
> 3. Ask the builder what is listed under "Still open", one message, short.
> 4. Then carry on with the plan in its order: Tasks 10 and 11 (Part 2) once John's statements are in, Task 15 (the sheet) whenever there is a gap. Task 12 waits for the model chosen in Task 11 and for the builder's decision on Part 3's Ask.
>
> Rules that hold throughout: build and test only against the local Docker databases; never push to `main`, merge, or set anything at the live site without the builder's word in that session; every push to `main` deploys; `render.yaml` is not edited; copy a member reads is John's, says "form" and never "card", and has no dashes; nothing personal to the builder goes in the repository.
