# v0.4: the emulator check of each model inside Hanami, first pass (11 December 2026)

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

Hanami v0.36.0 in the same emulated phone as on 10 December (6 GB of memory, 8 GB of storage). LFM3-1.7B was added through Settings, "Open model from storage", and loaded without complaint. Hanami labels it "LFM3 1.7B". Gemma is not yet tried: its file does not fit this emulated phone until its storage and memory are raised.

The run counts below are smaller than Step 2 of the task asks for (five questions three times each). This was a first pass.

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

## Not done yet

* Gemma 4 E4B, all steps, Step 3 among them (whether Hanami can read its tool calls at all). It needs the emulated phone's storage raised above 8 GB and its memory above 6 GB first.
* The full counts of Step 2 for each model, and the second question the database holds nothing on.
* A way for Ask and Write to live together: for example the search address alone for Ask with the MCP server switched on only to post, or a wording in the door's tool descriptions that keeps a model from taking `search_records` for a question. Untried.
* Steps 7 and 8, which wait for John's questions and for the model chosen.

## Where things are

* The emulated phone's Hanami now has LFM3-1.7B loaded, LFM3 Omni still its startup default, Search set to the local search address, and the door added as an MCP server with the local test key.
* The local test database holds one more statement, on homelessness, posted through the door in this check.
* The local site (launch entry `oci-door`), the container `oci-neo4j-test` and the emulator were left running at the end of this pass.
