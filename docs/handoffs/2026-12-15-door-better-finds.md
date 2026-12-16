# The door: better finds, a summary, the Edit link and issue matching (15 December 2026)

Branch `door-better-finds`, cut from `origin/main` at `8c2fb0b`. Four commits and this note, on this machine only.
Not pushed and no pull request yet: both wait for the builder's word. Nothing was set on Render, nothing touched
the live site or its database, and `main` is unchanged. `DOOR_ENABLED` decides whether any of it is seen.

## Why

John asked his phone "What does the database say about government" and got one line back, about a prototype. The
website's Ask, for nearly the same question, gave counts, the leading solutions and the evidence. He also posted
from the phone and the statement made a new issue, "World government", beside "Need for world government", with a
form he could not change before posting. Whatever app the phone side ends with, it reads and posts through the
door, so the fixes are in the door's finds and in its answer to a post.

## What was wrong, reproduced on the sample database

With one statement posted under a new issue "World government" (as John's phone did):

* `GET /mcp/search` opened only the first name the search found. The short name scores above "Need for world
  government" for both questions, so the phone got two results, 224 characters: the bare issue line and the one
  statement. That is John's answer.
* "database" was searched as a word, since the phone steps say to ask "What does the database say about ...".
* Items were read at 4,000 characters, so a large issue came with no statements and no solution carried the
  words that proposed it.

## The four commits

1. **The find.** `door_search.results` reads up to three issues, picked as Ask picks them (`ask.pick_issues`).
   The issue whose name holds the most of the question's words leads; between equals, the one the database holds
   more on comes first (changed 16 December after the Hanami check below); then the search's order. Each
   other issue gets one result. "database", "site", "website" and their plurals join `search.STOP_WORDS`. The
   site's own name does not: "collective intelligence" may be what a question is about. Items are read at 16,000
   characters before the results are cut.
2. **The summary.** For an issue the first result is `_summary`: how many people claim it, how many solutions,
   the three with the most support with their counts (the order the issue's page uses), up to three more names,
   and the evidence given to support and to refute. Code counts and words it; no language model; it names no
   person. It stands for the issue's own line. Its content may reach 1,000 characters, the others stay at 500:
   the sample's largest issue needs 885, and at 500 its evidence was cut off. Long names are shortened until it
   fits. Another issue with nothing under it is shown by its newest statement.
3. **The Edit link.** `post_statement` answers "Added to the database. <issue> To check or change it on the
   website, open <site>/posts/<id>/edit".
4. **Issue matching.** `door.existing_issue`: when the issue given is not in the database and exactly one issue
   there holds every word of it (whole words, endings and stop words aside), the form is resolved under that
   issue and the answer says 'Added to the database under the issue already there, "..."'. None or several:
   unchanged. It reads what `graph.candidates()` already returns. No schema change, no new statement.

## What the door returns now, for both government questions

Before: 2 results, 224 characters. After: 5 results, 2,556 and 2,461 characters. The first, 885 characters:

> In the Open Collective Intelligence database, 1 person claims the issue of Need for world government. The counts
> that follow take in its 5 sub-issues. 12 solutions have been proposed. The ones with the most support: United
> Nations Parliamentary Assembly (approved by 3, opposed by 0); Carbon border adjustment (approved by 3, opposed
> by 1); Global referendum on the UDHR and Earth Charter (approved by 2, opposed by 0). Also proposed: Global
> carbon tax by referendum; Limit or abolish the Security Council veto; Carbon fee and dividend; and 6 more.
> Evidence given to support a claim or a solution here: Universal Declaration of Human Rights; Earth Charter; UN
> Charter, Article 94; and 12 more. Evidence given to refute one: Uniting for Peace, General Assembly resolution
> 377 (V); General Assembly resolution 76/262 of 2022, the veto initiative; Montreal Protocol on Substances that
> Deplete the Ozone Layer; and 1 more.

Then the leading solutions, each with the statement that proposed it, and the statement under "World government".

## Does Ask change?

The stop words are shared with Ask. What Ask reads (`record_digest`) was compared before and after for all 22
questions in `tests/ask_cases.json`, on the sample database: 21 read exactly the same. One, S2 ("Where does this
site run, and is its code open?"), reads the same three issues in another order; it is answered from the About
page. The cases were not asked of the language model again, so no answer was compared, only what it is given.
On the website, a question holding "database", "site" or "website" no longer searches for that word.

## The model runs, and what they do not show

`docs/door.md` warns that order and wording once decided whether LFM3 Omni answered at all, and that a first
result about the issue made it search again and write nothing. The summary is a first result about the issue.

What could be run here: LFM3-1.7B (Q4_K_M, the file kept beside the repository) through Ollama on this computer,
4,096 tokens of context, 512 of answer, thinking off, the five results under a copy of the heading Hanami puts
above its search results. Five runs a question, before and after.

| | Before | After |
|---|---|---|
| Answers written | 10 of 10 | 10 of 10 |
| Named the three leading solutions | 0 of 10 | 10 of 10 |
| Gave their counts ("approved by 3") | 0 of 10 | 8 of 10 |
| What it said | the prototype statement, and that the database says little | claimants, solutions with counts, evidence |
| Prompt size | about 120 tokens | about 690 tokens |

A first wording, "Evidence given against:", was read once as evidence against world government. It now reads
"Evidence given to refute one:", after "to support a claim or a solution here", and that misreading did not come
back in ten runs.

Not shown by this: anything about Hanami or a phone. LFM3 Omni was not on this computer. The rest of Hanami's
prompt around the results was not copied, only the heading. Hanami lets the model search a second time, which
this did not. Speed on a phone was not measured. So the summary is not yet known to work in Hanami.

## Tests

* Offline: 2,004 passed, 208 skipped (was 1,987 and 207).
* Page scripts: 172 passed.
* Live, against the disposable database on port 7691: 208 passed (was 207). The sample was loaded again
  afterwards with `python -m scripts.asks --load`.

## Left, and not confirmed

* **The emulator check.** Before `main`: Hanami's newest release, LFM3 Omni, the two government questions and the
  five questions of 11 December, five runs each, against a local site on this branch. If the summary first makes
  it search on and write nothing, move the summary after the solutions (one line in `_opened`) and try again.
* **John's yes on the words.** The summary's sentences and the two answers to a post may be shown to a member by
  an app. They are in `docs/planning/04_interface.md` under "My account: Phone app key", marked as waiting.
* **The live duplicate.** "World government" and "Need for world government" are both on the live site. A post
  naming either exactly still goes to that one. Merging them is John's, in the back room.
* **A wrong match.** A one word issue ("Climate") is filed under the one issue holding that word. The answer
  names the issue and gives the Edit link. Whether that is too eager is for John to see in use.
* Whether the Edit link under "Output" in Hanami can be tapped, or only copied, was not checked.
* The other two paths of the search (a solution or a piece of evidence found first; no name found, only
  statements) read one item, as before.
* `oci-lfm3-1.7b` was added to Ollama on this computer for the runs. `ollama rm oci-lfm3-1.7b` removes it.

## The Hanami check (16 December 2026)

Hanami 0.39.0 with LFM3 Omni in the emulator (Search at `http://localhost:8004/mcp/search`, MCP server OCIpost at `/mcp/post`, through `adb reverse`), a local site on port 8004 and the disposable database on port 7688 holding the sample record, a local test account and its key. Each question in a new chat. Nothing ran against the live site.

| Site and database | "What does the database say about government?" | "... about world government?" |
|---|---|---|
| `main`, with a duplicate "World government" (one statement, one solution) as John's post made it | 3 of 3: one sentence on World government and its one solution | 2 of 3 the same sentence; 1 showed links and no answer |
| This branch as first pushed, same database | The duplicate still led: it holds a solution, so it was not "nothing under it". Answers named World government first; 2 of 3 went on to the other solutions with counts | 2 of 3 links only, 1 the one sentence |
| This branch with the new tie-break (the issue holding more leads), same database | 3 of 3 written, each led by World government again; LFM3 Omni builds on the name that matches the question, even as the fifth result | 3 of 3 written; 1 gave the three leading solutions with counts |
| The same, after the two issues were merged in the back room | 3 of 3: "Need for world government ... claimed by 2 people, with 13 solutions proposed", the three leading solutions with approve and oppose counts, the evidence | 3 of 3: the three leading solutions with counts and the evidence |

So the summary does what it was for once the duplicate is gone, and the tie-break alone is not enough while it is there. Hanami searches with its own words ("world government database Open Collective Intelligence"), not the question as typed.

**Posting.** "Post this statement to the database: The first step toward world government is a global referendum to ratify the principles of the UDHR and the Earth Charter." The form held issue "world government", no solutions, no evidence. After Approve, Hanami showed under "Action complete": "Added to the database under the issue already there, "Need for world government"." with the issue's address and "To check or change it on the website, open" the post's Edit address. The post is under Need for world government in the database. The Edit address is plain text in Hanami: a tap opens nothing, so it has to be copied.

**Editing does not remove a duplicate issue.** Changing the post's issue on the website's Edit page, and its solution's "for issue", leaves "World government" in the database, held by the post's `HAVE_PROPOSED` link, which edits and deletes keep by design (review M9). Merge under Tidy this issue, from "Need for world government", removed it and moved its solution across. That is the way for John's live duplicate.

## Restart prompt

> Read `CLAUDE.md`, `docs/code-map.md`, `docs/door.md` and `docs/handoffs/2026-12-15-door-better-finds.md`. The
> branch `door-better-finds` holds four changes to the door for phone apps and is not merged. The
> emulator check is done (see "The Hanami check"). Next: the builder's decision on merging, and John's yes on the
> wording a member reads. Do not merge, push to
> `main` or set anything on Render without the builder's word in that session.
