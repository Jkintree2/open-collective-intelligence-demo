# v0.4: a bug check of the door, and what it changed (12 December 2026)

The branch `v0.4-door` was read through once more, line by line, and the local site was tried with odd searches and odd messages. Everything ran against the local site on port 8004 and the disposable databases. Nothing was run against the live site, and `main` is unchanged.

## What held

The door answered every odd input in plain JSON and never with a 500: search words that mean something to the index (`AND`, `OR`, `*:*`, `~`, brackets, quotes), other alphabets, a 3,000 character question, an empty one, messages nested 5,000 deep, a list of mixed messages, an id that is not a whole number, a link to another site, a link that climbs out of its folder, and methods the door does not have.

## Five things found, all fixed on the branch

1. **With the door off, other methods still showed its addresses.** `GET /mcp`, `GET /account/key` and the like answered 405 with an `Allow` header, where the site before v0.4 answered 404. Now every method on the door's five addresses answers 404 while the door is off, and 405 naming the right method while it is on.
2. **A database that could not be read sent an app the website's own page.** The key is looked up before anything else, and that read had nothing around it. Now both addresses answer 503 with `Retry-After: 60` and an empty body.
3. **Wrong keys could be tried without end, each one a read of the database.** Now tries with keys that open nothing are counted, all callers together. After 30 in a minute, only a key that has worked since the site last started is still looked up. Any other gets 429 and is not looked up. So a flood of wrong keys cannot keep the database busy, and an app already in use keeps working through it. An app used for the first time during such a flood waits a minute.
4. **A link the form could not read was refused without being named.** The refusal read "Please check the form: evidence ''." Now it reads "Please give each link in the evidence as a whole address, like https://example.org/page. This one could not be read: " and then the link. A link may also be up to 2,000 characters; before, one over 300 was refused as if it were not text.
5. **`open_item` could send JSON cut in the middle.** When nothing was left to leave out, the text was cut at 4,000 characters. Now an issue's list of sub-issues is trimmed like the other lists, and in the last case the answer is the counts alone. What an app gets is always whole JSON.

The new sentence in 4 is one a phone app's language model reads, and a member may see it in the app. Like the door's other sentences it is the site's own until John has seen it.

## How it was checked

* New tests: 21, in `tests/test_door_mcp.py` and `tests/test_door_tools.py`.
* All three sets pass: 1,849 offline, 198 against a disposable database, 171 page scripts.
* On the local site with the door on: the other methods answer 405; 30 wrong keys get 401 and the next gets 429 while a key that had worked still answers; the unreadable link is named in the refusal and nothing is saved; My account still shows "Phone app key" with no error in the page.

## Not changed, for the builder to decide

One shared word is enough for the search address to find something. See "Step 2 in full" in `docs/handoffs/2026-12-11-emulator-model-check.md`.
