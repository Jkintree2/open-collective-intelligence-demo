# A byline on the model report, and working from a cloud session (21 to 26 December 2026)

Merged and live. Pull request 103 (`7cb7654`) is on `main`. No code changed: the pull request holds one file, the
model comparison report. Nothing was set on Render.

## The byline

John asked on 26 December 2026 why the report names only "the builder": he did not want readers of his next
message to his list to think he did the research himself.

* Page one of `OCI Small Language Models Side by Side.pdf` now carries one line under the dateline, naming who
  ran the tests and wrote the report, as an independent consultant working for John, with a link.
* This is a deliberate exception to rule 8, made at the builder's word. It covers that one line in that one file.
  The rule stands everywhere else, and `tests/test_docs.py` does not read the report.
* The line was stamped onto the existing file: a one line page printed by Chrome, laid over page one with pypdf.
  The report's own source is not in the repository and was not rebuilt. If the report is ever built again from
  its source, the line has to be added there, or stamped again.
* Checked: 53 pages as before, the text of pages 2 to 53 unchanged, the link opens the right address, and page
  one was looked at as a picture.

## The place row, closed

John wrote on 21 December 2026 that the Wichita statement now fills in United States and Wichita. Both place
switches are on. Nothing is open from `2026-12-20-place-filled-in.md`.

## Guest limits

John set `GUEST_HOME_SITE_DAILY` to 300 on 21 December 2026, before sending a message to about 75 people. A
visitor's own limit is 10 a day.

## Working from a cloud session

The builder's usual computer was out of reach from 21 December 2026 to 1 January 2027, so this work was done
from a Claude Code session in the cloud and a second computer. What that takes:

* **The environment.** A cloud environment named after the repository allows two hosts beyond the package
  registries: `api.deepseek.com` (the language model; its key is kept by the environment and never appears in
  the session) and the live site's own address, for `scripts.smoke`. Its setup script makes `.venv` and installs
  `requirements.txt`.
* **Local databases.** Docker runs in the session. The development database on port 7687 and the disposable one
  on 7688 start as in `CLAUDE.md`. The live suite can run in three parts at once, one disposable database each
  on 7688, 7689 and 7690, in about two minutes.
* **The language model.** Start the local site with `LLM_API_KEY` set to any placeholder: the environment puts
  the real key on each request. `scripts.cards --check` works the same way.
* **GitHub.** A cloud session can read the repository, since it is public, and cannot write to it: pushes,
  comments on issues and pull requests are refused, because that takes an app only the repository's owner can
  install. Writing goes through a computer signed in to GitHub as the builder: there, `gh` with
  `gh auth setup-git`, a clone of the repository, and the push, pull request and merge made from that clone.
* **After a merge.** `python -m scripts.smoke --url <the live address> --guest on --guest-home on` passed 29 of
  29 against `7cb7654`, signed-out pages only. A merge that changes only a document does not change what the
  check compares, so it cannot show whether the deploy finished.

## The open issues on GitHub

All 13 open issues were compared with the code on 21 December 2026.

* Answered and closed on 26 December 2026: 4, 7, 9 and 15.
* For John to confirm: 6 (the text boxes on his own phone) and 29 (the wording, still marked as awaiting his yes
  in `docs/planning/04_interface.md` and `app/confidence.py`).
* For John to decide before any work: 1, 3, 5, 10 and 11.
* Partly built, the rest outside the agreed scope: 2 and 13.

The verdicts rest on code, tests and documents. None was checked against what the language model reads.

## Not checked, and open

* The signed-in pages of the live site.
* Whether Render finished the deploy of `7cb7654`; the dashboard was not looked at.
* The environment's setup script has not yet run in a fresh session.

## To pick this up

1. Start a session in the environment named after the repository.
2. Read John's replies on issues 6 and 29 and on the five that need his decision.
3. For any push, use the builder's signed-in computer, or ask John to install the app on the repository.
