# The Place row filled in for the writer (19 and 20 December 2026)

Merged and live, both parts switched off. Pull request 100 (`3d59d5f`) and pull request 101 (`39f3eb9`) are on
`main`. Nothing was set on Render: the two switches below are John's to turn on.

## Why

John's emails of 19 December 2026 ("Location"): each new statement about Blu City Condominiums needed United
States and St. Louis typed again. He asked that the place be filled in when earlier statements on the issue have
one, that a statement naming a place (an unprecedented hail storm) may have it filled in "by the prototype or by
the person", and that later statements about that evidence get it too. The default stays "Not about one place".

## What is on main

* **`PLACE_PREFILL_ENABLED`** (needs `PLACES_ENABLED`): for a new statement the Place row fills in from earlier
  statements about the same evidence, then the same issue (`GET /api/place/suggest`, Q72 and Q73 in
  `app/graph_places.py`, the rule in `places.agreed_place`). A place is offered only when more than half of the
  item's posts have one and all of those name the same country; the town only when they all share it. No language
  model.
* **`PLACE_READING_ENABLED`** (needs `PLACES_ENABLED` and `LLM_API_KEY`): after a reading has filled the form in,
  the form sends the statement alone to `POST /api/place/read` (`app/routes_place.py`, `app/place_reading.py`), a
  short request of its own with its own limits (10 in ten minutes a person, 6 a minute and 300 a day for the
  site). The reading prompt has no place rule, with the switch on or off.
* **Order in the form** (`app/static/place.js`): the writer's choice, an edited post's own place, the statement,
  the evidence, the issue, then "Not about one place". An anonymous statement gets the country only. An edit, a
  guest and the door are never filled in.
* **Documents**: 04_interface.md "A place filled in for you", 05_extraction.md "A place read from the statement",
  03_schema.md Q72 and Q73, the operators' guide, `docs/planning/PLAN_place_prefill.md` (with "As built").

## Why the place is a request of its own

As first built (pull request 100) the place was a rule at the end of the reading prompt. With it on, case 25 lost
its issue in some runs (4 to 7 of 8, against 8 of 8 without it). Pull request 101 took the rule out and asks
separately. Do not put a place rule back into the reading prompt.

## What was checked

* Offline suite 2128 passed; page scripts 190 passed; live suite 214 passed on a disposable Neo4j on port 7688.
* Against the language model (deepseek-v4-flash), eight runs each, with `PLACE_READING_ENABLED` on: cases 35 to
  40 passed 8 of 8 and case 25 passed 8 of 8. The rest of the case set was not rerun after pull request 101,
  since `app/extract.py` is the file it was before the place rule.
* A local site in a browser with a stand-in for the language model: a statement naming Wichita, Kansas filled in
  United States and Wichita with "Read from your statement. Change it if it is wrong."
* After each merge the live site was read: `/health` ok with 505 nodes, `/`, `/issues` and `/about` 200,
  `/static/place.js` the new file, and `/api/place/read` answering 401 to a signed-out visitor.

## Not checked, and open

* The signed-in form on the live site, and the values on Render. `scripts.smoke` was run afterwards against
  `3b9a530` with `--guest on --guest-home on`: 29 of 29, signed-out pages only (its defaults assume guests are
  off and fail three checks on this site).
* With the real language model the Place row has been seen only through `scripts.cards`, never in a browser.
  John's first statement naming a town and its state, once he turns the switch on, is that check.
* The three lines of copy under the Place row are drafts for John's approval (04_interface.md).
* The guide's cost line for reading a place ("well under a tenth of a US cent") is an estimate from the length of
  the instructions, not a measured figure.
* The reply to John with the steps for both switches was sent by the builder on 20 December 2026.

## John's check (20 December 2026) and the branch that follows it

John wrote that the Blu City statement was filled in (United States, St. Louis), and that "There was unprecedented
hail damage in Wichita, Kansas on 12/15/2026" stayed at "Not about one place". On the site that statement is
posted as a claim about Climate change only.

* The place request itself reads that statement as United States and Wichita, 6 runs of 6 (deepseek-v4-flash).
* Two causes fit, and neither could be told apart from outside: `PLACE_READING_ENABLED` is not set on Render, or
  the reading found nothing for the form, in which case the form asked for no place (it asked only after a
  reading that found something). With no issues known the reading found nothing in that statement 4 runs of 4;
  with Climate change known it found the evidence 4 of 4.
* Branch `claude/place-read-unfound` (not merged when this was written) closes the second: the form asks for the
  place after any reading that answered, found or not (`app/static/place.js`, `tests/test_place.cjs`,
  05_extraction.md "When it is asked", the operators' guide). Offline suite 2128 passed, page scripts 190 passed.
* Open: whether John set `PLACE_READING_ENABLED`, and whether his form was filled in or opened empty.

## A language model tuned on the record (talked through, nothing built)

Asked on 20 December 2026: whether a language model could one day be tuned on the record, or built for John.
Nothing was built or agreed; it is outside the agreed scope and needs John's word first.

* **Today no model is trained.** Every use of a language model on the site is a prompt sent to a hosted one. The
  door for phone apps calls none.
* **Anthropic's post of 18 December 2026** (https://www.anthropic.com/news/expanding-safeguards-ai-research):
  from its next Opus model Claude blocks work on pretraining large language models (pretraining data, tokenizers,
  architectures, optimizers, scaling, at every size), visibly and with a fall back to an earlier model. Tuning
  an existing model is not on that list, though the post says work near language model training may be caught.
  Building a language model from the start is inside it, and is not sensible for this record anyway.
* **Which model**: a hosted tuned model (OpenAI, Google) stays on their servers, so it cannot run on a phone. An
  open small model tuned by us is the only route that fits a phone. Model and tool names need checking when the
  time comes.
* **The steps, if it is ever agreed**: choose the one job (reading a statement into issue, claim, evidence and
  solution) and measure a stock small model with today's prompt first; get the members' consent, leaving out
  anonymous posts and names; export each statement with the form as its writer corrected it; hold some pairs and
  the cases in `tests/extraction_cases.json` back for checking; tune an add-on layer (LoRA) on the base model;
  keep the tuned model only if it clearly beats the stock one on the held-back cases; then shrink it for a phone,
  where it reaches the site through the door.
* **Cautions**: the record is small (505 items in all on 20 December 2026, statements far fewer), which is thin
  for tuning; a good prompt with examples may do as well until it grows. The stored readings came from DeepSeek,
  so its terms cover their reuse. Whether members' statements may be used this way is John's and theirs to
  decide.

## To pick this up

1. Ask whether John has set the two variables and what he saw.
2. If a place is read wrongly, add the statement to `tests/extraction_cases.json` with a `place` check and tune
   `place_reading.PLACE_RULES` only, with `PLACES_ENABLED=true PLACE_READING_ENABLED=true python -m scripts.cards
   --check --runs 8 --case <id>`.
3. To undo either part, unset its variable on Render; nothing is stored by either.
