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

* The signed-in form on the live site, and the values on Render. `scripts.smoke` was not run after either merge.
* With the real language model the Place row has been seen only through `scripts.cards`, never in a browser.
  John's first statement naming a town and its state, once he turns the switch on, is that check.
* The three lines of copy under the Place row are drafts for John's approval (04_interface.md).
* The guide's cost line for reading a place ("well under a tenth of a US cent") is an estimate from the length of
  the instructions, not a measured figure.
* A reply to John with the steps for both switches was drafted for the builder to send; it was unsent when this
  was written.

## To pick this up

1. Ask whether John has set the two variables and what he saw.
2. If a place is read wrongly, add the statement to `tests/extraction_cases.json` with a `place` check and tune
   `place_reading.PLACE_RULES` only, with `PLACES_ENABLED=true PLACE_READING_ENABLED=true python -m scripts.cards
   --check --runs 8 --case <id>`.
3. To undo either part, unset its variable on Render; nothing is stored by either.
