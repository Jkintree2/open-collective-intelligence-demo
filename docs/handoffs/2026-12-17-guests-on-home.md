# Guests on Home: asking and seeing the form without an account (17 December 2026)

Branch `claude/guests-on-home-abb9ed`, cut from `origin/main` at `b034bda`. Pushed with a pull request against
`main`; not merged. Nothing here is live until the builder's go, and nothing was set on Render.

## Why

Looking without an account (15 December) lets a newcomer read the Issues list, the issue pages and About. John
asked on 16 and 17 December that a guest also reach Home, ask a question there, and enter a statement to see the
form the language model fills in from it, without being able to post.

## What changed

* **One switch, `GUEST_HOME_ENABLED`**, off unless set and never on without `GUEST_VIEW_ENABLED`
  (`app/config.py`). Unset, Home sends a signed-out visitor to sign in and the addresses under `/api/guest/` and
  `/guest/home` answer not found, as before. With the switch off, 25 responses (the guest pages, Home, the
  members' pages) were compared with `origin/main` and are byte for byte the same, and the page copies in
  `tests/fixtures/pages_before_*` still match.
* **Who may come in**: `members.allow_guest_home` on `GET /` only. With the switch on and nobody signed in, the
  request is marked a guest; otherwise it is `require_access`, as before. It does not depend on `HOME_ENABLED`:
  a guest sees the one box whether or not members have Home yet.
* **A guest's own addresses** (`app/routes_guest_home.py`), all behind `members.require_guest_home` and the
  same-origin check; the members' addresses are untouched and still answer 401 (or send to sign in) for a guest:
  * `POST /api/guest/kind`: statement or question, by the rules in `app/home.py`, no language model.
  * `POST /api/guest/extract`: the language model reads the statement, once (members get a second try), under the
    name "A guest". It takes the text only: no evidence link is read, no follow-up question is asked, no place.
  * `POST /api/guest/preview`: the sentences under "What this would add".
  * `GET /api/guest/candidates`: always empty.
  * `POST /api/guest/ask`: a question about the whole database (needs `ASK_ENABLED`).
  * `POST /guest/home`: the same without page scripts; a statement gets a line saying the form needs them.
  There is no guest address for posting, for stances, for editing, for reading a link, for follow-ups or for a
  place. `evidence_check.js`, `followups.js` and `place.js` are not loaded on a guest's Home.
* **A guest's question** goes through `routes_ask.run`, as a member's does, with three differences: the digest
  the language model reads is built with "A member" in place of every name (`ask.build(with_names=False)`), so no
  name can come back in an answer; the sources read "A member" too; and the question is never kept (no
  `Question`, no `ASKED`), answered or not. Questions about the site itself (About as a fourth document) and
  questions about the person asking stay the members'.
* **A guest's statement** opens the same form a member sees, filled in. Under it, in place of the Post buttons:
  "This is the form the language model fills in from a statement. You are looking around without an account, so
  nothing here is added to the database. To post, write to John Kintree at <the contact address> and ask to be
  entered." The Post buttons stay in the page hidden and switched off, since `card.js` looks for them, and
  `app.js` gives them no click handler for a guest.
* **Limits** (`app/guest_home.py`, held in the process, the classes from `app/auth.py`), counted only when the
  language model is about to be called, a question or a statement alike, and apart from the members' limits:
  * `GUEST_HOME_PERSON_DAILY`: uses a visitor a day, 10 unless set. A visitor is the first address in
    `X-Forwarded-For`, else the connecting address, kept only as a hash.
  * `GUEST_HOME_SITE_DAILY`: uses for all visitors together a day, 100 unless set.
  * Five a minute for all visitors together, fixed.
  Each refusal has its own line (the visitor's: "You have tried this 10 times today, which is as far as a visit
  without an account goes. Please come back tomorrow, or write to John Kintree at ... and ask to be entered.").
  One log line a use: `{"event": "guest_home", "use", "visitor" (six characters of the hash), "site_used",
  "status"}`; no text.
* **The pages**: the guest menu gains Home, the site name links to Home, and the band reads "To post or approve,
  write to ..." (asking is no longer something to write in for). Home's Recent posts shows statements only, with
  "A member" as on the other guest pages. `noindex` and `Cache-Control: private` as on every guest page;
  `/robots.txt` still disallows everything.
* **Smoke**: `scripts.smoke` gains `--guest-home on|off` (off by default): on, `/` signed out must open with the
  band, noindex, the guest's form address and the switched-off Post button.

All the words a guest reads are a first draft for John: `app/guest_home.py`, the note in
`app/templates/index.html`, the band in `base.html`. They are listed in `docs/planning/04_interface.md` under
"Guests on Home".

## How it was tested

Nothing touched production, and no call went to the real language model; a stand-in on the local machine answered.

* `python -m pytest` from a clean export of the commit: 2077 passed, 211 skipped (the live set), 1 failed, the
  cards runner test that needs a `.git` folder, which the export did not have; it passes in the checkout.
  `tests/test_guest_home.py` alone: 70 passed (a guest can ask; sees the form; every write address refuses; each
  limit trips and is apart from the members'; switch off is as before; no name reaches the language model).
* `node --test tests/*.cjs`: 176 passed (172 before).
* The whole live set (`-m live`) against a disposable Neo4j on port 7692: 211 passed, the three in
  `tests/test_live_guest_home.py` among them (nothing is written by a guest's question or statement).
* `python -m scripts.smoke --url <the local site> --ref HEAD --guest on --guest-home on` against the site run
  from a clean export of the commit: 29 of 29. Run from a checkout on a drive that leaves `._` files in
  `app/static/`, the site's stamp for scripts and style differs from the commit's and that one line fails; that
  is the drive, not the change.
* In a browser, the local site on that database with the switch on and the visitor limit set to 4: Home opened
  signed out with the band and Home in the menu; a statement opened the form filled in with "What this would add"
  and no Post button; a question was answered with two sources, both "A member"; the fifth use got the visitor's
  line with 429 while another address was still answered; `/api/posts`, `/api/extract` and `/api/ask` answered
  401 and `POST /posts` went to sign in; the database held no `Question` and no post from the visit. The stand-in
  saw no member's name in any of its five calls. Screenshots are in `docs/handoffs/guests-on-home-2026-12-17/`.

## Not verified

* **The visitor's address on Render.** The per-visitor limit trusts the first `X-Forwarded-For` entry. If Render
  puts something else first, all guests would share one visitor's 10 a day, or a visitor could set the header and
  get a fresh 10 each time; either way the site-wide 100 a day still holds. Step 3 below checks it.
* **A real answer from the language model for a guest.** The prompt differs from a member's only in the names;
  the stand-in cannot say how the answers read.
* The limits are held in the process: a deploy or restart sets them back to nothing, and they would not be shared
  if the service ever ran as more than one instance.
* If a guest empties the box with the form open, `card.js` may still show its "No statement written" hint, which
  speaks of posting. Nothing can be posted; the wording is the only fault.

## To put it on the live site, each step on the builder's go

There is no staging: a merge to `main` deploys. The switch is the testing phase's guard, since merged and unset
the site is as it is today.

1. **Merge** the pull request (the builder's go). Wait for the deploy to go green on Render.
2. **Read back with the switch unset**: `git fetch`, then
   `python -m scripts.smoke --url <the live address> --guest on` passes as it does today, `/` signed out still
   goes to sign in, and `POST <the live address>/api/guest/ask` answers 404.
3. **Testing phase** (the builder's go). In the Render dashboard set `GUEST_HOME_ENABLED=true`,
   `GUEST_HOME_PERSON_DAILY=3` and `GUEST_HOME_SITE_DAILY=10`, so a test costs at most ten calls to the language
   model. After the deploy, read back:
   `python -m scripts.smoke --url <the live address> --guest on --guest-home on`. Then, in a private window:
   * open Home, ask one question, enter one statement; check the answer names nobody and the form has no Post
     button;
   * from a second network (a phone off the wifi), ask once more, then go on from the first until the visitor's
     line appears there; the phone should still be answered. In the Render log the `guest_home` lines should
     show two different `visitor` values. One value for both means Render's address is not where the code
     looks: unset the switch and stop;
   * confirm nothing was kept: the questions asked are not on the Ask page's list or in anyone's My posts, and no
     new post is in Recent posts.
4. **Switch on for good** (the builder's go, once John has read the words): remove `GUEST_HOME_PERSON_DAILY` and
   `GUEST_HOME_SITE_DAILY`, or set the numbers John wants, keep `GUEST_HOME_ENABLED=true`, and after the deploy run
   the smoke line of step 3 again and open Home signed out.

**To undo**: unset `GUEST_HOME_ENABLED` in the dashboard. Nothing was written to the database by any of it, so
there is nothing to clean up, and the code can stay.
