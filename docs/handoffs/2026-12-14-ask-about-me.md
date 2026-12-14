# Ask about me: questions about the asker and about the counts (14 December 2026)

Branch `ask-about-me`, cut from `main` at `e203a99`. Not pushed, not merged. Nothing here is live until the
builder's go.

## Why

John, signed in on the live site, asked "Who am I?" and then "When I ask, who am I? You should be able to answer
with my name." Both times Ask said "The database does not say anything about this yet." He added that the answer
could name the principles his statements and questions cite, and on 14 December sent two more questions he wants
to ask in a conversation: "Which proposed solution has the most approval?" and "What is the status of solutions
that I have approved?".

What was happening: a whole-database question is looked up by its words, "Who am I?" has none once the stop words
go, and nothing told the language model who was asking. Checked on the fixture record before any change: "Who am
I?" gave the empty line; the status question gave "The database does not say who you are"; "Which proposed
solution has the most approval?" and "Which solution is most opposed?" were already answered rightly, from the
top ten solutions by net support; "Which issue is most discussed?" was a guess from the three issues read.

## What changed

* **`app/ask_own.py`** (new, no Cypher) recognises two kinds of question by fixed rules and answers them in code,
  with no call to the language model: about the asker ("Who am I?", "What have I posted, approved, opposed or
  proposed?", "What is the status of solutions that I have approved?", "Which principles do I cite?") and a tally
  ("Which proposed solution has the most approval?", "Which solution is most opposed?", "Which issue is most
  discussed?"; for the whole database, for the issue whose page it was asked on, or for an issue the question
  names). Every other question goes on to `ask.py` exactly as before: the answering rules, the digest and the
  guard are untouched.
* **`app/graph_ask_own.py`** (new, read only): Q62 to Q66 in `docs/planning/03_schema.md`. No schema change.
* **`app/routes_ask.py`**: `run` tries `ask_own` first, before the check for `LLM_API_KEY`, so these answers need
  no key, cost nothing and are not counted against the daily limits. An answer about the asker carries
  `"personal": true` and is never kept or listed; a tally is kept like any other answer.
* **Status is not a decision.** The schema has no `DECIDE`, so the status of a solution is its approvals and
  oppositions, the evidence that supports or refutes it, and the posts by others since the asker's own last tie to
  it. The answer says "The database keeps no decisions, so their status is where support stands today."
* **Not signed in** (the passphrase site): "The site cannot tell who you are, because you are not signed in. Sign
  in with your own account to ask about yourself and your own posts."
* **A new kind of source, `issue`**: "Issue: {name}." linked to its page (`ask.js`, `_answer.html`).
* **The order of a visit's answers**: `ask.js` put the newest answer on top (its own comment and test said so;
  `04_interface.md` never set an order). Turns now read oldest first, each new one under the one before and
  brought into view, on the Ask page, the item boxes and Home. The lists of kept questions stay newest first.
* **Docs**: `04_interface.md` and `05_extraction.md` ("Ask about me", all copy there, as drafts for John),
  `03_schema.md`, `docs/code-map.md`, `CLAUDE.md`, and the Ask section of `docs/operators-guide.md`.

## How it was tested

* `pytest`: 1706 passed, 193 skipped (the live ones). New: `tests/test_ask_own.py`,
  `tests/test_ask_own_routes.py`.
* Live tests on the disposable Neo4j (port 7688): 193 passed, with the new `tests/test_live_ask_own.py`.
* Page scripts, `node --test tests/*.cjs`: 172 passed.
* The local site, on a second disposable Neo4j (port 7691) holding the seed and `tests/fixtures/ask_record.json`,
  with the fixture's person `acct:ada` made an account (3 statements, 2 proposals, 3 approvals) and signed in
  through the sign-in page. Asked on the Ask page and on Home, and read: "Who am I?", "Tell me more", "What is the
  status of solutions that I have approved?", "Which proposed solution has the most approval?", "What have I
  posted?", then an ordinary question ("Why do people oppose the global carbon tax?"), which the language model
  answered as before. On a passphrase copy of the site (accounts off), "Who am I?" gave the sign-in line and
  "Which solution is most opposed?" the tally. "Who am I?" left no `Question` in the database.

## Left, and for the builder to decide

1. **The copy is a draft.** Every new sentence is in `04_interface.md`, "Ask about me". John has not seen it.
2. **Oldest first** is a change John did not ask for in words. To go back, in `app/static/ask.js` change
   `answers.append(block)` to `answers.prepend(block)` and the one test in `tests/test_ask.cjs`.
3. **The sign-in line on the passphrase site** tells the reader to sign in, but that site has no accounts. The
   live site has accounts on, so every reader there is signed in and never sees it.
4. **A question about the asker that the rules do not recognise** still goes to the language model, which is not
   told who is asking. The recognised wordings are listed in `05_extraction.md`; add to `_ABOUT_ME` in
   `app/ask_own.py` and to the table in `tests/test_ask_own.py` when John finds one.
5. **"Tell me more" after a tally** goes to the language model (views and reasons), not to a longer count.
6. **General conversation** ("What time is it?") is not built, on purpose. It would be cheap to send such a
   question to the language model with no database, but it would change what Ask is for, and the answering rules
   would need a way to tell it from a question the database should answer. Ask John first.
7. Kept answers: a tally about issues holds a source of kind `issue`. After a revert, earlier code shows it as
   "Evidence: {name}." with no link.

## To merge and deploy (only on the builder's go)

Every push to `main` deploys to the live site, and this branch adds no switch: once merged, the new answers are
on for everyone who has Ask. No environment variable changes and nothing to run against the live database.

```bash
git checkout ask-about-me
python -m pytest                      # 1706 passed
node --test tests/*.cjs               # 172 passed
git push -u origin ask-about-me       # then open a pull request into main, or:
git checkout main && git pull && git merge --no-ff ask-about-me && git push origin main
# after Render shows the deploy green:
git fetch && python -m scripts.smoke --url <the live address>
```

Then, signed in on the live site, ask "Who am I?" and "Which proposed solution has the most approval?", and check
the counts against the solution's page. If the deploy breaks the site, revert the merge commit and push; nothing
was written to the database, so there is nothing to undo there.
