# Looking without an account: a read-only guest view (15 December 2026)

Branch `guest-view`, cut from `origin/main` at `b72371e`. Pushed with a pull request against `main`; not merged.
Nothing here is live until the builder's go, and nothing was set on Render.

## Why

John wants newcomers to be able to look at the site before they have an account, the lowest bar to joining. Until
now every page needed an account, and John enters each person through "Enter a person".

## What changed

* **One switch, `GUEST_VIEW_ENABLED`**, off unless set and never on without `ACCOUNTS_ENABLED`
  (`app/config.py`), in the style of `HOME_ENABLED` and `DOOR_ENABLED`. Unset, every page is byte for byte as
  before (the page copies in `tests/fixtures/pages_before_phase3/` and `pages_before_v03/` still match) and
  `/robots.txt` is not found.
* **Who may come in**: `members.allow_guest` replaces `require_access` on `/issues`, `/issues/<key>`,
  `/solutions/<key>` and `/evidence/<key>`. With the switch on and nobody signed in, the request is marked a guest;
  otherwise it is `require_access`, as before. About and the sign-in page already open signed out; they call
  `members.mark_guest` so they carry noindex too. Every other page and every POST is untouched and still sends a
  signed-out visitor to sign in (or answers 401 to a page script).
* **No names** (`app/guest.py`, no Cypher): the pages use the members' own reads, and the names are taken out in
  the route before the template sees them. A post's byline and the lines under "show what was added" read
  "A member"; an anonymous post still reads "Anonymous". The lists of names after "Claimed by", "Proposed by" and
  "submitted by" are left out; every count stays. No new query, no schema change, no new dependency.
* **Not shown to a guest**: the Write link or Write/Ask box, Approve and Oppose (the counts line shows instead, as
  on the passphrase site), the Ask box and the kept questions (not even read), the tidy controls.
* **The guest band** (`base.html`, `.guest-band` in `app.css`), on every page a guest reads except sign in:
  "You are looking around without an account. To post, approve or ask a question, write to John Kintree at
  jkintree@gmail.com and ask to be entered." and "Already have an account? Sign in", which comes back to the same
  page. The address is `GUEST_CONTACT_EMAIL`, default John's published one. The guest menu is Issues, About (with
  `ABOUT_ENABLED`) and Sign in; the site name opens Issues.
* **Sign in**, with the switch on, gains "Look around without an account", a link to Issues.
* **Search engines**: `<meta name="robots" content="noindex">` on every page drawn for a guest, sign in included,
  and `/robots.txt` (`app/routes_guest.py`) disallows everything while the switch is on.
* **Smoke check**: `/issues` signed out now passes either as "goes to sign in" (switch off) or "opens as a guest
  (guest view on)", which needs the band and noindex. Everything else in it is unchanged.
* **Docs**: `docs/operators-guide.md` ("Looking without an account"), `docs/planning/04_interface.md` (same
  heading, all copy a draft for John), `docs/code-map.md`, `CLAUDE.md` (Deploy), `.env.example`.

## How it was tested

* `pytest` with no database: 1985 passed, 207 skipped (the live ones). New: `tests/test_guest_view.py` (switch off
  and on, open pages 200 with noindex, the band and no names, closed pages and every POST sent to sign in, page
  scripts answered 401, nothing written, a member still sees names, robots, the docs) and two cases in
  `tests/test_smoke.py`.
* `pytest` with `OCI_TEST_NEO4J_URI=neo4j://localhost:7691`: 2192 passed. New: `tests/test_live_guest_view.py`
  opens every issue, solution and evidence page of the fixture record as a guest and finds no member's name on any
  of them (the band names John on purpose; About is John's own text).
* Page scripts, `node --test`: 172 passed.
* The local site on port 8765 against the disposable database on 7691 (seed plus `tests/fixtures/ask_record.json`,
  loaded with `python -m scripts.asks --load`), accounts, About, Ask, Places and the evidence check on, signed out.
  Opened the Issues list and the Global climate coordination page: band, menu, counts, "A member" and "Anonymous"
  bylines, no buttons, no Ask box. `/` still goes to sign in; `/robots.txt` disallows everything. `python -m scripts.smoke
  --url http://localhost:8765 --ref HEAD` against it, after the commit: 28 of 28 passed, with "/issues signed out
  opens as a guest (guest view on)".
  Screenshots: `docs/handoffs/guest-view-2026-12-15/issues-list-signed-out.jpg` and
  `docs/handoffs/guest-view-2026-12-15/issue-page-signed-out.jpg`.

## Left, and for the builder to decide

* **John's yes on the wording**: the band, "Already have an account? Sign in", "A member" and "Look around
  without an account" are drafts in `04_interface.md`.
* **Rollout** (testing first, then production on the builder's word): merge, then on Render add
  `GUEST_VIEW_ENABLED=true`, run `python -m scripts.smoke --url <the live address>`, which should say
  "/issues signed out opens as a guest (guest view on)", and open the Issues page signed out. To undo, delete the
  value; nothing in the database changes either way.
* **Choices made here**: the name lists are dropped rather than shown as "A member, A member"; anonymous posts
  keep "Anonymous"; search and the Near filter on the Issues page stay open to guests (both are read only and call
  no language model); `/robots.txt` is served only while the switch is on, so the site with it off is as before;
  the sign-in page gets noindex and the link but not the band; `/` stays closed and sends guests to sign in.
* A post's own text can still hold a name its writer typed into it, and a seed or fixture post can too. That is
  the statement itself, shown as written.

## After the review (15 December 2026)

A second review before merge asked for three changes, now made:

* `scripts.smoke` takes `--guest on|off` (default `off`) and fails on a mismatch: with `off`, `/issues` signed out must send to sign in; with `on`, it must open with the band and noindex, and `/robots.txt` must disallow all. After John switches the view on, run it with `--guest on`.
* The four guest pages (`/issues`, `/issues/{key}`, `/solutions/{key}`, `/evidence/{key}`) send `Cache-Control: no-store` (`pages.PRIVATE_HEADERS`), since one address now serves a guest's copy and a member's copy.
* A guest sees no place under a post (`_decorate_posts`). The operators guide says that names people typed into their own words are shown as written.

Left as they are, known: `robots.txt` disallowing all means crawlers never read the `noindex` (both kept; neither stops a scraper), there is no rate limit on signed-out reads, seed posts read "A member · seed", and signed out `/forgot-password` and the error pages keep the member menu without `noindex`.
