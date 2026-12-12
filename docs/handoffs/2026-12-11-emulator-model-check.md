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

## Gemma 4 E4B: Hanami will not open it

The emulated phone's memory was raised to 10 GB for this, and the two LFM3 files were taken off it for the moment so that the 5.15 GB file fit in its 8 GB of storage. The storage itself was not enlarged.

Picked through Settings, "Open model from storage", the file was refused at once: "Could not open storage model: Select an LFM3 language model, not a projector or another architecture".

This is a rule in Hanami, not a fault of the file. Its source (`GgufSelection.java`, read on 11 December 2026 from the repository's main branch, where the newest release is v0.39.0) reads the file's own description and accepts a language model only when `general.architecture` is `lfm3`. So no model from another maker can be loaded in Hanami as it stands, and Steps 2 to 5 cannot be run for Gemma there.

For the plan this means:

* Gemma 4 E4B stays in Part 2's comparison on a computer, and its line under "runs in Hanami" reads: does not load, Hanami accepts LFM3 models only.
* The model for Part 3 can only be one of Liquid's LFM3 models.

Afterwards the Gemma file was taken off the emulated phone, the two LFM3 files and the projector were put back, LFM3 Omni was loaded again from its restored file, and the emulated phone's memory setting was put back to 6 GB for the next start.

## Not done yet

* A way for Ask and Write to live together: for example the search address alone for Ask with the MCP server switched on only to post, or a wording in the door's tool descriptions that keeps a model from taking `search_records` for a question. Untried.
* Steps 7 and 8, which wait for John's questions and for the model chosen.

## Where things are

* The emulated phone's Hanami has both LFM3 models saved, LFM3 Omni its startup default, and Search set to the local search address. Since 12 December the door is no longer added as an MCP server there (Step 2 asks for Search alone), and LFM3-1.7B was the model last loaded.
* The local test database holds one more statement, on homelessness, posted through the door in this check.
* The local site (launch entry `oci-door`), the container `oci-neo4j-test` and the emulator were stopped at the end of each day's runs.
