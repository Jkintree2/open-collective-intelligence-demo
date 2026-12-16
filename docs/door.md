# The door for phone apps

This page is for a developer who wants to connect an app, or a small language model running on a phone or a computer, to the site. It describes one address, one key and three tools, and a second address for apps that search. It was added in v0.4 (December 2026).

## What it is

The site answers the Model Context Protocol (MCP) at one address:

```
POST https://<the site>/mcp
```

It speaks the Streamable HTTP transport as plain JSON. Every answer is one JSON body. The site opens no event stream, issues no session id and keeps nothing between calls, so each request stands alone. `GET /mcp` answers 405.

Protocol versions served: `2025-03-26`, `2025-06-18` and `2025-11-25`. `initialize` answers with the version the app asks for when it is one of these, and with `2025-11-25` otherwise. A request that sends an `MCP-Protocol-Version` header naming any other version is refused with 400.

The door exists only while `DOOR_ENABLED` is set for the site. Unset, the address answers 404.

**Nothing is sent to a language model.** The door reads the database and returns text. The app's own language model writes the answer.

## The key

Each member makes their own key on the website, on My account, under "Phone app key". The key is shown once. The site keeps only a hash of it.

Send it with every request:

```
Authorization: Bearer oci_...
```

* A new key can only read. The member switches posting on, and off again, on My account.
* "Make a new key" stops the old one working. "Withdraw the key" stops it with no replacement.
* A key that is missing, wrong, withdrawn or replaced gets 401 at once, with `WWW-Authenticate: Bearer`.
* A key never carries administrator rights, whoever made it.
* A request with an `Origin` header from another site gets 403. An app that is not a web page sends none.
* A request body over 64 KB gets 413.
* After 30 tries in a minute with keys that open nothing, from all callers together, a key that has not worked since the site last started gets 429 with `Retry-After: 60` and is not looked up. A key that has worked keeps working. The count empties as the minute passes.
* When the database cannot be read, both addresses answer 503 with `Retry-After: 60` and an empty body, never the website's own page.
* With the door switched off, every address here answers 404 to every method.

## The three tools

`tools/list` returns these three. Each returns one item of text.

### `search_records`

Finds issues, solutions, evidence and statements that match a question.

| Argument | Type | |
|---|---|---|
| `question` | text | Required. The question in plain words. |

It returns up to 8 names, grouped under `Issues:`, `Solutions:` and `Evidence:`, each with a link to its page, then up to 5 statements under `Statements:`, each with its writer, its date, its first 200 characters and a link to the issue it is about. A statement posted anonymously says "Anonymous". The whole answer is at most 3,000 characters. When nothing matches it says "Nothing in the database matches that question."

### `open_item`

Opens one issue, solution or piece of evidence.

| Argument | Type | |
|---|---|---|
| `link` | text | Required. A link that `search_records` returned. |

It returns what the site holds on that item as one compact JSON object, at most 4,000 characters, in the shape the site's own Ask reads: `issues`, `solutions` (each with `approved_by` and `opposed_by`), `evidence` (each with its `link` and what it supports or refutes) and `posts` (each with `by`, `date` and `text`; an anonymous one is by "Anonymous"). When more exists than fits, it says how many were left out (`left_out` for statements, and `left_out_to_fit` for evidence and solutions). Only links to this site's own issue, solution and evidence pages are read.

### `post_statement`

Posts a statement in the member's name. It works only after the member has let the key post.

| Argument | Type | |
|---|---|---|
| `text` | text | Required. The statement as the person wrote it, at most 4,000 characters. |
| `issue` | text | The issue it is about, as a short name. |
| `solutions` | list of text | Solutions it proposes for that issue. |
| `evidence` | list of text | Evidence it gives. An item that is a link is kept as the link. |

For `solutions` and `evidence`, one text where a list is asked for is taken as a list of one. A word that only says there is nothing, such as "none" or "n/a", is taken as nothing, in these two and in `issue`. Small language models send both, and a post the person has approved is not refused for it.
| `anonymous` | true or false | True to post without the person's name. |

With `issue`, `solutions` or `evidence`, the statement is saved with that form, by the same rules as the form on the website. A solution or a piece of evidence needs an issue. If a row cannot be kept, nothing is saved and the answer names the row. With only `text`, the statement is saved as written and its form can be completed on the website.

**An issue named a little differently.** An app's language model names the issue without seeing the names the database has, so "World government" once made a second issue beside "Need for world government". When the `issue` given is not in the database and exactly one issue there holds every word of it, the statement, its solutions and its evidence are filed under that issue, and the answer says so: 'Added to the database under the issue already there, "Need for world government".' Words are compared whole and without their common endings, and small words such as "the" and "for" are left aside. When no issue holds all the words, or more than one does, nothing is guessed: the name given makes a new issue, as before. No language model is used for this.

The answer is "Added to the database." with a link to the issue, then "To check or change it on the website, open" and the address of the statement's own Edit page (`/posts/<id>/edit`). A phone app's approval form may not be editable (Hanami's is not), so this is how the writer corrects what the app's language model filled in: the page is the website's own form, already filled, and only the writer can open it, signed in. The statement appears on the site like any other, and its writer can edit or delete it there.

## The search address

Some phone apps give their language model what the app's own search setting returns, and show what a tool returns only to the person. Hanami was one, in December 2026. For those apps the door's finds are also at a second address, in the shape such a setting reads from a SearXNG instance:

```
GET https://<the site>/mcp/search?q=<the question>
Authorization: Bearer <the key>
```

The answer is `{"query": ..., "results": [...]}` with at most five results, each with a `title`, a `content` of up to 500 characters (the summary, below, up to 1,000) and a `url` on this site. Any other parameter, `format=json` included, is ignored. It only reads: posting stays with `post_statement`.

A question that finds an issue's name reads up to three issues, the ones the site's own Ask would read. The issue whose name holds the most of the question's words leads. Between two that hold the same, the one the database holds more on (solutions, evidence, statements and people claiming it, added up) comes first, so a short name posted once never hides the issue people use. On 16 December 2026 this was tried in Hanami with LFM3 Omni: a duplicate holding one statement and one solution had still come first, because it was not empty. Each other issue gets one result. The words "database", "site" and "website" are not searched: they say where the question is asked, not what it is about. Before 15 December 2026 only the first name found was opened, and "What does the database say about government" could open a new issue holding one statement.

The results are in a fixed order, and the order matters. For an issue the first result is a summary that the site counts and words itself, with no language model: how many people claim the issue, how many solutions have been proposed, the three with the most support in the order the issue's page lists them (each with how many approve and oppose it), up to three more by name, and the evidence given to support and to refute, up to three names each, with how many more there are. For example: "In the Open Collective Intelligence database, 3 people claim the issue of Affordable housing. 2 solutions have been proposed. The ones with the most support: Build more social housing (approved by 4, opposed by 1); Cap rent rises (approved by 2, opposed by 2). Evidence given to support a claim or a solution here: Rent rose 30 percent in five years." A small language model restates such sentences far better than it counts or ranks. The summary names no person. It alone may be up to 1,000 characters, because at 500 the evidence was cut off a large issue; long names are cut shorter until the whole of it fits.

Then comes each solution proposed for the first issue, with how many approve and oppose it and the statement that proposed it; then one result for each other issue found (its newest statement when it has nothing else under it); then statements about the first. A solution or a piece of evidence found first is opened as itself, with no summary, as before. A small language model given the issue first searched again and again and wrote nothing. Given the solutions first, each worded as a full sentence that names the site and the solution, it wrote its answer after one search. The words count as much as the order: the same order with shorter titles left four answers in ten empty. Change them only with a real model to hand.

The summary was added on 15 December 2026 and has been tried only on a computer, with LFM3-1.7B and a copy of the heading Hanami puts above its search results: in ten runs of two questions every answer gave the three leading solutions with their counts. It has not been tried in Hanami or with LFM3 Omni, where a first result about the issue once stopped the answer. `docs/handoffs/2026-12-15-door-better-finds.md` has the runs and what is still to check on a phone.

When nothing matches, the list is empty. A result that said so in words was tried, and the model searched on until its app cut it off and showed nothing. With an empty list it most often says it found nothing, sometimes answers from what it knows itself, and sometimes still shows nothing.

A search counts as one read for the key. Over a limit the address answers 429, with no key 401, and when something breaks 503, each with an empty list where there is a body. The question is in the address, so the site logs the path only and never the question.

## The posting address

Such an app also asks the person to approve every tool call and gives its language model no turn afterwards. So a question sent to `search_records` there stops at the approval and no answer is written. Hanami v0.36.0 to v0.39.0 works this way. For those apps the door has a third address that lists `post_statement` alone:

```
POST /mcp/post
Authorization: Bearer oci_...
```

It is the same door in every other way: the same key, the same messages, the same limits, and the same `post_statement`. `tools/list` returns the one tool, and a call to any other is refused as unknown. Here the tool's description says more about when to use it: "Post the person's own statement to the Open Collective Intelligence database. Use this when the person states an opinion, a claim or a proposal of their own, or asks to post. Never use it for a question. Fill in the issue and the solutions the statement names, in a few words. For evidence, copy what the statement itself cites, such as a study, a report or a link. When it cites nothing, send an empty list: never add a source, a report or a reason of your own. Only the text is required."

The setup for such an app is then: its search setting at `GET /mcp/search` for questions, and this address as its one MCP server for posting. What that did in Hanami is in `docs/handoffs/2026-12-11-emulator-model-check.md`.

## Limits

* Each key: 200 finds and opens a day, taken together, and 20 posts a day.
* Posts by one member are at least 20 seconds apart, counted together with posts made on the website.
* All keys together: 2,000 calls a day.

Over a limit, the tool answers "This key has reached today's limit. Please try again tomorrow." or "Please wait a moment before posting again."

A link in `evidence` may be up to 2,000 characters long; every other item up to 300. A link the site cannot read as a whole address is refused by name: "Please give each link in the evidence as a whole address, like https://example.org/page. This one could not be read: " and then the link.

## Errors

A tool call that cannot be carried out is still a normal result, with `isError` set to true and one plain sentence as its text, so the app's language model can read it and try again. An unknown tool, or a call with no name, is a JSON-RPC error with code -32602. An unknown method is -32601.

## Trying it

With the MCP Inspector, choose the Streamable HTTP transport, enter the address ending in `/mcp`, and add the header `Authorization` with the value `Bearer` followed by a space and the key.

With curl:

```
curl -s https://<the site>/mcp \
  -H "Authorization: Bearer $KEY" -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_records","arguments":{"question":"affordable housing"}}}'
```

## For whoever changes it

The protocol is written by hand in `app/routes_door.py`, with no added library. The tools are plain functions in `app/door.py`. Keys are in `app/door_keys.py` and `app/graph_door.py`. The search address's results are made in `app/door_search.py`. The tests are `tests/test_door_*.py` and `tests/test_live_door.py`. A phone app may show only a few tools and a small budget for their definitions, so a test keeps the three definitions together under 4,096 bytes.
