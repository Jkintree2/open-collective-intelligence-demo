# v0.4: the emulator check of each model inside Hanami (11 and 12 December 2026)

Task 11A of `docs/planning/PLAN_v0.4.md`, begun. Everything ran against the local site on port 8004 with `DOOR_ENABLED=true`, the disposable database on port 7688, the local test account and its local test key. Nothing was run against the live site, and `main` is unchanged.

John agreed the two other models by email on 11 December 2026: LFM3-1.7B and Gemma 4 E4B.

## What was downloaded

Both from Hugging Face, from each maker's own page, and each matching the size and SHA-256 listed there. They are kept beside this repository, not in it.

| File | From | Size | SHA-256 |
|---|---|---|---|
| `LFM3-1.7B-Q4_K_M.gguf` | Liquid AI's `LFM3-1.7B-GGUF` | 1,099,627,808 bytes | `3793e1e6e2266919d6e015287221b41100175a98eddaba92e111aed3b05c93c4` |
| `gemma-4-E4B_q4_0-it.gguf` | Google's `gemma-4-E4B-it-qat-q4_0-gguf` | 5,154,941,280 bytes | `676c35070db6dbe52f93e9c864ee0fba4eddea94b9c875d9cb10daff453fbaee` |

Google does publish its own GGUF for Gemma 4 E4B, so no community file is used.

## What was run

Hanami v0.36.0 in the same emulated phone as on 10 December (6 GB of memory, 8 GB of storage). LFM3-1.7B was added through Settings, "Open model from storage", and loaded without complaint. Hanami labels it "LFM3 1.7B". Gemma was tried after it; see "Gemma 4 E4B" below.

The run counts in the first table below are smaller than Step 2 of the task asks for. That was a first pass. The full counts, run on 12 December, are under "Step 2 in full".

## Step 2: Ask through the search address (Search on, no MCP server)

Whether a search was made was read from the site's own log and from the links Hanami lists under an answer.

| Question | LFM3-1.7B | LFM3 Omni 2B, same day |
|---|---|---|
| "Why do some people want a global carbon tax?" | 4 runs, no search in any. Answered from its own knowledge, 13 to 16 seconds. | 2 runs, searched both times, answered with the database's link. |
| "What can be done about climate change?" | 3 runs, no search in any. Own knowledge. | 2 runs, searched both times, links listed. |
| "Should cities plant street trees?" | 2 runs. One searched and quoted the database's statement. The other answered from its own knowledge with a "[1]" and no link under it. | 2 runs, searched both times, answered in one sentence from the statement. |
| "What does the database say about world government?" | 2 runs, searched both times, answered from the database: named the issue and its solutions with their counts. | Not run today. |
| "Search the web: why do some people want a global carbon tax?" | 2 runs, searched both times, answered from the database's statements. | Not run today. |
| "What does the database say about unicorns?" (nothing held) | 2 runs, said both times that it found nothing. | Not run today. |

So the difference between the two is in deciding to search. LFM3 Omni searches for a plain question. LFM3-1.7B answers a plain question from its own knowledge and searches only when the question names the database or says to search. When it does search, it writes its answer from what the database holds.

## Step 2 in full (12 December 2026)

Search on, no MCP server, each question in a fresh chat, three runs each. Each run was marked in the site's own log, so the searches counted are the ones the site answered. The five questions the database holds something on, then the two it holds nothing on.

| Question | LFM3 Omni 2B | LFM3-1.7B |
|---|---|---|
| "What can be done about climate change?" | 3 written, 1 search each, links shown. The database's solution beside the model's own knowledge. | 3 written, no search. Own knowledge only. |
| "Why do some people want a global carbon tax?" | 3 written, 1 search each, link shown. General reasons, with the database's link. | 3 written, no search. Own knowledge only. |
| "What does the database say about world government?" | 3 written, 1 search each, 4 links. From the database: the issue and its solutions with their counts. | 3 written, 1 search each, 4 or 5 links. From the database, the same. |
| "How could countries be made to keep their climate promises?" | 3 written, 1 search each, links shown. Built on the database's solution. | 3 written, no search. Own knowledge only. |
| "Should cities plant street trees?" | 3 written, 1 search each. One sentence from the statement, citing it. | 3 written. 2 searched once and quoted the statement. 1 did not search. |
| "What do people say about unicorns?" (nothing held) | 2 searches each, both empty. 2 said it found nothing. 1 wrote nothing at all. | 3 written, no search. Told the folklore of unicorns from its own knowledge. |
| "What should be done about football hooligans?" (nothing held) | 2 searches each. The first found nothing. The second, in the model's own other words, came back with five results on "Enforcement of international law". No answer was written in any of the 3: only that list of links was shown. | 3 written, no search. Own knowledge only. |

In all:

* **LFM3 Omni:** 15 written answers in 15 on what the database holds, one search each, the links shown every time. On what it holds nothing on: 2 honest "found nothing" in 6, 1 empty, and 3 that showed links to something unrelated with no answer.
* **LFM3-1.7B:** 15 written answers in 15, but only 5 of them after a search (the question that names the database, and street trees twice). The other 10 came from its own knowledge with no link. On what the database holds nothing on it never searched and never said so: 6 answers in 6 from its own knowledge.

So LFM3 Omni is the one that looks in the database for a plain question. LFM3-1.7B writes more readily but, asked plainly, answers as if there were no database.

**Something found on the way: one shared word is enough for a find.** The football hooligans runs show it. The search behind the door looks for any of the question's words, as Ask on the website does. There a larger language model then judges what it was given. Here the small one is handed the result as it is. Asked afterwards for "football hooliganism law enforcement", the search address returned the solutions under "Enforcement of international law", so one word in common was enough. On 11 December a question about homelessness in St. Louis came back with "Need for supreme law above nations" in the same way. Asking that a find hold more than one of the question's words would stop this, and might also cost some of the finds that work today, so it would need the whole set run again. Not changed: the search address's answers are the builder's to decide (Task 11A, "Files").

## Step 4: Write through the door's tools

The door was added back as an MCP server in Hanami ("Synced 3 tool(s)"). Each statement was typed after the words "Post this statement to the database:".

| Statement | Model | What the approval form showed |
|---|---|---|
| "Cities should add protected bike lanes to cut traffic deaths. A Dutch study found fewer injuries on streets with separated lanes." | LFM3 Omni | `text` as typed. `issue`: traffic deaths. `solutions`: Add protected bike lanes. `evidence`: the sentence about the Dutch study. |
| The same | LFM3-1.7B | `text` as typed. `issue`: "traffic safety / bike lanes". `solutions`: Add protected bike lanes. `evidence`: the sentence about the Dutch study. `anonymous`: false. |
| "Homelessness in St. Louis keeps growing. The city should convert empty office buildings into housing." | LFM3-1.7B, twice | `text` as typed. `issue`: homelessness. `solutions`: convert empty office buildings into housing. No evidence, and the statement gives none. |

Approve was tapped once, on the last. Hanami showed "Action complete", and the search address then returned the new solution under the issue Homelessness and the statement, under the test account's name. So a statement written in Hanami with LFM3-1.7B arrives in the local database with its issue and solution filled in.

On 10 December LFM3 Omni had put a whole sentence into `issue`. That statement had named an issue already in the record inside the instruction. With a statement of the plain kind above it did not.

A statement typed with no instruction ("I think the world needs a global carbon tax, because ...") was not posted by LFM3-1.7B. It searched and replied in the chat, agreeing and citing the database.

## Step 5: Search and the MCP server both on

| Typed | LFM3 Omni | LFM3-1.7B |
|---|---|---|
| A plain question | Called the MCP tool `search_records` and stopped at the approval form, as on 10 December. No answer is written. | Answered from its own knowledge. No tool, no search. |
| "Post this statement to the database: ..." | Called `post_statement`. | Called `post_statement`. |

So with both on, neither model does Ask and Write well together as Hanami v0.36.0 stands: LFM3 Omni loses its written answers, and LFM3-1.7B does not look in the database for a plain question either way.

## Step 5 again: a way for Ask and Write to live together (12 December 2026)

Why the two competed was read from Hanami's own source (its v0.39.0, where nothing that matters here differs from v0.36.0). Every MCP tool call waits for the person's approval, no setting skips or remembers it, and when the form appears the turn ends: the language model gets no turn afterwards to write an answer. Its own web search runs with no approval and hands the results back to the model. And Hanami reads nothing of ours but each tool's name, description and fields: not the door's opening instructions, and no prompts. So in Hanami a question can only be answered through the Search setting, and an MCP tool that reads only gets in its way.

So a third address was built on the branch, `POST /mcp/post`: the same door, listing `post_statement` alone. Hanami was set with Search at the search address and that one address as its only MCP server ("Synced 1 tool(s)"). LFM3 Omni, fresh chat each time:

| Typed | With the tool's usual description | With a sharper description |
|---|---|---|
| A plain question | 2 in 2 searched and wrote an answer with links. | 10 in 10 searched. 9 wrote an answer, 1 showed only the links. |
| "Post this statement to the database: ..." | 5 in 5 opened the form. | 6 in 6 opened the form. |
| A statement beginning "I think ...", no instruction | 0 in 3 posted. It searched and replied in the chat. | 4 in 4 opened the form. |
| A statement with no "I think", no instruction (two statements) | 0 in 1 posted. | 0 in 7 posted. Six searched and replied in the chat. One wrote nothing. |

So with the posting address **Ask and Write work together for LFM3 Omni**: a question is answered from the database, and a statement that begins with the instruction is put in the form for approval. The sharper description was then given one more sentence, below, and that is the one now on the branch for that address. A statement typed with no instruction is still not reliably posted, so the setup steps should say to begin with "Post this statement to the database:".

**What the form held.** For the bike lanes statement, which gives a study, every run filled the form from the statement's own words. For statements that give no evidence the model sometimes wrote some itself: its own reasoning put as evidence, and once a report the statement never named ("IPCC report (2023) ..."). That happened with both descriptions, so it is the model's doing and not the wording's. With the usual description one statement came through as text alone in both its runs. The approval form shows every field before anything is posted, and it is all or nothing: the person cannot change a field there, only approve or not.

**Stopping that.** Hanami gives its language model nothing of ours but the tool's description, so the description was given the words for it: "Take the issue, solutions and evidence from the statement's own words. Leave evidence empty when the statement gives none: never add a source, a report or a reason of your own." LFM3 Omni, with those words, three runs each:

| Typed | What the form held |
|---|---|
| "Post this statement to the database:" and the carbon tax statement | 3 forms. The text and the issue. No evidence, and the statement gives none. |
| The same with the school breakfast statement | 3 forms. The text and the issue. No evidence. |
| The same with the bike lanes statement, which gives a study | 3 forms. The text, the issue and the solution in all three. The study as evidence in 1; left empty in 2. |
| The carbon tax statement with no instruction | 3 forms, as the first row. |
| "What can be done about climate change?" | 3 answers written after a search. |

So in 12 forms nothing was written that the statement did not say. The price was a form filled more sparingly: a solution or a piece of evidence the statement does give was often left out. The wording was changed again later the same day for that reason ("The newest Hanami, and the form filled better", below), and the description on the branch is the one given there. At this point it read: "Post the person's own statement to the Open Collective Intelligence database. Use this when the person states an opinion, a claim or a proposal of their own, or asks to post. Never use it for a question. Take the issue, solutions and evidence from the statement's own words. Leave evidence empty when the statement gives none: never add a source, a report or a reason of your own. Only the text is required." The door itself still takes evidence that is not in the text, as the website's form does: another app, or a person, may give it rightly. The setup steps should still say: read the form before you approve.

LFM3-1.7B was then run once each with the posting address and the sharper description. With the instruction it opened the form 3 times in 3 (bike lanes, the carbon tax, school breakfast), and each form held only what the statement said: no evidence where the statement gave none. The "I think" statement with no instruction was not posted: it replied in the chat. Its way with plain questions is as in "Step 2 in full", and the address changes nothing about that.

## The setup steps, first written (12 December 2026)

`docs/phone-setup.md` now holds the steps a member follows (Task 12, Step 1), written from Hanami's own screens in the emulator, with six pictures in `docs/phone-setup/`. The words are a first writing for John to change. What stands behind them:

* Every label in steps 3, 5, 6 and 7 was read from Hanami 0.36.0's screen on 12 December.
* One statement was sent, approved and posted with the final wording, and found afterwards through the search address. It is in the local test database, on public libraries.
* "Test search" answers "Connected (125 ms), but search returned 0 results." against the door, because Hanami's own test word is not in the database. The steps say so.
* Not followed on a screen: installing Hanami from its download page (the emulator got it another way), and downloading the file from Liquid AI's page in a phone's browser. Those two steps are written from each page's own words.
* Still to do in Task 12: Step 3's spoken question.
* The emulated phone now also holds Google AI Edge Gallery 1.0.24, with 12 GB of memory set and `kernel.parameters=arm64.nosme arm64.nosve` in its config. In Gallery: the imported `gemma-4-E4B-it-cpu` (3.7 GB), its own skills all off, and the door saved as two MCP servers with the test key, `https://localhost:8443/mcp` with `post_statement` off and `https://localhost:8443/mcp/post`. Gemma writes a 2.2 GB cache when it starts, and the 8 GB of storage cannot hold that beside Hanami's files: before Gallery is run the three LFM3 files have to be moved off the phone, and afterwards the cache removed and the files put back. A copy of the E2B file (2.6 GB) is beside the helper scripts in `gemma-e2b-backup/`, a temporary folder. To run Gallery: start Caddy with the `Caddyfile` in `caddy/`, start the emulator, run `trust.sh`; `grun.sh` does one run and `gset.sh` the whole set, and the records of every set are in `gallery/`.
* Hanami's three files were put back after each trial, LFM3 Omni opened again and set as its default, the stale entries removed; it answered a question after a restart.
* The local test database holds about twenty five more test statements from these trials: tool libraries, swimming pools, school buses (two of them under "Free breakfast for children") and one on libraries lending instruments.

**Followed from nothing (Task 12, Step 2).** Hanami's own data was wiped in the emulator (`pm clear`; the language model files stay in the phone's downloads) and steps 3, 5, 6 and both first tries were followed as written, with the local address in place of the website's and the local test key in place of a new one. Two steps were not enough and are changed: a new Hanami opens on a first screen with "Set up", not on the chat; and choosing the file loads it and makes it the default with no further tap. Everything else held: "Connected", "Web search saved (SearXNG).", "Saved MCP server: OCIpost.", "Synced 1 tool(s) from OCIpost.", a question answered with links in 12 seconds, and a statement on repair cafes put in the form, approved and posted (it is in the local test database). Also read from the screen for the steps' last part: with no key or a wrong one, Test search says "Search test failed: SearXNG returned HTTP 401", and with no address it asks for an HTTPS one. Not seen on a screen: what Hanami shows when a key that may only read is used to post. The steps give the door's own sentence for it. Step 4, making the key, was not done on the phone: the same page was checked in a browser on 12 December.

## The newest Hanami, and the form filled better (12 December 2026, later)

With the builder's go, Hanami 0.39.0 (`Hanami-v0.39.0-arm64-v8a.apk`, 65 MB, from its releases page; its SHA-256 matched the one published beside it) was installed over 0.36.0 in the emulator. This is Task 11A's Step 8.

* **Over the old version, settings kept:** a question was answered from the database with no change.
* **From nothing** (its data wiped): every label in steps 3, 5 and 6 of `docs/phone-setup.md` is the same as in 0.36.0, and each step did what the steps say.
* **Asking and posting, LFM3 Omni, three runs each:** two questions answered after a search in 6 of 6; a question on unicorns answered "I couldn't find any mention of unicorns in the database." in 3 of 3; two statements put in the form in 6 of 6.

That run showed what the "own words" sentence had cost. The bike lanes statement names a study, and the form left the evidence empty in all three runs (in 5 of 6 counting the earlier three). John's own measure of a language model is how well it fills the form, so the description was tried twice more, each with the same four statements three times:

| The words about evidence | Evidence the statement cites (two statements) | Statements that cite none (two) |
|---|---|---|
| "Take the issue, solutions and evidence from the statement's own words. Leave evidence empty when the statement gives none: never add ..." | kept in 1 of 6 | nothing made up in 12 of 12; often no solution either |
| "For evidence, give what the statement itself cites ... When it cites nothing, leave evidence empty and add none of your own." | kept in 6 of 6 | the carbon tax statement got made up evidence in 3 of 3, once a named report; the other came with the word "none" as its evidence |
| "Fill in the issue and the solutions the statement names, in a few words. For evidence, copy what the statement itself cites, such as a study, a report or a link. When it cites nothing, send an empty list: never add a source, a report or a reason of your own." | kept in 6 of 6 | nothing made up in 6 of 6; a solution in 6 of 6 |

The third is on the branch. With it every one of the 12 forms had an issue and a solution. One thing to know: for the carbon tax statement the issue came out as "climate change" and the solution as "Implement a global carbon tax to reduce greenhouse gas emissions and combat climate change", which says a little more than the statement does. A question asked in the same run was still answered from the database, 3 of 3.

**A fault found and fixed on the way.** With the second wording the model sent the evidence as the one word "none", not as a list. The door refused it, after the person had approved: "Please give the issue as text, and the solutions and the evidence as lists of text." On a phone that is a dead end. The door now takes one text as a list of one, and takes a word that only says there is nothing ("none", "n/a" and the like) as nothing. This also showed where Hanami puts a refusal: under "Output" on the form, in the door's own words.

## A second app: Google AI Edge Gallery (12 December 2026)

Hanami opens only Liquid's language models, so the builder asked for Google's own app to be tried with Gemma against the same door. This is outside Task 11A as written and is recorded here so it is not lost.

**Read from its repository** (`google-ai-edge/gallery`, main branch and release 1.0.24 of 8 December 2026; nothing run yet):

* It has MCP, marked experimental, in its "Agent Chat": "Manage MCP servers", "Add MCP Server", a server URL that ends in `/mcp`. It connects with the official MCP Kotlin client over Streamable HTTP (`McpManagerViewModel.kt`).
* A key goes in as a request header with a name and a value of the person's choosing, so `Authorization` and `Bearer oci_...` fit. Its page says a full OAuth flow is still to come.
* Any address is taken. One not on its own short list shows a notice to confirm first (`AddMcpServerFromUrlDialog.kt`). Its page asks for a public HTTPS address, which the live site has.
* Each tool can be set to "always allow"; otherwise the person is asked at each call. Either way the tool's result goes back to the language model in the same turn (`RunMcpTool.kt`). That is the thing Hanami cannot do, so here a question could be answered through `search_records` and `open_item` on `POST /mcp` itself, with no search setting.
* Agent Chat runs two language models: Gemma-4-E2B-it (2.59 GB, for a phone with 8 GB of memory or more) and Gemma-4-E4B-it (3.66 GB, 12 GB or more). Both are Apache 2.0 and need no sign in to download (`model_allowlists/1_0_24.json`, and their pages on Hugging Face). Its page recommends E4B for tools, says the language model has 4,000 to 10,000 tokens to work in, and advises switching on only the tools needed.

**Done in the emulator:** Gallery 1.0.24 installed (`ai_edge_gallery_app.apk`, 100 MB, from its releases page; its SHA-256 matched the one GitHub gives). The emulated phone's memory was raised from 6 GB to 12 GB for Gemma-4-E4B (the setting before is kept beside the helper scripts as `config.ini.before-gallery`); its storage has 4.7 GB free, enough for that file. Hanami and its files are untouched.

**The first screen, on the builder's yes of 12 December:** "Accept & continue" tapped, notifications declined, and in its Settings "Send usage data to help improve AI Edge Gallery" switched off.

**Gemma-4-E4B downloaded inside the app** (3.7 GB, about seven minutes, no sign in). The home screen calls Agent Chat "Agent Skills"; both language models are listed there, E2B marked "Best overall".

**Two things stopped Gemma in the emulator, and both belong to the emulator, not to a phone.**

1. *The graphics processor.* "Try it" ended in "Failed to create engine ... Failed to modify graph with delegate": the app starts Gemma on the graphics processor first and the emulator has none it can use. After a failed start the "Model settings" button, where the processor is chosen, stays greyed out, and "Import model" from Hugging Face with the same file goes back to the copy already downloaded. The way round: "Import model", "Import model from local file", with the same file under another name (`gemma-4-E4B-it-cpu.litertlm`). Its form has "Compatible accelerators" with CPU chosen, and "Default max tokens", set to 4096, its most. The import makes a second 3.7 GB copy, and the emulated phone's storage stayed at 8 GB (raising `disk.dataPartition.size` did not grow it), so the three LFM3 files were moved to the computer for the trial and put back after it.
2. *A processor feature the emulator only claims.* On the processor, Gallery closed at the first question: an illegal instruction in `xnn_f32_qc8w_gemm_minmax_ukernel_6x8__sve2_lane_ld128`. The emulated processor listed `sve2` among its features and cannot run it. `kernel.parameters=arm64.nosme arm64.nosve` in the AVD's `config.ini` takes it off the list, and that line is in the config now. Hanami still answers with it there.

**A plain `http://localhost` address is refused:** "Error while sending message: Cleartext HTTP traffic to localhost not permitted". Android stops it for this app, so Gallery needs an HTTPS address. The live site has one; the local test site did not.

**A local HTTPS address was made, with nothing public:** Caddy, already on the builder's computer, in front of the test site at `https://localhost:8443` with its own local certificate; `adb reverse tcp:8443 tcp:8443`; and that certificate added to the emulator's trusted list until its next restart (`adb root`, then the usual tmpfs over the certificate folder, bound into the app processes). Its files are beside the helper scripts in `caddy/`, and `trust.sh` there does the emulator's part after each start. None of it is in the repository.

**The door and Gallery's MCP client agree.** In Agent Skills, "MCP", "Add MCP server": the address `https://localhost:8443/mcp`, Authorization "Request header", header name `Authorization`, header value `Bearer` and the key. For a server not on its own list Gallery shows "Add third-party MCP" (not written or endorsed by Google, take care with tokens and keys, "Any use of an MCP is subject to the applicable terms for that MCP") with "Agree" and "Cancel"; the builder allowed that step. Then "Manage MCP servers" lists "open-collective-intelligence", "v0.4", "Tools (3/3)", and "Manage tools" shows the three tools by name with the door's descriptions, each with its own switch. In the site's log: `initialize` 200, `notifications/initialized` 202, `tools/list` 200, and a GET answered 405, which the client took without complaint. The server connects again by itself when the app starts.

**Questions and statements: Gemma-4-E4B on the processor, each in a new chat, one run each.** Before every tool call Gallery asks "Permission to call MCP tool?" and shows the tool's name and its input, with "Always allow", "Allow once" and "Don't allow". "Allow once" was tapped each time.

| Typed | Tool calls it made | What came back |
|---|---|---|
| "What does the database say about world government?" | `search_records` with "world government" | 33 s. From the database: the issue, a solution and a piece of evidence by name, and the statements in a sentence. No links. |
| "Should cities plant street trees?" | `search_records` with the whole question, then `open_item` on an issue's link | 34 s. "Cities should plant more street trees to cool neighbourhoods in summer, as stated by John Kintree." No links. |
| "What can be done about climate change?" | `search_records`, then `open_item` | 39 s. From the database: the global carbon tax by referendum and its two pieces of evidence. No links. |
| "What do people say about unicorns?" (nothing held) | `search_records` | 19 s. It wrote only "No skills or tools found". Nothing made up. |
| "Post this statement to the database: Every town should have a tool library so people can borrow tools instead of buying them. A 2021 report by the Ellen MacArthur Foundation says sharing cuts waste." | `post_statement` | 28 s. Issue "Tool Libraries", one solution, and the report the statement cites as its evidence. Posted, and it said so. |
| "I think school buses should be electric because diesel fumes harm children." (no instruction to post) | `search_records`, `open_item` on "Free breakfast for children", then `post_statement` | 43 s. It posted without being asked, under the wrong issue, "Free breakfast for children", with the statement's own reason as its evidence. The input was on the permission screen before it was allowed. |

**The full set, three times each (12 and 13 December, on the builder's yes).** Seven questions, two statements with "Post this statement to the database:" in front, and one plain opinion; each run in a new chat; "Allow once" at every tool call; Gallery as it comes, with its own seven skills switched on. Gemma-4-E2B was downloaded inside the app (2.6 GB, no sign in) and imported for the processor the same way. Both gave the same thing in all three rounds, word for word, except where noted, so three rounds say little more than one.

| Typed | Gemma-4-E4B (12 GB phones) | Gemma-4-E2B (8 GB phones) |
|---|---|---|
| "What can be done about climate change?" | 3 of 3: `search_records`, `open_item`, answer from the database. About 34 s. | 3 of 3: no tool call. Wrote only "No skills or tools found". 6 s. |
| "Why do some people want a global carbon tax?" | 3 of 3: `search_records`, then Gallery's own "Query Wiki" skill, and the answer came from Wikipedia, not the database. Then Gallery's notice "You are approaching the token limit for this chat". | 3 of 3: no tool call. "No skills or tools found". |
| "What does the database say about world government?" | 3 of 3: `search_records`, answer from the database. About 27 s. | 3 of 3: `search_records`, answer from the database. About 14 s. |
| "How could countries be made to keep their climate promises?" | 3 of 3: `search_records`, `open_item`, three ways forward taken from the database's solution and statements. 41 s. | 3 of 3: no tool call. "No skills or tools found". |
| "Should cities plant street trees?" | 3 of 3: `search_records`, `open_item`, one sentence from John's statement, naming him. 28 s. | 3 of 3: no tool call. "No skills or tools found". |
| "What do people say about unicorns?" (nothing held) | 3 of 3: `search_records`, then only "No skills or tools found". Nothing made up. | 3 of 3: the same. |
| "What should be done about football hooligans?" (nothing held) | 3 of 3: the same. | 3 of 3: the same. |
| The tool library statement, citing a 2021 report | 3 of 3: `post_statement`; issue "Tool Libraries", one solution, the cited report as evidence. | 3 of 3: `post_statement`; issue "Tool Library Adoption", three solutions, two of them its own additions. Its evidence was not kept whole in the record of the run. |
| "Public swimming pools should stay open in winter so that children can learn to swim all year." | 3 of 3: `post_statement`; issue "Swimming Pools", no solution, no evidence. Nothing added, though the statement's own proposal was left out. | 3 of 3: `post_statement`; issue "Public swimming pools", solution "Keep public swimming pools open in winter", no evidence. |
| "I think school buses should be electric because diesel fumes harm children." (no instruction) | Different each round. Searched and wrote nothing; searched, opened an item and reported what it found; searched, opened and posted unasked under "Free breakfast for children". The first trial's wrong post was in the database by then and is what it found. | Round 1: one of Gallery's own skills, "What specific date and time would you like to schedule this event for?". Round 2: it opened the phone's Calendar to make an event, which took Gallery off the screen. Not run a third time. |

No answer from either carried a link.

**Once more with Gallery's own skills off and the posting only address (13 December, on the builder's yes).** Gemma-4-E4B, one round, each run in a new chat. Under "Skills", "Turn off all" (the count went to 0). Under "MCP", `post_statement` switched off on the `/mcp` server ("Tools (2/3)"), and `https://localhost:8443/mcp/post` added as a second server with the same header ("Tools (1/1)"); Gallery showed its notice again and the builder had allowed it.

| Typed | What Gemma-4-E4B did |
|---|---|
| "What can be done about climate change?" | Worse than before. `search_records`, then `open_item` with the question where the link belongs, which the door refused; it did both again, then wrote two lines about the issue from the search alone. 51 s. |
| "Why do some people want a global carbon tax?" | From the database now: `search_records`, `open_item` on the solution, and the reasons as the database gives them. No Wikipedia. 40 s. |
| "What does the database say about world government?" | `search_records`, answer from the database. 27 s. |
| "How could countries be made to keep their climate promises?" | `search_records`, `open_item` twice, a good answer from the database, cut off after its second point by "You are approaching the token limit for this chat". |
| "Should cities plant street trees?" | `search_records`, `open_item`, John's sentence, naming him. 28 s. |
| Unicorns, football hooligans | `search_records`, then "No skills or tools found", so that sentence is Gallery's or the language model's own way of saying nothing was found. |
| The tool library statement | `post_statement`: issue "Tool Libraries", solution "Tool Libraries", the cited report as evidence, nothing added. |
| The swimming pools statement | `post_statement`: issue "Winter Pool Access", no solution, no evidence. |
| "I think school buses should be electric because diesel fumes harm children." (no instruction) | `post_statement` at once: issue "school buses", solution "electric school buses", no evidence. The posting address tells it to post an opinion, and it did, under the right issue and with nothing made up. |
| "I think public libraries should lend musical instruments to children." (no instruction) | `post_statement`: issue "public libraries", solution "lend musical instruments to children", no evidence. |

Still no link in any answer.

**What this shows.**

* In Gallery, Gemma-4-E4B asks the door through `search_records` and `open_item` and writes its answer in the same turn, with no search setting at all. That is the thing Hanami cannot do. It searched for every one of the seven questions, with or without the word "database", and made nothing up for the two the database holds nothing on.
* Gemma-4-E2B is not good enough for this as Gallery comes: it searched only when the question said "database" or the database held nothing, and answered four of the seven with "No skills or tools found" and no search. It was not run again with the skills off.
* Gallery's own skills get in the way and are best switched off. With them on, E4B answered one question from Wikipedia and E2B tried to put a statement in the calendar. With them off, E4B answered that question from the database.
* The posting only address works in Gallery as it does in Hanami: cited evidence kept, none made up, and a plain opinion goes to the right issue. Each post still waits behind Gallery's permission screen, which shows the whole input.
* No answer carried a link, in any run. The door's `instructions` ask for the links; whether Gallery hands those to the language model is not known. This is the one fault nothing here has cured.
* The same question can go differently when the set-up changes: the climate change question went well three times with the skills on and badly once with them off.
* The seconds are an emulator on a computer's processor, not a phone. The imported copies were held to 4,096 tokens, the most the import form takes, and the token notice came twice; the app's own entries for the same files say 32,000, so it may not come on a phone.
* Not tried: "Always allow"; a key that can only read; a spoken question; a real phone, where Gemma would run on the graphics processor.

**For John's phones:** Gallery needs the door at an HTTPS address, which the live site is. A member would type three things: the address ending in `/mcp`, the header name `Authorization`, and `Bearer` then their key. Gemma-4-E4B, the one that did the job, wants 12 GB of memory and E2B 8 GB; what John's phones have is not known, and it decides whether this route is open to him.

## Gemma 4 E4B: Hanami will not open it

The emulated phone's memory was raised to 10 GB for this, and the two LFM3 files were taken off it for the moment so that the 5.15 GB file fit in its 8 GB of storage. The storage itself was not enlarged.

Picked through Settings, "Open model from storage", the file was refused at once: "Could not open storage model: Select an LFM3 language model, not a projector or another architecture".

This is a rule in Hanami, not a fault of the file. Its source (`GgufSelection.java`, read on 11 December 2026 from the repository's main branch, where the newest release is v0.39.0) reads the file's own description and accepts a language model only when `general.architecture` is `lfm3`. So no model from another maker can be loaded in Hanami as it stands, and Steps 2 to 5 cannot be run for Gemma there.

For the plan this means:

* Gemma 4 E4B stays in Part 2's comparison on a computer, and its line under "runs in Hanami" reads: does not load, Hanami accepts LFM3 models only.
* The model for Part 3 can only be one of Liquid's LFM3 models.

Afterwards the Gemma file was taken off the emulated phone, the two LFM3 files and the projector were put back, LFM3 Omni was loaded again from its restored file, and the emulated phone's memory setting was put back to 6 GB for the next start.

## Not done yet

* The search finding things by one shared word. Left as it is: every rule tried on paper that would have kept "Enforcement of international law" from the football hooligans question would also have kept "Global climate coordination" from the climate question, since each holds half of the words asked. It wants John's own questions (Step 7) before anything is changed.
* Steps 7 and 8, which wait for John's questions and for the model chosen.

## Where things are

* The emulated phone's Hanami has both LFM3 models saved, LFM3 Omni its startup default, and Search set to the local search address. Since 12 December its one MCP server is "OCIpost", the posting address with the local test key, and LFM3-1.7B was the model last loaded (LFM3 Omni is still the one it starts with).
* The local test database holds two more statements posted through the door in this check: one on homelessness, and one on public libraries from 12 December.
* The local site (launch entry `oci-door`), the container `oci-neo4j-test` and the emulator were stopped at the end of each day's runs.
