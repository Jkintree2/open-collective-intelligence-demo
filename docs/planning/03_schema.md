# 03. Graph schema for 0.1

> **Revised 5 September 2026 after REVIEW.md.** Changed: `display_name` is null on anonymous posts (M7); name cleaning and key rules tightened (m6, m7, m8, M4); `PART_OF` guards for a parent that is a sub-issue and a child that already has a parent (M2, M3); Q1 computes `last_activity` over every edge and returns person keys so top-level rows rank on inclusive counts (C7, m4); Q6 includes children's posts (m5); Q8 is capped and uncached (M4, M20); Q11 keeps MERGEd edges and deletes orphaned non-seed nodes (M4, M9); the worked example follows the corrected case 1 (C6).

> **Extended 4 October 2026 for Phase 1 (People and positions).** Added: accounts on `Person`, the `ENTERED`, `MADE` and `CHANGED` relationships, the `Change` label, one stance per person, `Post.edited_at`, full-text indexes, and queries Q12 to Q33; Q1, Q4, Q7, Q10, the write path's stance statement and the export format are revised. See "Phase 1: people and positions" at the end. Everything in that section ships behind the `ACCOUNTS_ENABLED` setting except search.

> **Extended 26 October 2026 for Phase 3 (Talking to the record).** Added: three place properties on `Post` and their indexes, queries Q40 to Q46, what is never stored and what is logged; the Post statement, Q24 and Q25 carry the place. No new label, relationship type or constraint. See "Phase 3: talking to the record" at the end. Everything in it ships behind its own switch.

> **Extended 26 October 2026 for GitHub issue 29.** A page read as taking the other side from the writer's is stored on its own side, with the writer's statement as a second piece of evidence on theirs: one edge property, `answers`, and Q35b; statement 5b, Q39 and Q41 carry it. See "Revision round: the page's side and the writer's side" at the end of Phase 2. Behind `EVIDENCE_CHECK_ENABLED`.

> **Extended 30 October 2026 for GitHub issue 55 (a page for each solution and each piece of evidence).** Added: queries Q50 to Q54, a third form of Q40 and two more forms of Q41 for Ask on those pages, and two properties on `Question` (`solution_key`, `evidence_key`) with Q47 to Q49 revised to carry them. No new label, relationship type, constraint or index. See "GitHub issue 55" at the end. No switch: the pages are part of the site; their Ask box shows only with `ASK_ENABLED`.

> **Extended 8 November 2026 for v0.3 (John's email of 7 November: one "Recent posts" list and "My posts").** Added: the `ASKED` relationship (account to `Question`), written by Q47 while Home is on for the member who asked (Q56), and Q57, a member's own questions; Q48 returns `asked_at`. The Phase 3 rule that a question is kept "never with who asked" holds only for members without Home. See "v0.3: who asked a question" at the end.

> **Extended 14 November 2026 for John's "Questions stored" email.** A question the whole database holds nothing on yet is kept for the member who asked it (Q60), with Home on for them, and shown only on their own lists; Q48 leaves such questions out, and Q61 reads a member's own for their Recent posts on Home. No new label, relationship type, property, constraint or index. See "Questions with no answer yet" at the end.

> **Revised 2 November 2026: no new sub-issues** (John: a reason someone gives is evidence, not a sub-issue). A post writes no `PART_OF` (statement 3b is gone, and the payload has no `parent`); tidying only makes a sub-issue top level (Q28). `PART_OF` stays in the schema: the seed's issues block still writes it, a back-room copy holding it still restores, and every query that reads it is unchanged, so a tree already in a record still shows. Merge (Q32) still moves an issue's sub-issues.

Neo4j Aura Free, Neo4j 5 Cypher. John's README vocabulary plus only what the kickoff decisions require: sub-issues, an anonymous flag on relationships, a source link on Evidence, timestamps, and a Post node so every edge traces back to the text that produced it.

## Node labels

| Label | Properties | Notes |
|---|---|---|
| `Person` | `key` (unique), `name` (string or null), `anonymous` (bool), `created_at` | `key` is `name:<normalised name>` for a named tester, `anon:<uuid>` for an anonymous one. An anonymous Person has `name = null` and is displayed as "Anonymous". A browser gets one anonymous key, held in a cookie, so an anonymous tester's posts count as one person. |
| `Issue` | `key` (unique), `name`, `created_at`, `seed` (bool) | Top level or sub-issue. A sub-issue has exactly one outgoing `PART_OF`; the write path's guards keep it that way (first parent wins, and a sub-issue can never be a parent). Since 2 November 2026 a sub-issue comes only from the seed or an older record. |
| `Solution` | `key` (unique), `name`, `created_at`, `seed` | |
| `Evidence` | `key` (unique), `name`, `url` (string or null), `created_at`, `seed` | `name` is the citation as a short title ("2024 NOAA flooding survey"). `url` optional. Never fetched in 0.1 and Phase 1; from Phase 2, read once when a writer asks for a check (see "Phase 2: evidence that checks itself"). |
| `Post` | `id` (unique uuid), `text`, `created_at`, `anonymous`, `display_name` (null when `anonymous`; the name is never stored for an anonymous post), `seed`, `source` (`model`, `manual`, `seed`), `extraction_raw` (string, the model's JSON as returned, or null), `model`, `latency_ms` | The audit record. Every relationship created by a post carries `post_id`, so the feed, the "posts about this issue" list, and "it did something weird" debugging all start here. |

`key` for Issue, Solution and Evidence is the normalised name: Unicode NFKC, lowercase, non-alphanumerics collapsed to single spaces, trimmed, a leading "the", "a" or "an" removed only when it is followed by a space (so "A/B testing" keeps its A). A key shorter than two characters after normalisation is rejected, so "The" or "!!!" can never become a node. "The need for world government" and "Need for world government" share a key. The displayed `name` is whatever the first poster wrote, cleaned: newlines to spaces, trimmed, capped at 300 characters, the first character upper-cased only when it is lower-case and the second is not upper-case ("iPhone" and "eBay" survive), and a trailing `.,;:!?` removed.

## Relationship types

Names are John's README verbs exactly. Direction is always from the actor or source to the thing acted on.

| Type | From | To | Properties | Cardinality |
|---|---|---|---|---|
| `POSTED` | Person | Post | `created_at` | one per post |
| `CLAIM` | Person | Issue | `post_id`, `anonymous`, `created_at` | one per post that claims the issue (CREATE, not MERGE). "Claims" counts these; "people" counts distinct Person. |
| `SUBMIT` | Person | Evidence | `post_id`, `anonymous`, `created_at` | one per post |
| `PROPOSE` | Person | Solution | `post_id`, `anonymous`, `created_at` | one per post |
| `HAVE_PROPOSED` | Issue | Solution | `post_id`, `created_at` | MERGE: one per issue and solution pair. Records the first post that put the solution on the table for that issue. |
| `SUPPORTS` | Evidence | Issue, Solution or Evidence | `post_id`, `created_at` | one per post |
| `REFUTES` | Evidence | Issue, Solution or Evidence | `post_id`, `created_at` | one per post |
| `APPROVE` | Person | Solution | `post_id`, `anonymous`, `created_at`, `last_post_id` | MERGE: one per person and solution, so "approved by N" counts people, not posts. |
| `OPPOSE` | Person | Solution | same as APPROVE | MERGE, one per person and solution |
| `PART_OF` | Issue | Issue | `post_id`, `created_at` | MERGE. One level deep in 0.1: the parent must not itself have a `PART_OF`, and a child that already has a parent keeps it. Both guards are in the write path's WHERE clause; a requested parent that is itself a sub-issue is replaced by that sub-issue's parent in Python before the transaction. Since 2 November 2026 no post writes it; only the seed's issues block does, and one already in a record stays. |

A person can hold both `APPROVE` and `OPPOSE` on the same solution if they posted both. The counts show both. Reconciling stances is the voting layer, out of scope (addendum 01). **Phase 1 replaces this rule:** one stance per person and solution from then on; pairs left from 0.1 stay until that person takes a new stance (see "Stances" in the Phase 1 section).

### DECIDE is out

John's README has "Assemblies and juries of people DECIDE on issues." It needs an Assembly or Jury node type, a membership model, a decision process and a record of outcomes. All of that is the voting and decision layer that the agreed scope puts under sentiment and trend analysis and the addendum explicitly leaves out of 0.1. Nothing in the demo would create or read it. Leaving the type out costs nothing; adding it empty would invite the question "where are the decisions?".

### Why a Post node

The agreed scope does not name it. It is the cheapest way to get four things the decisions require: a feed of raw text in order, the structure "pulled out of each post" as labels, the link from any node back to the posts that created it, and a place to keep the model's raw JSON for debugging. Without it, the feed would have to be reconstructed from edge timestamps.

## Constraints and indexes

Run once at startup (idempotent) and from the seed script.

```cypher
CREATE CONSTRAINT person_key   IF NOT EXISTS FOR (p:Person)   REQUIRE p.key IS UNIQUE;
CREATE CONSTRAINT issue_key    IF NOT EXISTS FOR (i:Issue)    REQUIRE i.key IS UNIQUE;
CREATE CONSTRAINT solution_key IF NOT EXISTS FOR (s:Solution) REQUIRE s.key IS UNIQUE;
CREATE CONSTRAINT evidence_key IF NOT EXISTS FOR (e:Evidence) REQUIRE e.key IS UNIQUE;
CREATE CONSTRAINT post_id      IF NOT EXISTS FOR (p:Post)     REQUIRE p.id IS UNIQUE;
CREATE INDEX post_created      IF NOT EXISTS FOR (p:Post)     ON (p.created_at);
```

No relationship property indexes in 0.1. The feed looks up edges by `post_id` for a page of thirty posts; at demo scale (hundreds of posts) that is milliseconds. Add `CREATE INDEX claim_post IF NOT EXISTS FOR ()-[r:CLAIM]-() ON (r.post_id)` and siblings only if the feed query exceeds 200 ms in the logs.

## The write path: merging one post

One write transaction (`session.execute_write`) running the statements below in order, all parameterised, from the validated card payload (`05_extraction.md`, "Card payload"). Names are normalised to keys in Python before the transaction. If anything fails the transaction rolls back and the tester sees "Nothing was added; please try again."

```cypher
// 1. Person
MERGE (p:Person {key: $person_key})
ON CREATE SET p.name = $name, p.anonymous = $anonymous, p.created_at = datetime()
ON MATCH  SET p.name = coalesce($name, p.name);

// 2. Post
MATCH (p:Person {key: $person_key})
CREATE (post:Post {
  id: $post_id, text: $text, created_at: datetime(),
  anonymous: $anonymous, display_name: $display_name, seed: false,
  source: $source, extraction_raw: $extraction_raw,
  model: $model, latency_ms: $latency_ms
})
CREATE (p)-[:POSTED {created_at: datetime()}]->(post);

// 3. For each issue in the payload
MERGE (i:Issue {key: $issue_key})
ON CREATE SET i.name = $issue_name, i.created_at = datetime(), i.seed = false
WITH i
MATCH (p:Person {key: $person_key})
CREATE (p)-[:CLAIM {post_id: $post_id, anonymous: $anonymous, created_at: datetime()}]->(i);

// 3b. Gone since 2 November 2026: a post writes no PART_OF. The statement (graph.MERGE_PART_OF)
//     stays for the seed's issues block only.

// 4. For each solution in the payload (for_issue is required)
MERGE (s:Solution {key: $solution_key})
ON CREATE SET s.name = $solution_name, s.created_at = datetime(), s.seed = false
WITH s
MATCH (p:Person {key: $person_key}), (i:Issue {key: $for_issue_key})
CREATE (p)-[:PROPOSE {post_id: $post_id, anonymous: $anonymous, created_at: datetime()}]->(s)
MERGE (i)-[hp:HAVE_PROPOSED]->(s)
ON CREATE SET hp.post_id = $post_id, hp.created_at = datetime();

// 4b. Stance, only when the payload says approve or oppose ($stance_type is APPROVE or OPPOSE,
//     substituted in Python from a whitelist; relationship types cannot be parameters)
MATCH (p:Person {key: $person_key}), (s:Solution {key: $solution_key})
MERGE (p)-[r:APPROVE]->(s)
ON CREATE SET r.post_id = $post_id, r.anonymous = $anonymous, r.created_at = datetime()
ON MATCH  SET r.last_post_id = CASE WHEN r.post_id = $post_id THEN r.last_post_id ELSE $post_id END;

// 5. For each evidence item
MERGE (e:Evidence {key: $evidence_key})
ON CREATE SET e.name = $evidence_name, e.url = $url, e.created_at = datetime(), e.seed = false
ON MATCH  SET e.url = coalesce(e.url, $url)
WITH e
MATCH (p:Person {key: $person_key})
CREATE (p)-[:SUBMIT {post_id: $post_id, anonymous: $anonymous, created_at: datetime()}]->(e);

// 5b. Evidence stance toward its target. $target_label is Issue, Solution or Evidence and
//     $rel is SUPPORTS or REFUTES, both substituted from whitelists in Python.
MATCH (e:Evidence {key: $evidence_key}), (t:Issue {key: $target_key})
CREATE (e)-[:SUPPORTS {post_id: $post_id, created_at: datetime()}]->(t);
```

Rules applied in Python before the transaction:

* Every solution must name an issue from the same payload or an existing issue. If the model returned a solution with no issue, the card forces the tester to pick one before Post is enabled.
* Every evidence item must name a target from the payload or the graph. Default target is the first issue in the payload.
* Evidence given only as a link, with no words beside it, is still evidence: its name is made from the link, the host without `www.` and the path, with the query kept and tracking parameters dropped (`payload.link_name`; `payload.TRACKING`: `utm_`, and since John's link of 31 October 2026 `gad_`, `gclid`, `gbraid`, `wbraid`, `fbclid` and `msclkid`), so the same link always gives the same name (John, 22 October 2026: any time a link is given it is evidence).
* The same link counts as the same evidence (24 October 2026, after John entered one source twice on 22 October). When an evidence row gives a link and the record already holds a piece of evidence with that link, the row takes that evidence's key and name, whatever name the writer typed; a name already in the record still wins over the link, as the name rule above comes first. Links match after normalising (`payload.link_key`): the scheme (http or https) ignored, a leading `www.` ignored, a trailing slash ignored, the fragment ignored, the same tracking parameters dropped and the rest of the query kept (a YouTube `?v=` is the video). Nothing further: an arXiv abstract page and its PDF stay different. `candidates()` carries every evidence link in that form, so the card applies the same rule as it is typed. No new label, type or property: `Evidence.url` already exists.
* Since 2 November 2026 an issue row has no parent: one sent by the reading or an older card is ignored, with no correction. An issue that already is a sub-issue keeps its place.
* Node names go through `clean_name()` and keys through `make_key()` as defined above; a name whose key is rejected is dropped from the payload with a message on the card.
* A position (approve or oppose) on a solution the record already lists under that issue writes only the `APPROVE` or `OPPOSE` edge: no `PROPOSE`, no `HAVE_PROPOSED`. An existing issue whose only part in the post is to hold such positions is not claimed again; a new solution or evidence for it keeps the claim. The issue page still lists the post through the stance edge (GitHub issue 4, October 2026).
* When `anonymous` is true, `display_name` is stored as null and the poster's name cookie is left untouched.
* Empty payload (no issues, no solutions, no evidence) is still stored as a Post with `source = manual` and no edges, so the feed shows what the tester wrote. This is the "post as a raw statement" path of Session 1.

## Read queries

### Q1. Issues list with counts, three sorts

```cypher
MATCH (i:Issue)
OPTIONAL MATCH (i)-[:PART_OF]->(parent:Issue)
OPTIONAL MATCH (p:Person)-[c:CLAIM]->(i)
WITH i, parent, c, p.key + CASE WHEN coalesce(c.anonymous, false) THEN '|anonymous' ELSE '' END AS who
WITH i, parent, count(c) AS claims, count(DISTINCT who) AS people, collect(DISTINCT who) AS person_keys
OPTIONAL MATCH (i)-[:HAVE_PROPOSED]->(s:Solution)
WITH i, parent, claims, people, person_keys, count(DISTINCT s) AS solutions
// evidence attached to the issue itself (0 hops) or to any of its solutions (1 hop)
OPTIONAL MATCH (ev:Evidence)-[:SUPPORTS|REFUTES]->(t)<-[:HAVE_PROPOSED*0..1]-(i)
WITH i, parent, claims, people, person_keys, solutions,
     collect(DISTINCT ev.key) AS evidence_keys
// last activity: the newest edge of any type that touches the issue, so a post that only
// adds evidence or a solution still bumps "Most recent"
OPTIONAL MATCH (i)-[any]-() WHERE type(any) <> 'CHANGED' AND NOT (type(any) = 'PART_OF' AND any.post_id IS NULL)
WITH i, parent, claims, people, person_keys, solutions, evidence_keys,
     coalesce(max(any.created_at), i.created_at) AS last_activity
RETURN i.key AS key, i.name AS name, i.seed AS seed,
       parent.key AS parent_key, parent.name AS parent_name,
       claims, people, person_keys, solutions,
       size(evidence_keys) AS evidence, evidence_keys, last_activity
```

No `ORDER BY` in Cypher: the rows are grouped and sorted in Python, because a top-level issue is ranked on its whole family, not on its own counts (review C7: otherwise any friend's one-line post outranks the seed conversation). `group_issues(rows, sort)`:

1. Rows with `parent_key = null` are top level; every other row is attached under its parent.
2. For each top-level row compute inclusive counts: `people` as the size of the union of `person_keys` across the row and its children; `claims` and `solutions` summed; `evidence` as the size of the union of `evidence_keys`; `last_activity` as the max. Keep the row's own counts too.
3. Sort top-level rows, then each row's children, by the chosen key:
   * `people` (label "Most people"): inclusive people desc, inclusive claims desc, last activity desc. On day one every seed claim is from one of three seed persons, so claim count and the file's dates decide the order among sub-issues, which is what gives the seed its shape.
   * `recent`: last activity desc.
   * `evidence`: inclusive evidence desc, inclusive claims desc, last activity desc.

The page shows top-level issues in sort order, each followed by its indented sub-issues. A top-level row with children reads "3 people · 13 claims in total · 1 claim on the issue itself · 4 solutions · 14 pieces of evidence"; a row without children reads "3 people · 5 claims · 2 solutions · 4 pieces of evidence".

### Q2. Issue detail: header, parent, children

```cypher
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (i)-[:PART_OF]->(parent:Issue)
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
RETURN i.key AS key, i.name AS name, i.created_at AS created_at,
       parent.key AS parent_key, parent.name AS parent_name,
       [c IN collect(DISTINCT child) | {key: c.key, name: c.name}] AS children
```

### Q3. Issue detail: who claims it

Revised for Phase 1 (D2): a person is counted once for their named claims and once, apart, for their anonymous claims, so no page can link an anonymous post to a name. A missing flag counts as named. For 0.1 records the numbers are unchanged.

```cypher
MATCH (p:Person)-[c:CLAIM]->(i:Issue {key: $key})
WITH p.key + CASE WHEN coalesce(c.anonymous, false) THEN '|anonymous' ELSE '' END AS who,
     coalesce(c.anonymous, false) AS hidden, p.name AS name, count(c) AS claims
RETURN sum(claims) AS claims, count(who) AS people,
       collect(DISTINCT CASE WHEN hidden THEN 'Anonymous' ELSE name END) AS names
```

### Q4. Issue detail: solutions with stance counts and evidence

```cypher
MATCH (i:Issue {key: $key})-[:HAVE_PROPOSED]->(s:Solution)
OPTIONAL MATCH (pp:Person)-[pr:PROPOSE]->(s)
OPTIONAL MATCH (pa:Person)-[:APPROVE]->(s)
OPTIONAL MATCH (po:Person)-[:OPPOSE]->(s)
WITH s, count(DISTINCT pp.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END) AS proposers,
     count(DISTINCT pa) AS approves, count(DISTINCT po) AS opposes
OPTIONAL MATCH (ev:Evidence)-[r:SUPPORTS|REFUTES]->(s)
WITH s, proposers, approves, opposes,
     [x IN collect(DISTINCT {key: ev.key, name: ev.name, url: ev.url, stance: type(r)})
        WHERE x.key IS NOT NULL] AS evidence
RETURN s.key AS key, s.name AS name, proposers, approves, opposes, evidence
ORDER BY proposers DESC, approves DESC, s.created_at ASC
```

Display: "proposed by 2, approved by 3, opposed by 1", raw numbers only (addendum 01: no bars, no percentages).

### Q5. Issue detail: evidence about the issue itself

```cypher
MATCH (ev:Evidence)-[r:SUPPORTS|REFUTES]->(i:Issue {key: $key})
OPTIONAL MATCH (p:Person)-[sub:SUBMIT]->(ev)
RETURN ev.key AS key, ev.name AS name, ev.url AS url, type(r) AS stance,
       collect(DISTINCT CASE WHEN sub.anonymous THEN 'Anonymous' ELSE p.name END) AS submitted_by
ORDER BY stance, ev.created_at
```

### Q6. Posts about an issue (any edge that touches it, via post_id)

```cypher
// the issue itself plus, on a parent page, its sub-issues
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
WITH i, collect(child) AS children
UNWIND [i] + children AS x
MATCH (x)-[r]-()
WHERE r.post_id IS NOT NULL
WITH DISTINCT r.post_id AS pid
MATCH (post:Post {id: pid})
RETURN post.id AS id, post.text AS text, post.display_name AS display_name,
       post.anonymous AS anonymous, post.created_at AS created_at
ORDER BY post.created_at DESC
LIMIT 60
```

Since then Q6 also reads `last_post_id` and the stances on the issue's solutions (GitHub issue 4). Since 10 November 2026 it adds Q59's posts and lives in `app/graph_item_pages.py`.

### Q7. Feed page

```cypher
MATCH (post:Post)
RETURN post.id AS id, post.text AS text, post.display_name AS display_name,
       post.anonymous AS anonymous, post.created_at AS created_at, post.seed AS seed
ORDER BY post.created_at DESC
SKIP $skip LIMIT $limit
```

Then one query for the structure of the page's posts, grouped by `post_id` in Python:

```cypher
MATCH (a)-[r]->(b)
WHERE r.post_id IN $post_ids
RETURN r.post_id AS post_id, labels(a)[0] AS from_label, a.key AS from_key, a.name AS from_name,
       type(r) AS rel, labels(b)[0] AS to_label, b.key AS to_key, b.name AS to_name,
       r.anonymous AS anonymous
ORDER BY r.created_at
```

The feed shows each post's chips (one per distinct Issue, Solution, Evidence touched, linking to the issue page) and, expanded on tap, the sentences in John's format. Person names on edges with `anonymous = true` render as "Anonymous".

**Q7's structure query, revised 9 November 2026 (John).** A post that takes again a stance its writer already holds, on a solution already under the issue its card names, wrote no edge of its own: the stance edge only took it as `last_post_id`, and GitHub issue 4 left the issue out, so the post had no chips and no sentences although Q6 and Q51 list it. The structure query now also reads `APPROVE` and `OPPOSE` by `last_post_id`, as Q6, Q40, Q44 and Q51 already do. Each such row is `restated`, and its `anonymous` is the later post's own, so an anonymous post never shows the name the first stance was taken under. Every stance row also carries the solution's issues (`homes`) and the post's stored `payload`, and the chips add the issue the card named for that stance (`for_issue_key`) while the solution is still proposed for it. The edit card leaves `restated` rows out, so a stance held before the post still shows as no position. In `app/graph.py` (`POST_STRUCTURE`) and `main._stance_issue`.

### Q8. Candidates for the extraction prompt and the card's autocomplete

```cypher
// issues: the 50 most claimed plus the 20 most recently created, so a junk name with no
// claims ages out of the prompt and a name created a second ago is offered to the next post
CALL {
  MATCH (i:Issue)
  OPTIONAL MATCH (i)<-[c:CLAIM]-()
  WITH i, count(c) AS claims
  ORDER BY claims DESC, i.created_at DESC LIMIT 50
  RETURN i
  UNION
  MATCH (i:Issue)
  WITH i ORDER BY i.created_at DESC LIMIT 20
  RETURN i
}
OPTIONAL MATCH (i)-[:PART_OF]->(parent:Issue)
RETURN i.name AS name, i.key AS key, parent.name AS parent
ORDER BY parent IS NOT NULL, i.name;

MATCH (s:Solution)
OPTIONAL MATCH (i:Issue)-[:HAVE_PROPOSED]->(s)
RETURN s.name AS name, collect(DISTINCT i.name) AS for_issues
ORDER BY s.created_at DESC LIMIT 200;

MATCH (e:Evidence)
RETURN e.name AS name, e.url AS url
ORDER BY e.created_at DESC LIMIT 200;
```

Three lists, queried fresh on every extraction call and every card open. No cache: at demo scale these take milliseconds, and a cache made a just-created issue invisible to the next post (review M20). They feed both the prompt's candidate section (issue names only since 2 November 2026; before, sub-issues were marked "part of X; cannot be a parent") and the `<datalist>` elements on the card (which get every issue, not the capped 70; a second uncapped query for names only).

### Q9. Health and admin counts

```cypher
RETURN 1 AS ok;

MATCH (n) RETURN labels(n)[0] AS label, count(*) AS n ORDER BY label;
```

### Q10. Reset (admin, destructive)

```cypher
MATCH (n) DETACH DELETE n
```

At demo scale this runs in one transaction in under a second. If the graph ever exceeds a few tens of thousands of nodes, switch to `CALL { ... } IN TRANSACTIONS` from an auto-commit session. Reset is always followed by the seed load.

### Q11. Delete one post (admin)

Two statements in one transaction.

```cypher
// 1. delete the post and the per-post edges it created; MERGEd types stay
MATCH (post:Post {id: $id})
OPTIONAL MATCH (a)-[r]->(b)
WHERE r.post_id = $id
  AND type(r) IN ['CLAIM', 'SUBMIT', 'PROPOSE', 'SUPPORTS', 'REFUTES']
WITH post, collect(DISTINCT a.key) + collect(DISTINCT b.key) AS touched, collect(r) AS rels
FOREACH (x IN rels | DELETE x)
DETACH DELETE post
RETURN [k IN touched WHERE k IS NOT NULL] AS touched;

// 2. delete any non-seed Issue, Solution or Evidence the post left with no relationships
MATCH (n)
WHERE n.key IN $touched
  AND (n:Issue OR n:Solution OR n:Evidence)
  AND coalesce(n.seed, false) = false
  AND NOT (n)--()
DELETE n
```

Removes the post, the claim, submit, propose, supports and refutes edges it created, and any node that this post alone created (so an offensive or injected issue name leaves the Issues page and the candidate list with the post, review M4). MERGEd edges (`HAVE_PROPOSED`, `APPROVE`, `OPPOSE`, `PART_OF`) are kept even when their `post_id` is this post, because later posts may rely on them (review M9); a dangling `post_id` on such an edge is harmless. A seed node is never deleted this way. The operator's guide describes exactly this.

An issue that has been tidied keeps its change record (`CHANGED`), so `NOT (n)--()` is false for it: deleting its last post leaves it on the Issues page with its history. John can merge it away if it is no longer wanted (Q30 deletes the merged issue).

## Worked example

John's drug policy statement, named, with the explicit-stance rule from `05_extraction.md`:

```
(:Person {key:'name:john kintree', name:'John Kintree'})
  -[:POSTED]->(:Post {id:'…', text:'The problem of drug dealing could be reduced by…'})
  -[:CLAIM {post_id}]->(:Issue {key:'drug dealing problem', name:'Drug dealing problem'})
  -[:PROPOSE {post_id}]->(:Solution {key:'decriminalize drug sales', name:'Decriminalize drug sales'})
  -[:PROPOSE {post_id}]->(:Solution {key:'treat drug use as medical issue', name:'Treat drug use as medical issue'})
(:Issue {drug dealing problem})-[:HAVE_PROPOSED]->(:Solution {decriminalize drug sales})
(:Issue {drug dealing problem})-[:HAVE_PROPOSED]->(:Solution {treat drug use as medical issue})
(:Person {john kintree})-[:APPROVE {post_id}]->(:Solution {treat drug use as medical issue})
```

No `PART_OF` (drug dealing is a new top-level issue), no `Evidence`. One `APPROVE`, on "Treat drug use as medical issue", because "Deal with it as a medical issue" is an imperative; none on "Decriminalize drug sales" ("could be reduced by") unless John ticks "I approve this" on the card.

## Phase 1: people and positions

Added 4 October 2026 at Gate 0 of Phase 1. This section is the binding spec for the Phase 1 code; nothing in it is built before it is agreed here. New Cypher lives in the `graph*.py` modules (for example `graph_accounts.py`, `graph_tidy.py`), with relationship types and labels substituted only from whitelists, as before.

### Decisions recorded here

| | Decision |
|---|---|
| Invitations (John, 2 October 2026) | An accepted member enters a person who has agreed in advance: name, email, country, postal code, and how they know each other. The person accepts through an emailed link that works once and chooses their own password. No password is ever sent by email. Emails go from jkintree@gmail.com. Each new person can then enter others. |
| D1 Email | Sent through the Gmail API with only the `gmail.send` permission on John's account, over HTTPS with `httpx`. Behind one function, `mailer.send(to, subject, text) -> bool`, so a platform address can replace it later. |
| D2 Anonymous posts | "Post anonymously" changes what is shown, not who the post belongs to. Every post and stance hangs off the signed-in account, so the person can edit or delete their anonymous posts; on public counts an account's anonymous posts count apart from its named ones (see Q3), so no page links an anonymous post to a name. |
| D3 People from the test weeks | `name:` and `anon:` Persons from 0.1 stay as they are, with their posts and stances. Accounts are new Persons. Nothing is linked or moved automatically. |
| D4 Passwords | At least 10 characters, no other rules. Invitation links last 14 days, password links 1 hour. One live link per person: a new link replaces the old one, and using a link clears it. A password link is sent only to an accepted, active account. "Forgot your password?" for someone entered but not yet accepted sends a fresh invitation link instead, with the same message and limits, so a lost or expired invitation never leaves anyone stuck. |
| D5 Tidying | Only accounts with `admin = true` (John's) move, rename and merge issues. Every change writes a `Change` that every member can read. |
| D6 Entering a person | `ENTERED` from inviter to person, carrying the relationship the inviter declares and `agreed: true` from the form's tick. Any accepted, active member can enter others. |
| D7 Stances | One stance per person and solution from Phase 1 on: a new stance replaces that person's opposite one, by click or by a post made with accounts on, for every Person. Pairs left from 0.1 stay and count both ways (net zero) until that person takes a new stance on that solution. Until `ACCOUNTS_ENABLED` is set, posts and the issue page work exactly as in 0.1 (decision X1, 5 October 2026). |
| D8 Between entry and acceptance | Entry creates the account Person, without a password, and its `ENTERED` in one transaction. Until acceptance the person cannot sign in, post or take a stance, and appears nowhere public. The person may correct their own name, country and postal code when accepting; the relationship stays as declared. The inviter or John may send the invitation again, or withdraw an entry never accepted. |

### Person, extended for accounts

An account is a `Person` with an `email`. Persons from 0.1 have no `email` and none of the properties below, and every constraint below ignores them.

| Property | Value | Notes |
|---|---|---|
| `key` | `acct:<uuid4>` | Never derived from the name or the email, so two people with one name stay two people. |
| `name` | string | Required. Shown on the person's named posts. `clean_name()`, at most 120 characters, and `make_key()` must accept it. |
| `anonymous` | `false` | Anonymity belongs to a post, never to an account. |
| `seed` | `false` | |
| `email` | string | Trimmed and lower-cased before it is stored or looked up; unique. Shown only to the person, the person who entered them, and the back room. |
| `country`, `postal_code` | string | As entered, at most 80 and 20 characters. Shown only where `email` is. |
| `password_hash` | string or null | `scrypt$<n>$<r>$<p>$<salt>$<hash>` from `hashlib.scrypt` (n 16384, r 8, p 1, 16 byte random salt, base64), compared in constant time. Null until accepted, and after a restore. |
| `admin` | bool | `true` only on John's account, set by `scripts/make_admin.py`. |
| `active` | bool | `false` when switched off in the back room: cannot sign in; posts and stances stay. |
| `created_at` | datetime | When the person was entered (the plan's `entered_at`). |
| `accepted_at` | datetime or null | Null until the person accepts. The back room's "invited" means null. |
| `token_hash` | string or null | SHA-256 hex of the live link's secret (`secrets.token_urlsafe(32)`). The secret exists in plain text only inside the outgoing email; it is never stored, logged or shown. |
| `token_purpose` | `invite`, `reset` or null | |
| `token_expires_at` | datetime or null | |

`password_hash` and the three `token_*` properties are read only inside the accounts code: never returned to a template, never logged at any level, never exported.

**Being signed in.** No session store, as with the passphrase. The cookie holds the account key, an expiry thirty days ahead and an HMAC under `SECRET_KEY` over both plus a SHA-256 of the current `password_hash`. A password change or reset therefore signs out every other device. Every request reads the account (Q13) and treats it as signed out when it is missing, not active or not accepted.

### New relationship types and label

| Type | From | To | Properties | Cardinality |
|---|---|---|---|---|
| `ENTERED` | Person (account) | Person (account) | `relationship` (one of `family`, `neighbor`, `friend`, `work`, `school`, `health`, `organization`), `agreed` (`true`), `created_at` | Exactly one into every account except the root, John's, made by `make_admin.py`. Created with the Person in one transaction; never moved; removed only with a Person whose entry is withdrawn. |
| `MADE` | Person (admin) | Change | `created_at` | one per Change |
| `CHANGED` | Change | Issue | `created_at` | one per Change. On a merge it points at the issue that was kept, and the removed issue's earlier `CHANGED` edges move to the kept one. |

| Label | Properties | Notes |
|---|---|---|
| `Change` | `id` (unique uuid), `kind` (`move`, `rename`, `merge`), `created_at`, `details` | `details` is a JSON string, like `Post.payload`. move: `issue_key`, `issue_name`, `from_parent_key`, `from_parent_name`, `to_parent_key`, `to_parent_name` (parents null for top level). rename: `from_key`, `from_name`, `to_key`, `to_name`. merge: `kept_key`, `kept_name`, `merged_key`, `merged_name`, and `moved`, the number of relationships moved per type. |

Changes to existing types:

* `APPROVE` and `OPPOSE` made by a click carry `source: "click"`, `anonymous: false` and `created_at`, and no `post_id`. One per person and solution, as before; now never both (D7).
* `PART_OF` made by tidying carries `created_at` and no `post_id`.
* `Post` gains `edited_at` (datetime, null until its author edits it).

### Constraints and indexes

Added to the startup list, idempotent like the others:

```cypher
CREATE CONSTRAINT person_email IF NOT EXISTS FOR (p:Person) REQUIRE p.email IS UNIQUE;
CREATE CONSTRAINT person_token IF NOT EXISTS FOR (p:Person) REQUIRE p.token_hash IS UNIQUE;
CREATE CONSTRAINT change_id    IF NOT EXISTS FOR (c:Change) REQUIRE c.id IS UNIQUE;
CREATE FULLTEXT INDEX record_names IF NOT EXISTS FOR (n:Issue|Solution|Evidence) ON EACH [n.name];
CREATE FULLTEXT INDEX post_text    IF NOT EXISTS FOR (p:Post) ON EACH [p.text];
```

The token constraint doubles as the index for looking a link up.

### Accounts

**Q12. Enter a person.** One write transaction. Python has already cleaned every field, lower-cased the email, checked the relationship against the list and the tick, and made the link (`token`, `token_hash`). An email that is already taken fails on the constraint, and Python answers that it has been entered already; a double-submitted form takes that path too, so it can never make two accounts. The email is sent only after this commits. An address in anyone's `previous_emails` (change of email, X2) makes nothing and answers `used`, which Python treats as taken; the check sits in the same transaction as the write.

```cypher
MATCH (inviter:Person {key: $inviter_key})
WHERE inviter.active AND inviter.accepted_at IS NOT NULL
OPTIONAL MATCH (earlier:Person) WHERE $email IN coalesce(earlier.previous_emails, [])
WITH inviter, count(earlier) > 0 AS used
FOREACH (_ IN CASE WHEN used THEN [] ELSE [1] END |
  CREATE (p:Person {key: $key, name: $name, anonymous: false, seed: false,
                    email: $email, country: $country, postal_code: $postal_code,
                    admin: false, active: true, created_at: $now,
                    token_hash: $token_hash, token_purpose: 'invite', token_expires_at: $expires_at})
  CREATE (inviter)-[:ENTERED {relationship: $relationship, agreed: true, created_at: $now}]->(p))
RETURN used
```

**Entered moments ago (the double tap check).** Read after Q12 fails on the email constraint: the same inviter entering the same address that has not accepted, since a given time, is a form sent twice, not a duplicate. It answers the key of the person already entered.

```cypher
MATCH (:Person {key: $inviter_key})-[e:ENTERED]->(p:Person {email: $email})
WHERE e.created_at >= $since AND p.accepted_at IS NULL
RETURN p.key AS key
```

**John's root account.** Made once by `make_admin.py`: admin, active, no `ENTERED`, no link and no password, so nothing is sent and it cannot sign in until "Forgot your password?" gives it a link (Q17). An email already taken fails on the same constraint as Q12.

```cypher
CREATE (p:Person {key: $key, name: $name, anonymous: false, seed: false,
                  email: $email, country: $country, postal_code: $postal_code,
                  admin: true, active: true, created_at: $now})
```

**Q13. The signed-in account**, on every request:

```cypher
MATCH (p:Person {key: $key})
WHERE p.active AND p.accepted_at IS NOT NULL
RETURN p.key AS key, p.name AS name, p.email AS email, p.admin AS admin, p.password_hash AS password_hash
```

**Q14. Sign in.** Python checks the password against `password_hash` and gives one answer for a wrong password, an unknown email, an account not yet accepted and one switched off.

```cypher
MATCH (p:Person {email: $email})
RETURN p.key AS key, p.password_hash AS password_hash, p.active AS active, p.accepted_at AS accepted_at
```

**Q15. Open a link.** Python compares `purpose` with the page (accept or reset) and `expires_at` with now. No row means the link was used, replaced, withdrawn or never existed; the page cannot tell which and does not try.

```cypher
MATCH (p:Person {token_hash: $token_hash})
OPTIONAL MATCH (inviter:Person)-[e:ENTERED]->(p)
RETURN p.key AS key, p.name AS name, p.email AS email, p.country AS country,
       p.postal_code AS postal_code, p.active AS active, p.accepted_at AS accepted_at,
       p.token_purpose AS purpose, p.token_expires_at AS expires_at,
       inviter.name AS inviter_name, e.relationship AS relationship
```

**Lock first, then check** (Q16, Q17, Q18, Q21, as Q23, Q24 and Q28 do): each statement matches the person, takes the write lock with the no-op `SET p.key = p.key`, and only then checks its conditions. A transaction that matched before another one committed waits for it and then sees what it left: two accepts on one link succeed once, a withdrawal racing an accept leaves the accepted account, and a new link never lands on an account accepted meanwhile. The no-op `SET x.key = x.key` (or `x.id = x.id`) is safe only where that value never changes (Person keys, Post ids, Solution keys); a no-op on `token_hash` could write a stale value back. An Issue, whose key a rename changes, is locked with a transient property instead (`SET i.tidy_lock = true REMOVE i.tidy_lock`, never committed), because the no-op reads its value before the lock is granted and would write a stale key back.

**Q16. Accept an invitation.** The link is checked again after the lock, so a form sent twice accepts once and the second sees no row.

```cypher
MATCH (p:Person {token_hash: $token_hash})
SET p.key = p.key
WITH p
WHERE p.token_hash = $token_hash AND p.token_purpose = 'invite' AND p.token_expires_at > $now AND p.active
SET p.name = $name, p.country = $country, p.postal_code = $postal_code,
    p.password_hash = $password_hash, p.accepted_at = $now,
    p.token_hash = null, p.token_purpose = null, p.token_expires_at = null
RETURN p.key AS key
```

**Q17. A new link.** Sending an invitation again (inviter or back room) and asking for a password link both replace whatever link the person had.

```cypher
// invitation sent again: only while not accepted
MATCH (p:Person {key: $key})
SET p.key = p.key
WITH p
WHERE p.accepted_at IS NULL AND p.active
SET p.token_hash = $token_hash, p.token_purpose = 'invite', p.token_expires_at = $expires_at
WITH p
OPTIONAL MATCH (inviter:Person)-[e:ENTERED]->(p)
RETURN p.email AS email, p.name AS name, inviter.name AS inviter_name, e.relationship AS relationship;

// "Forgot your password?": an accepted, active account gets a password link; someone entered
// but not yet accepted gets a fresh invitation link; anyone else gets nothing, and the page
// says the same thing either way
MATCH (p:Person {email: $email})
SET p.key = p.key
WITH p
WHERE p.active
WITH p, CASE WHEN p.accepted_at IS NULL THEN 'invite' ELSE 'reset' END AS purpose
SET p.token_hash = $token_hash, p.token_purpose = purpose,
    p.token_expires_at = CASE purpose WHEN 'invite' THEN $invite_expires_at ELSE $reset_expires_at END
WITH p, purpose
OPTIONAL MATCH (inviter:Person)-[e:ENTERED]->(p)
RETURN p.email AS email, p.name AS name, purpose, inviter.name AS inviter_name, e.relationship AS relationship
```

The inviter's version (`RESEND_BY_INVITER`) starts from the entry instead, so only the person who entered them can send again; the rest is the same.

```cypher
MATCH (:Person {key: $inviter_key})-[:ENTERED]->(p:Person {key: $key})
SET p.key = p.key
WITH p
WHERE p.accepted_at IS NULL AND p.active
SET p.token_hash = $token_hash, p.token_purpose = 'invite', p.token_expires_at = $expires_at
WITH p
OPTIONAL MATCH (inviter:Person)-[e:ENTERED]->(p)
RETURN p.email AS email, p.name AS name, inviter.name AS inviter_name, e.relationship AS relationship
```

Code takes the inviter's form whenever an inviter key is given, even an empty one, and the unscoped form only for `None`. John's root account is made by `make_admin.py` with no link and no `ENTERED`, and nothing is sent (decision X3, 5 October 2026); being not yet accepted, it gets its first link from the "Forgot your password?" statement above, sent by the site from its own settings, in John's own wording (no inviter). The back room's "Send a password link" uses the second with the account's key in place of the email and only for an accepted account. Python sends the invitation email for `invite` (John's own wording when there is no inviter) and the password email for `reset`. Every new link draws on one limit per address (three an hour), shared by "Forgot your password?", a member's "Send the invitation again" and the back room. Only the anonymous "Forgot your password?" form also has a limit per minute for the whole site; no member's or back room button takes from it, so whoever drains it blocks nothing else (second review, 5 October 2026).

**Q18. Choose a new password through a link.**

```cypher
MATCH (p:Person {token_hash: $token_hash})
SET p.key = p.key
WITH p
WHERE p.token_hash = $token_hash AND p.token_purpose = 'reset' AND p.token_expires_at > $now
  AND p.active AND p.accepted_at IS NOT NULL
SET p.password_hash = $password_hash,
    p.token_hash = null, p.token_purpose = null, p.token_expires_at = null
RETURN p.key AS key
```

**Q19. Change password while signed in.** Python has checked the current password first. Any pending password link stops working too.

```cypher
MATCH (p:Person {key: $key})
SET p.password_hash = $password_hash,
    p.token_hash = null, p.token_purpose = null, p.token_expires_at = null
```

**Q19a. Who entered an account** (`WHO_ENTERED`), for the account page's "Entered by" line. John's root has no `ENTERED` edge, so no row comes back and the line is left out.

```cypher
MATCH (inviter:Person)-[e:ENTERED]->(:Person {key: $key})
RETURN inviter.name AS inviter_name, e.relationship AS relationship, e.created_at AS entered_at
```

**Q19b. One's own details** (`OWN_DETAILS`), for the form on the account page.

```cypher
MATCH (p:Person {key: $key})
RETURN p.name AS name, p.country AS country, p.postal_code AS postal_code
```

**Q19c. Change one's own details** (`SET_DETAILS`, revision round R11). The key comes from the cookie only; Python has cleaned the name as on acceptance and needs a name and a country. The postal code may be empty (John, 18 October 2026). Posts keep the `display_name` they were posted with.

```cypher
MATCH (p:Person {key: $key})
WHERE p.active AND p.accepted_at IS NOT NULL
SET p.name = $name, p.country = $country, p.postal_code = $postal_code
```

**Q20. People one has entered**, and, without the first `MATCH`, the back room list of every account:

```cypher
MATCH (me:Person {key: $key})-[e:ENTERED]->(p:Person)
RETURN p.key AS key, p.name AS name, p.email AS email, e.relationship AS relationship,
       e.created_at AS entered_at, p.accepted_at AS accepted_at, p.active AS active,
       p.token_purpose AS purpose, p.token_expires_at AS expires_at
ORDER BY e.created_at DESC
```

The back room version starts `MATCH (p:Person) WHERE p.email IS NOT NULL OPTIONAL MATCH (inviter:Person)-[e:ENTERED]->(p)` and also returns `inviter.name` and `inviter.email` (R5: two people can share a name; back room only).

**Q21. Withdraw an entry never accepted.** Only while the person has nothing but the `ENTERED` edge; an accepted account is switched off instead.

```cypher
MATCH (:Person {key: $inviter_key})-[:ENTERED]->(p:Person {key: $key})
SET p.key = p.key
WITH p
WHERE p.accepted_at IS NULL AND COUNT { (p)--() } = 1
DETACH DELETE p
RETURN count(*) AS withdrawn
```

The back room version (`WITHDRAW_ANY`) matches any inviter. A person nobody entered, John's root, has no `ENTERED` edge and so cannot be withdrawn.

```cypher
MATCH (:Person)-[:ENTERED]->(p:Person {key: $key})
SET p.key = p.key
WITH p
WHERE p.accepted_at IS NULL AND COUNT { (p)--() } = 1
DETACH DELETE p
RETURN count(*) AS withdrawn
```

**Q22. Switch an account off or on** (back room): `MATCH (p:Person {key: $key}) WHERE p.email IS NOT NULL AND NOT p.admin SET p.active = $active`. John's own account cannot be switched off from the page.

### Stances

One stance per person and solution (D7). **Q23** takes write locks on the person and the solution before it reads, the same trick as the `PART_OF` statement, so a quick approve, oppose, withdraw from two tabs is applied in order and always leaves one stance or none.

```cypher
// set: {stance} is APPROVE or OPPOSE and {other} the opposite, both from STANCE_TYPES
MATCH (p:Person {key: $person_key}), (s:Solution {key: $solution_key})
SET p.key = p.key, s.key = s.key
WITH p, s
OPTIONAL MATCH (p)-[old:{other}]->(s)
DELETE old
WITH DISTINCT p, s
MERGE (p)-[r:{stance}]->(s)
ON CREATE SET r.source = 'click', r.anonymous = false, r.created_at = $now;

// withdraw
MATCH (p:Person {key: $person_key}), (s:Solution {key: $solution_key})
SET p.key = p.key, s.key = s.key
WITH p, s
OPTIONAL MATCH (p)-[r:APPROVE|OPPOSE]->(s)
DELETE r
```

For a post made with `ACCOUNTS_ENABLED` set (always an account's), the write path's statement 4b becomes the same set statement with the post's properties: `ON CREATE SET r.post_id = $post_id, r.anonymous = $anonymous, r.created_at = $now ON MATCH SET r.last_post_id = CASE WHEN r.post_id = $post_id THEN r.last_post_id ELSE $post_id END`, so the one-stance rule holds however an account takes a stance. Since 11 November 2026 (review after John's "Asking" email) the `CASE` keeps `last_post_id` when the post writing is the one that took the stance: a typo fix on that post runs the statement again under its id, and it took the place of the later post that said the same, which lost its chips and lines. `HAVE_PROPOSED` (statement 3) takes the same `CASE`. With `ACCOUNTS_ENABLED` unset, 4b stays the 0.1 statement and the issue page uses the 0.1 Q4 (decision X1): the live site does not change until rollout.

A stance that a post made and a click later replaced or withdrew is gone from that post's "show what was added" list; the statement itself is unchanged.

**Q58. The member's own stances** (John, 9 November 2026), read for the panel above the form and returned as `held` by `/api/candidates`, so the form says "You approve this already." beside a solution the member holds a stance on ("no position" there never withdraws it). Read only, `$person_key` the signed-in account (signed out, nothing is read); a 0.1 pair holding both stances says neither.

```cypher
MATCH (:Person {key: $person_key})-[r:APPROVE|OPPOSE]->(s:Solution)
WITH s, collect(DISTINCT type(r)) AS kinds
WHERE size(kinds) = 1
RETURN s.key AS key, kinds[0] AS stance
```

**Q59. Posts whose stance was replaced stay listed** (John, 10 November 2026). A post whose only tie to a solution was its stance dropped off the solution's page (Q51) and its issue's page (Q6) once that stance was replaced. One stance per person (D7) deletes the old edge, so a writer's anonymous post opposing a solution vanished when they approved it again in a named post. And `last_post_id` moves on to the latest post that says the same stance, so a middle post vanished too. The post's stored card (`payload`) still says it. So Q6 and Q51 also take every post whose card approves or opposes the solution, or, on an issue page, one of the issue's solutions (or a sub-issue's), and add those ids (`$stance_ids`) to the ids their edges give. Cypher finds the cards that name the key; `graph_item_pages.stance_posts` keeps those whose solution row with that key says approve or oppose. A key is letters, digits and single spaces (`text.normalise`), so the quoted key is exactly how the card's JSON writes it. The scan follows the number of posts. Ask reads Q6 and Q51 for the posts behind an issue or a solution, so it reads these posts too; its stance rows (Q40) are unchanged. Nothing is written: posts that dropped off before this change come back as it deploys. The post shows as it does today, with no chips or lines for a stance it no longer holds (Q7). Q6 moved to `app/graph_item_pages.py` with Q51, and `graph.issue_posts` calls it there. Since 11 November 2026 (review after John's "Asking" email) an edit keeps on the stored card each approve or oppose row of the card it had that the edit card did not show with a position and the edit does not hold (`routes_own_posts.kept_positions`, stored by Q25's `payload_json`): the edit card is built from the post's live edges, so a typo fix on a post whose stance was taken over saved a card without it, and Q59 dropped the post again. A row the writer saw and took out is not kept, and nothing is written to the stances.

```cypher
// Q59 for a solution: WITH [$key] AS keys, then the shared tail.
// Q59 for an issue: its solutions and its sub-issues' solutions.
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
WITH i, collect(child) AS children
UNWIND [i] + children AS x
MATCH (x)-[:HAVE_PROPOSED]->(s:Solution)
WITH collect(DISTINCT s.key) AS keys
// the shared tail
MATCH (post:Post)
WHERE any(key IN keys WHERE post.payload CONTAINS '"' + key + '"')
RETURN post.id AS id, post.payload AS payload, keys
```

**Q4, revised** (with `ACCOUNTS_ENABLED` set; until then Q4 as in 0.1). Solutions are ranked by net support. A 0.1 Person who holds both stances counts once each way, so adds nothing net. `$me` is the signed-in account key, or null, which matches nothing.

```cypher
MATCH (i:Issue {key: $key})-[:HAVE_PROPOSED]->(s:Solution)
OPTIONAL MATCH (pp:Person)-[pr:PROPOSE]->(s)
OPTIONAL MATCH (pa:Person)-[:APPROVE]->(s)
OPTIONAL MATCH (po:Person)-[:OPPOSE]->(s)
WITH s, count(DISTINCT pp.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END) AS proposers,
     count(DISTINCT pa) AS approves, count(DISTINCT po) AS opposes
OPTIONAL MATCH (:Person {key: $me})-[mine:APPROVE|OPPOSE]->(s)
WITH s, proposers, approves, opposes, head(collect(type(mine))) AS my_stance
OPTIONAL MATCH (ev:Evidence)-[r:SUPPORTS|REFUTES]->(s)
WITH s, proposers, approves, opposes, my_stance,
     [x IN collect(DISTINCT {key: ev.key, name: ev.name, url: ev.url, stance: type(r)})
        WHERE x.key IS NOT NULL] AS evidence
RETURN s.key AS key, s.name AS name, proposers, approves, opposes, my_stance, evidence
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
```

Proposers are counted by account and anonymity (D2): an account's anonymous proposal counts apart from its named one; a missing flag is named, so records from the test weeks count as before.

Display stays raw counts ("proposed by 2 · approved by 3 · opposed by 1"); the net figure orders the list and is never shown.

### Own posts

Posts by an account are credited as before: `POSTED` from the account, `display_name` the account's name or null when anonymous, `anonymous` on the post and its edges. On public counts of people made from posts, an account's anonymous posts count apart from its named ones, so no page can link an anonymous post to a name: the identity counted is the `Person` key plus whether the edge is anonymous. In Q3 an account with one named and one anonymous claim on an issue reads 2 people, 2 claims, listed as its name and "Anonymous"; two anonymous claims by one account count once, as "Anonymous".

**Q7, revised.** The feed and the issue page also return `post.edited_at` and `EXISTS { (:Person {key: $me})-[:POSTED]->(post) } AS mine`. The author's key is never returned to a template.

**Q24. Is this my post?** Every edit and delete starts here, on the server, inside the write transaction; hiding the buttons is not the check. It locks the post, so a second delete or edit from another tab waits, then finds the post gone and says so.

```cypher
MATCH (:Person {key: $me})-[:POSTED]->(post:Post {id: $id})
WHERE coalesce(post.seed, false) = false
SET post.id = post.id
RETURN post.id AS id, post.text AS text, post.anonymous AS anonymous,
       post.payload AS payload, post.created_at AS created_at
```

**Delete** is Q11 unchanged, after Q24.

**Q25. Edit.** One write transaction, under the same post id, in this order: (1) Q11 statement 1 without the final `DETACH DELETE post`, so the post's `CLAIM`, `SUBMIT`, `PROPOSE`, `SUPPORTS` and `REFUTES` edges go and their touched element ids are kept; (2) write path statements 3 to 5b from the edited card with the same `post_id` and person, and the `anonymous` chosen on the edit page; (3) Q11 statement 2 on the touched ids, so only what the new version no longer uses is removed; (4) the post itself:

```cypher
MATCH (post:Post {id: $id})
SET post.text = $text, post.payload = $payload, post.source = $source,
    post.extraction_raw = $extraction_raw, post.model = $model, post.latency_ms = $latency_ms,
    post.edited_at = $now, post.anonymous = $anonymous, post.display_name = $display_name
```

and (5) the stances this post made, which MERGE kept through step 2:

```cypher
MATCH (:Person {key: $me})-[r:APPROVE|OPPOSE]->(:Solution)
WHERE r.post_id = $id
SET r.anonymous = $anonymous
```

`created_at` stays, so the post keeps its place in the feed. Since the revision round (R4, John, 16 October 2026) the writer may switch between their name and Anonymous at any time, either way: the post and every edge carrying its `post_id` take the new choice, so the public counts keep named and anonymous apart as before.

The edit card is built from the post's current edges (Q7's structure query for this one post, with issue names from Q2), not from its stored `payload`, so an issue renamed or merged since shows as it is now and is never made again; the stored payload gives only evidence links. A solution's position on the card is the stance edge this post still holds, so a stance a click has since replaced shows as no position. When the card is resolved for saving, a solution this post itself proposes is proposed again (its own `HAVE_PROPOSED` link is left out of the candidates), never read as a position on a solution already listed (GitHub issue 4's rule); so an unchanged edit leaves the post's edges as they were. MERGEd edges (`HAVE_PROPOSED`, `APPROVE`, `OPPOSE`, `PART_OF`) stay, as with delete: a position added in the edit is taken (Q23 rules), a position removed from the card is not withdrawn; that is done with the buttons.

**Q36. My Statements** (no-cost extra X1, added 20 October 2026; read only, no schema change). Your account lists the member's own posts, anonymous ones included, newest first, 50 at a time (`$limit` is one more than shown, to know whether to offer more). The feed's Q7 flags and structure query then decorate them as on the Write page.

```cypher
MATCH (:Person {key: $me})-[:POSTED]->(post:Post)
WHERE coalesce(post.seed, false) = false
RETURN post.id AS id, post.text AS text, post.display_name AS display_name,
       post.anonymous AS anonymous, post.created_at AS created_at, post.seed AS seed
ORDER BY post.created_at DESC
LIMIT $limit
```

### Search

Search does not need accounts: it works behind the passphrase too. It ships with the rest of Phase 1, since its pages build on the Phase 1 access code. The query is cut to 200 characters and ten words, lower-cased, and every Lucene special character (`+ - & | ! ( ) { } [ ] ^ " ~ * ? : \ /`) is escaped with a backslash; every word must then match, as written or as the start of a word (`+(housing housing*) +(costs costs*)`), so a second word narrows the results, as the page's "Try another word, or fewer words" says. An empty query shows the normal Issues list. Search by meaning (embeddings, GitHub issue 2) and event dates belong to Phase 3.

**Q26. Names.**

```cypher
CALL db.index.fulltext.queryNodes('record_names', $query) YIELD node, score
WITH node, score ORDER BY score DESC LIMIT 30
OPTIONAL MATCH (node)<-[:HAVE_PROPOSED]-(home:Issue)
OPTIONAL MATCH (node)-[:SUPPORTS|REFUTES]->(target)
OPTIONAL MATCH (target)<-[:HAVE_PROPOSED]-(target_home:Issue)
WITH node, score, collect(DISTINCT home.key) AS solution_homes,
     collect(DISTINCT CASE WHEN target:Issue THEN target.key ELSE target_home.key END) AS evidence_homes
RETURN labels(node)[0] AS label, node.key AS key, node.name AS name, score,
       solution_homes, evidence_homes
ORDER BY score DESC
```

Python picks each result's link: an issue to itself, a solution to its first issue, evidence to the first issue it is about directly or through a solution. Evidence about other evidence only is listed without a link.

**Q27. Posts.** Rows are decorated like the feed, so their chips link to issue pages. `$limit` is 20 for the search page; a question asked of the whole database reads 60 (`ask.RECORD_SEARCHED_POSTS`, since 9 December 2026).

```cypher
CALL db.index.fulltext.queryNodes('post_text', $query) YIELD node, score
WITH node, score ORDER BY score DESC LIMIT $limit
RETURN node.id AS id, node.text AS text, node.display_name AS display_name,
       node.anonymous AS anonymous, node.created_at AS created_at, node.seed AS seed,
       node.edited_at AS edited_at
```

### Tidying the issue tree

Admin accounts only (D5). Each statement below runs in one write transaction with Q31, so a change and its record land together or not at all. Both issues are locked first with the transient property (`SET i.tidy_lock = true REMOVE i.tidy_lock`), and read only after the lock, in a later statement. The one-level rule of `PART_OF` holds after every change: no sub-issue of a sub-issue, no issue part of itself.

**Q28. Move.** Since 2 November 2026 (John: no sub-issues) only makes a sub-issue already in the record top level; nothing is put under another issue any more. An issue already top level answers "same". The change's `details` keep `to_parent_key` and `to_parent_name` (both null), so older "moved under" changes and new ones read alike.

```cypher
// 0. lock the issue first: keys is [key]
MATCH (i:Issue) WHERE i.key IN $keys SET i.tidy_lock = true REMOVE i.tidy_lock;

// top level
MATCH (child:Issue {key: $key})-[old:PART_OF]->(:Issue)
DELETE old
```

**Q29. Rename.** The name goes through `clean_name()` and the key through `make_key()`. When the new key is the issue's own key only the name changes. When another issue has that key the rename is refused and the page suggests a merge; the constraint backs this up. Issue keys only: a solution or evidence may share a name with an issue (GitHub issue 1).

```cypher
MATCH (i:Issue {key: $key})
WHERE NOT EXISTS { MATCH (other:Issue {key: $new_key}) WHERE other <> i }
SET i.name = $new_name, i.key = $new_key
RETURN i.key AS key
```

**Q30. Merge issue B into issue A.** Every relationship of B moves to A with its properties, one statement per type, plain Cypher, no APOC. A keeps its own place in the tree.

```cypher
// 0. lock both issues (keys is [kept, merged]), then read their names; refuse when A and B
//    are the same issue or one is gone
MATCH (i:Issue) WHERE i.key IN $keys SET i.tidy_lock = true REMOVE i.tidy_lock;
MATCH (a:Issue {key: $kept}), (b:Issue {key: $merged}) WHERE a <> b
RETURN a.name AS kept_name, b.name AS merged_name;
// 1. a PART_OF between the two goes (no self-loop)
MATCH (a:Issue {key: $kept})-[r:PART_OF]-(b:Issue {key: $merged}) DELETE r;
// 2. claims
MATCH (p:Person)-[r:CLAIM]->(b:Issue {key: $merged}), (a:Issue {key: $kept})
CREATE (p)-[n:CLAIM]->(a) SET n = properties(r) DELETE r;
// 3. evidence about B; {rel} is SUPPORTS, then REFUTES, from EVIDENCE_TYPES
MATCH (e:Evidence)-[r:{rel}]->(b:Issue {key: $merged}), (a:Issue {key: $kept})
CREATE (e)-[n:{rel}]->(a) SET n = properties(r) DELETE r;
// 4. solutions: A keeps its own link when it already has one, so stances follow the solution
MATCH (b:Issue {key: $merged})-[r:HAVE_PROPOSED]->(s:Solution), (a:Issue {key: $kept})
MERGE (a)-[n:HAVE_PROPOSED]->(s) ON CREATE SET n = properties(r)
DELETE r;
// 5. B's sub-issues: under A when A is top level, otherwise under A's parent
MATCH (c:Issue)-[r:PART_OF]->(b:Issue {key: $merged}), (a:Issue {key: $kept})
OPTIONAL MATCH (a)-[:PART_OF]->(ap:Issue)
WITH c, r, coalesce(ap, a) AS parent
MERGE (c)-[n:PART_OF]->(parent) ON CREATE SET n = properties(r)
DELETE r;
// 6. B's own parent link goes; A does not move
MATCH (b:Issue {key: $merged})-[r:PART_OF]->(:Issue) DELETE r;
// 7. earlier change records about B now point at A
MATCH (c:Change)-[r:CHANGED]->(b:Issue {key: $merged}), (a:Issue {key: $kept})
CREATE (c)-[n:CHANGED]->(a) SET n = properties(r) DELETE r;
// 8. plain DELETE, not DETACH: if any relationship was missed the whole merge fails
MATCH (b:Issue {key: $merged}) DELETE b
```

Statement 5 cannot make a sub-issue of a sub-issue: a sub-issue has no children, so A's parent is top level. The counts of each type moved go into the Change's `details`. Posts that claimed B now show A in their chips, because their `CLAIM` edges point at A under the same `post_id`; their saved `payload` text is not rewritten.

The kept issue keeps its own `seed` value: merging a seed issue into an issue made by a post does not make the kept issue a seed issue. `scripts.seed --reset` without `--force` refuses after any merge in any case, because `non_seed_count()` counts every node whose `seed` is not true, except accounts, and the merge's change record is such a node.

**Q31. The change record**, inside the same transaction:

```cypher
MATCH (p:Person {key: $person_key}), (i:Issue {key: $issue_key})
CREATE (c:Change {id: $id, kind: $kind, created_at: $now, details: $details})
CREATE (p)-[:MADE {created_at: $now}]->(c)
CREATE (c)-[:CHANGED {created_at: $now}]->(i)
```

**Q32. Changes, newest first**, for the Changes page:

```cypher
MATCH (p:Person)-[:MADE]->(c:Change)
OPTIONAL MATCH (c)-[:CHANGED]->(i:Issue)
RETURN c.id AS id, c.kind AS kind, c.created_at AS created_at, c.details AS details,
       p.name AS by, i.key AS issue_key, i.name AS issue_name
ORDER BY c.created_at DESC, c.id DESC
LIMIT 200
```

**Q1, revised.** `last_activity` ignores `CHANGED` and a `PART_OF` with no `post_id` (made by a move, Q28, or by the seed's issues block): `OPTIONAL MATCH (i)-[r]-() WHERE type(r) <> 'CHANGED' AND NOT (type(r) = 'PART_OF' AND r.post_id IS NULL)`. So tidying an issue, a move included, does not move it or its parent up "Most recent". (The seed's `PART_OF` edges carry the seed's first date, the same as its issues' `created_at`, so the seed's order does not change.) People are counted by account and anonymity (D2): an account's anonymous claims count apart from its named ones, as on the issue page (Q3); records from the test weeks count as before.

### Back room, seed, export and restore

**Q10, revised.** "Reset to seed" keeps accounts and who entered whom, so nobody is locked out by a reset; everything else goes, including change records:

```cypher
MATCH (n) WHERE NOT (n:Person AND n.email IS NOT NULL) DETACH DELETE n
```

`scripts/seed.py --reset` follows the same rule, and counts accounts as neither seed nor non-seed when it decides whether to refuse.

The count that makes `scripts/seed.py --reset` refuse ignores accounts:

```cypher
MATCH (n) WHERE coalesce(n.seed, false) = false AND NOT (n:Person AND n.email IS NOT NULL)
RETURN count(n) AS n
```

**Reload seed** adds only seed statements that are missing. When every seed statement is present it writes nothing, so a seed issue that John renamed or merged does not come back under its old name. When some are missing (deleted in the back room), each seed issue name in the issues block and in the seed posts loaded again is first read as the issue it became, following every rename and merge in the change records, so the old name does not come back that way either. A seed issue that John moved, or kept in a merge, keeps the place it has: its seed parent is not applied again, in the issues block or in the posts loaded again, so a reload never undoes a move either. The history it reads includes moves, all of them, oldest first, not Q32's newest 200:

```cypher
MATCH (c:Change) WHERE c.kind IN ['rename', 'merge', 'move']
RETURN c.kind AS kind, c.details AS details, c.created_at AS created_at
ORDER BY c.created_at, c.id
```

**Q33. Export, version 2.** `Change` (identity `id`) joins the labels; `ENTERED` (Person to Person), `MADE` (Person to Change) and `CHANGED` (Change to Issue) join the types. `password_hash`, `token_hash`, `token_purpose` and `token_expires_at` are left out of every node. Restore accepts versions 1 and 2. A restored account keeps `accepted_at` but has no password, and its owner uses "Forgot your password?".

## Phase 2: evidence that checks itself

Added 20 October 2026, before any Phase 2 code. Properties only: no new label, no new relationship type, no new constraint or index. Everything here is written only when `EVIDENCE_CHECK_ENABLED` is set; unset, the write path is exactly the Phase 1 one and these properties stay absent (read queries treat absent as null).

### The check on the evidence edge

A post's `SUPPORTS` or `REFUTES` edge (Evidence to Issue, Solution or Evidence) gains three properties, set in the same CREATE as the edge, from the card:

| Property | Type | Meaning |
|---|---|---|
| `check` | string or null | How the page behind the evidence's link was read for this claim: `supports`, `refutes`, `unclear` (read, but the page does not clearly say either way, or the quote was not found on the page), `unread` (the page could not be opened or read), or null (not checked: no link, no reading service, flag off, the writer posted before the check came back, or a link that is not a web page and "cannot be read yet"). |
| `check_quote` | string or null | The sentence from the page the reading rests on, at most 500 characters. Null unless `check` is `supports` or `refutes`. Checked in Python to appear on the fetched page (whitespace normalised) before it is ever stored. |
| `checked_at` | datetime or null | When the page was read. |

The edge type stays the writer's choice. "The writer disagreed with the reading" is `(type(r) = 'SUPPORTS' AND r.check = 'refutes') OR (type(r) = 'REFUTES' AND r.check = 'supports')`. Nothing is blocked or deleted because of it (flag, never delete).

The card sends the check with each evidence row; the server does not trust it blindly. A row's `check` is kept only when the server's own cache (below) holds a reading of the same URL, for the same target, with the same verdict and quote; otherwise the row is stored with `check = null`. So a tester cannot write a reading the site never made. The statement the reading was made with does not have to match: a writer who tidies the statement after the link was read keeps the reading, since it was of the same page for the same claim (`check.confirmed`, decided 20 October 2026). "The same target" is the one the row lands on: a row whose `about` names nothing on the card or in the record, and so falls back to the card's first issue, keeps no reading, and of two rows with the same evidence name only the first, the one written, can carry one (`check.kept_checks`, 20 October 2026).

### Source facts on Evidence

`Evidence` is shared (MERGE by key, like `url`), so what the page says about itself is stored once, when it is first read:

| Property | Type | Meaning |
|---|---|---|
| `source_type` | string or null | One of `news`, `research`, `government`, `reference`, `organisation`, `blog`, `other`. |
| `source_primary` | bool or null | True for a primary source (the original study, record, data or first hand account), false for a report about one, null when it cannot be told. |
| `source_published` | string or null | `YYYY-MM-DD`, `YYYY-MM` or `YYYY` as the page gives it; null when the page gives no date. For a reference work (an encyclopedia or dictionary page), which is kept up to date, the date it was last updated rather than first written. |
| `source_checked_at` | datetime or null | When these were set. |

Written with `coalesce` so the first reading wins and a later post never overwrites them, and only when the post's evidence row carries a kept check of the same URL as `e.url`:

```cypher
// 5, extended. $source is null unless the row's check was kept and its url is the evidence's url.
MERGE (e:Evidence {key: $evidence_key})
ON CREATE SET e.name = $evidence_name, e.url = $url, e.created_at = datetime(), e.seed = false
ON MATCH  SET e.url = coalesce(e.url, $url)
WITH e
FOREACH (_ IN CASE WHEN $source IS NOT NULL AND e.url = $url AND e.source_checked_at IS NULL THEN [1] ELSE [] END |
  SET e.source_type = $source.type, e.source_primary = $source.primary,
      e.source_published = $source.published, e.source_checked_at = datetime())
WITH e
MATCH (p:Person {key: $person_key})
CREATE (p)-[:SUBMIT {post_id: $post_id, anonymous: $anonymous, created_at: datetime()}]->(e);

// 5b, extended.
MATCH (e:Evidence {key: $evidence_key}), (t:Issue {key: $target_key})
CREATE (e)-[:SUPPORTS {post_id: $post_id, created_at: datetime(),
                       check: $check, check_quote: $check_quote, checked_at: $checked_at}]->(t);
```

Editing one's own post (Q24, Q25) recreates the post's evidence edges from the card, so a check travels the same way: kept when the edited row still carries a kept check, null otherwise. On an edit a check is also kept when it is the one the record already holds on this post's edge for the same evidence, target and link (Q35 below), so an edit after a restart does not lose it; a kept stored check keeps its `checked_at` and leaves the source facts alone. The edit card shows each row's stored check and does not read the page again unless the link or what it is about changes.

The extended statements 5 and 5b live in `app/graph_evidence.py` (graph.py is near its 500 line limit); they use the transaction's `$now`, like every other write statement, where the sketch above says `datetime()`, and `e.seed = $seed` where it says `false`, as the Phase 1 statement 5 does.

```cypher
// Q35. The checks one post holds, for the edit card and the edit's save.
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
WHERE r.post_id = $post_id AND r.check IS NOT NULL
RETURN e.key AS evidence_key, t.key AS target_key, e.url AS url, r.check AS check,
       r.check_quote AS check_quote, r.checked_at AS checked_at,
       e.source_type AS source_type, e.source_primary AS source_primary, e.source_published AS source_published
```

The link compared on an edit is the one in the post's stored payload, not `e.url`, which may be an earlier post's.

### Agreement with other evidence (computed, never stored)

Source confidence's fourth part is counted when a page is shown, not stored, so it is always current. For one evidence item `e` and the thing `t` it is about:

```cypher
// Q34. Agreement on one target. $keys: the evidence keys shown for t.
// Not run as written: Q39 below answers it for a whole issue page in one read.
MATCH (other:Evidence)-[r:SUPPORTS|REFUTES]->(t {key: $target_key})
WHERE other.key IN $keys
WITH other.key AS key, collect(DISTINCT type(r)) AS stances
RETURN key, stances
```

Python then says, for each item, how many other items on the same target take the same side and how many the other side.

**Q39. Source confidence on one issue page** (days 7 and 8, added 20 October 2026; read only). With `EVIDENCE_CHECK_ENABLED` set, the issue page makes this one extra read and leaves Q4 (either form) and Q5 exactly as they are; unset, it is never run and the page is Phase 1's. It answers Q34 for the issue and all its solutions in one round trip: one row per evidence edge into the issue or one of its proposed solutions, with the edge's reading and the evidence's source facts. It lives in `app/graph_evidence.py`.

```cypher
// Q39. $key: the issue shown.
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (i)-[:HAVE_PROPOSED]->(s:Solution)
WITH i, collect(s) AS solutions
UNWIND [i] + solutions AS t
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
RETURN CASE WHEN t:Issue THEN 'issue' ELSE 'solution' END AS target_kind, t.key AS target_key,
       e.key AS evidence_key, type(r) AS stance, r.check AS check,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published
```

Python (`app/confidence.py`, no Cypher) groups the rows by target (kind and key, since an issue and a solution may share a key). For an item `e` shown under one side on `t`, "say the same" counts the other evidence items with an edge of that side into `t`, and "disagree" those with an edge of the other side; an item never counts itself, and an item cited on both sides of `t` counts once on each. Type, date and primary or secondary come from the source facts only when `source_known`.

**The disagreement line, when one evidence item is cited about the same target by several posts** (decided 20 October 2026). Each post's edge carries its own reading. Under "Supported by", "The page was read as arguing against this." shows when **any** post's `SUPPORTS` edge from `e` to `t` has `check = 'refutes'`; under "Refuted by", "The page was read as supporting this." shows when any `REFUTES` edge from `e` to `t` has `check = 'supports'`. Edges that agree with their reading, or have none, do not cancel it. Why any rather than most: every reading is of the same page for the same claim, so readings rarely differ, and when one does, the reader should hear it (flag, never delete). Readings on other targets never count.

### What is never stored

The page text, the raw response of the reading service, and the suggestions the page prompted. Suggestions the writer ticks become ordinary card rows and are written like any other row. The raw response goes to DEBUG logs only.

### The check cache (process memory, not the database)

`app/check.py` keeps, for the life of the process, the last 500 readings keyed by (URL, target name, statement hash), each with its verdict, quote and source facts. It lets the write path confirm a check (above) and keeps the same link from being read twice in a session. A restart empties it; a post made across a restart is stored with `check = null`. An `unread` reading is kept so a post can still confirm it, but it is never answered from the cache: the next request for that link reads it again, under the usual limits, and its new reading replaces the old (Beth, 2 November 2026: Marketplace's site refuses our reader, the backup reader most likely failed that once, and the link then said "Could not open this page." until the next restart, though it reads fine now).

### Export and restore

Export version 2 already carries every node and edge property not on the account deny list, so these properties travel with no format change. Restore's validator accepts them (strings, booleans, datetimes, nulls).

### Revision round: agrees, partly agrees, contradicts; the writer's words; no link (added 22 October 2026)

Written before the code, from John's emails of 21 October (agrees, partly agrees, contradicts; the statement and the page side by side; "No source given") and 22 October (personal experience). Properties only, still behind `EVIDENCE_CHECK_ENABLED`; no new label, relationship type, constraint or index. Read queries treat an absent property as null, so edges and Evidence written before this round need nothing done to them.

**A fourth reading, `partly`.** `check` on a post's `SUPPORTS` or `REFUTES` edge may now also be `partly`: the page says some of what the writer's words say about it but not all (for example the page says a share of proposals "led to government action" where the writer said they "became law"). Like `supports` and `refutes` it rests on a sentence copied from the page, checked in Python to be on the page, or it becomes `unclear`. The card sets the row to supports for a `partly` reading while the writer has not chosen (the writer still decides). For the disagreement line and source confidence a `partly` reading counts with `supports`: under "Refuted by", a `partly` reading is a reading that went the other way. The full list is now `supports`, `partly`, `refutes`, `unclear`, `unread`, or null. Every reading is about the claim, never about agreeing with the writer: the page is first read against the claim alone, and the writer's words only decide between `supports`, `partly` and `unclear` when the page supports the claim. A writer who denies the claim and cites a page that denies it too gets `refutes` (added 22 October 2026, after PR 16 was reverted for reading such a page as supports). The writer's supports or refutes choice is not sent to the reading at all: told only to ignore it, the reading still followed it, and read Hans Rosling's talk, cited by a writer who chose refutes, as supporting the claim it argues against (22 October 2026, case C30, found while building YouTube videos).

**The edge gains three properties**, set in the same CREATE as the edge, only from a kept check (the rule for keeping a check is unchanged) or, for `personal`, from the card row:

| Property | Type | Meaning |
|---|---|---|
| `check_claim` | string or null | The writer's own sentence about this evidence, as the reading found it in the statement, at most 500 characters. Checked in Python to appear in the statement saved with the post (whitespace normalised); otherwise null. Null when the statement says nothing about the evidence of its own, or when there is no kept check. |
| `check_reason` | string or null | The reading's one sentence on why, at most 300 characters; for `partly`, what the page does not say. Shown on the issue page only for `partly`. |
| `personal` | true or absent | The writer ticked "From my own experience" on an evidence row with no link. Never read or checked. Written only when the row has no link; a row with a link never carries it. |

```cypher
// 5b, extended again ({rel} and {label} from whitelists, as before).
MATCH (e:Evidence {key: $evidence_key}), (t:{label} {key: $target_key})
CREATE (e)-[:{rel} {post_id: $post_id, created_at: $now,
                    check: $check, check_quote: $check_quote, checked_at: $checked_at,
                    check_claim: $check_claim, check_reason: $check_reason, personal: $personal}]->(t)
```

`$personal` is `true` or null (a null property is not stored). With the flag unset, statement 5b is Phase 1's and none of these is written. The resolved card row carries `personal: true` (only when it has no link) into the post's stored payload, so the edit card shows the tick again.

**`source_cites` on Evidence** (R16), bool or null: true when the page names where its facts come from (cites studies, data, documents or people by name). Set with the other source facts, once, by the first kept reading of the evidence's own link, under the same rule; never overwritten.

**Q35 and Q39 read the new properties.** Q35 also returns `r.check_claim`, `r.check_reason` and `e.source_cites`, so an edit keeps them with a stored reading. Q39 also returns `r.check_quote`, `r.check_claim`, `r.check_reason`, `r.personal` and `e.source_cites`:

```cypher
// Q39, extended. One row per evidence edge into the issue or one of its proposed solutions.
...
RETURN CASE WHEN t:Issue THEN 'issue' ELSE 'solution' END AS target_kind, t.key AS target_key,
       e.key AS evidence_key, type(r) AS stance, r.check AS check,
       r.check_quote AS check_quote, r.check_claim AS check_claim, r.check_reason AS check_reason,
       r.personal AS personal,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published,
       e.source_cites AS source_cites
```

Python (`app/confidence.py`) gives each evidence item on the issue page its readings (`supports`, `partly` or `refutes` with a quote; each distinct one once), and for an item with no link "From personal experience." when any of its edges on that target is `personal`, else "No source given.".

**Export and restore.** These travel in export version 2 with no format change. Restore checks `check_claim` and `check_reason` are text, `personal` and `source_cites` booleans, and `check` one of `supports`, `partly`, `refutes`, `unclear`, `unread`.

### Revision round: PDFs and arXiv papers (added 22 October 2026)

Written before the code (22 October: PDFs are built inside Phase 2). Nothing new is stored: no new property, label, relationship type, constraint or index. A PDF's reading is stored exactly like a page's (`check`, `check_quote`, `checked_at` on the edge, the source facts on `Evidence`).

**Reading a PDF** (`app/fetch_pdf.py`, no Cypher; `app/fetch_page.py` hands a PDF over to it). A reply is a PDF when its content type is `application/pdf` (or `application/x-pdf`), whatever the address ends in, or `application/octet-stream` for an address ending `.pdf`. The same public address checks run on every redirect. The file stops at 15 MB (larger is not read: a PDF cut short cannot be opened), the download at 30 seconds, and the text is taken from at most the first 40 pages, in a separate process that sends each page's text as soon as it is read and is stopped after 25 seconds (set on Render's free plan, a tenth of a CPU, where a 15 page arXiv paper took about 17 seconds; 22 October 2026), keeping the pages read by then, and, on Linux, held to 384 MB of memory (set on Render's free plan, 512 MB for everything), so a hostile file cannot hold the server. The text goes through the same `cut()` and the same check as a page. The PDF's own title, and its creation date (else its last change date), stand in for a page's title and published date.

**A PDF with no text** (a scanned document: pages of pictures) is not read. The check answers `notext`, which, like `unsupported`, is never stored (the edge's `check` stays null).

**arXiv.** An `arxiv.org/abs/<id>` link is read as a page (the abstract). When that reading is `unclear`, `unread` or `partly`, the full paper at `arxiv.org/pdf/<id>` is read too, against the same claim and statement. After `unclear` or `unread` the paper's reading is the link's; after `partly` (often only what a summary leaves out; 22 October 2026) the paper's reading replaces it only when it is `supports`, `partly` or `refutes`, and otherwise the abstract's `partly` stands. When the paper's reading is the link's: the quote is from the paper, and the cache keeps it under the `abs` link the card holds, so the write path confirms it as usual. For any `arxiv.org/abs/` or `arxiv.org/pdf/` link the source facts say `research`, primary (`source_type = 'research'`, `source_primary = true`), whatever the reading guessed. This lives in `app/routes_evidence.py` (`read_link`), around `check.check_evidence`, so `app/check.py` is unchanged.


### Revision round: YouTube videos (added 22 October 2026)

Written before the code (22 October: videos are built inside Phase 2, best effort). Properties only, still behind `EVIDENCE_CHECK_ENABLED`; no new label, relationship type, constraint or index. A video's reading is stored like a page's (`check`, `check_quote`, `checked_at`, `check_claim`, `check_reason` on the edge, the source facts on `Evidence`).

**Which links.** `youtube.com/watch?v=<id>`, `m.youtube.com/watch?v=<id>`, `youtube.com/shorts/<id>` and `youtu.be/<id>` (an `<id>` of eleven letters, digits, `-` or `_`). Every other YouTube address (a channel, a playlist), and every Vimeo and TikTok link, stays `unsupported` ("This kind of link cannot be read yet.").

**Reading a video** (`app/fetch_video.py`, no Cypher; `app/fetch_page.py` hands such a link over before anything else). YouTube has no official free way to read another channel's captions, so this is best effort. The video's own caption track (the timed text YouTube serves to its player) is found through YouTube's player data (`www.youtube.com/youtubei/v1/player`, as its Android app asks for it), and the title, channel, description, category and upload date through the same player data as the website asks for it. A track the video's owner wrote is preferred to an automatic one, English to other languages. Every request goes to a public address checked and pinned as for pages, follows no redirect, and stops at 2 MB and 8 seconds; the caption track is fetched only from a `youtube.com` address. The captions become the page's text, cut by the same `cut()`, and are read by the same check with the same quote guard; the title, channel and upload date stand in for a page's title, description and date. When no track can be read (none, YouTube refused, or an error), the check answers `nocaptions`, which, like `notext`, is never stored. Each read logs `"reader": "youtube"` and its outcome: `ok`, `no_captions`, `refused`, `error`, or `pasted`.

**A pasted transcript.** After `nocaptions` the writer may paste the transcript (YouTube shows it under "Show transcript"). `POST /api/check-evidence` takes it as `transcript` (at most 60,000 characters), for a video link only, under the same per person and site limits. It is read exactly like captions: the same `cut()`, the same prompt, and the quote must be found in the pasted text. The pasted text is never stored, logged or cached; only the reading is, and only through `check.confirmed` and `check.kept_checks` as for pages (the cache holds the reading under the same link, claim and statement, so the card cannot carry a reading this process did not make). Times in the paste ("4:12" at the start of a line, as YouTube's transcript gives them) are used for the quote's time and taken out of the text read; a paste without times gives none.

**The edge gains two properties**, set in the same CREATE as the edge, only from a kept check:

| Property | Type | Meaning |
|---|---|---|
| `check_quote_at` | string or null | Where in the video the quote is, as `M:SS` or `H:MM:SS`, from the caption (or pasted) times; null for a page, or when there is no time. |
| `check_pasted` | true or absent | The reading was made from a transcript the writer pasted, so it rests on the writer's paste. A null property is not stored. |

```cypher
// 5b, extended again ({rel} and {label} from whitelists, as before).
MATCH (e:Evidence {key: $evidence_key}), (t:{label} {key: $target_key})
CREATE (e)-[:{rel} {post_id: $post_id, created_at: $now,
                    check: $check, check_quote: $check_quote, checked_at: $checked_at,
                    check_claim: $check_claim, check_reason: $check_reason, personal: $personal,
                    check_quote_at: $check_quote_at, check_pasted: $check_pasted}]->(t)
```

Q35 also returns `r.check_quote_at` and `r.check_pasted` (an edit keeps them with a stored reading), and Q39 returns them for the issue page.

**Source facts for a video.** The type says what the channel is: `news`, `organisation` (a government channel counts as an organisation) or `other`; any other type the reading guesses becomes `other`. The date is the upload date. On the card and the issue page a video's type reads "news video", "organisation's video" or "video".

**Export and restore.** These travel in export version 2 with no format change. Restore checks `check_quote_at` is text and `check_pasted` a boolean.


### Revision round: the page's side and the writer's side (GitHub issue 29, added 26 October 2026)

From John's issue 29: he cited the Wikipedia article on climate change about the issue "Climate change"; his statement said the rise in CO2 was minuscule, so he chose refutes, but the page itself supports the issue. "Could it be posted as refutes for the statement, and supports for the source?" Both are stored. One property only, still behind `EVIDENCE_CHECK_ENABLED`; no new label, relationship type, constraint or index.

**When a row splits.** An evidence row with a link whose kept reading (`check.kept_checks`: one this process made, or, on an edit, the one this post's edge already holds) is `supports` or `refutes` and is not the row's own `stance`. Every other row is written exactly as before, as one edge on the writer's side: a `partly`, `unclear` or `unread` reading, no reading, a reading the site did not make, and the same side. With the flag unset statements 5 and 5b are Phase 1's, whatever the card says. The writer avoids the split by choosing the page's side. `app/sides.py` decides in Python, before the transaction; `graph_posts.write_payload` writes.

**What a split row writes**, in the same transaction, in this order:

1. The page, by statements 5 and 5b extended exactly as before, except that 5b's `{rel}` is the reading's side (`SUPPORTS` for `supports`). The reading's properties go on that edge as before, and the source facts on the Evidence.
2. The writer's statement: a second Evidence, by statement 5 extended with `$url` and `$source` null (so no link and no source facts) and the post's own `SUBMIT`, then statement 5b extended with `{rel}` the writer's side, to the same target, every reading property and `personal` null, and `answers` set.

| Property | On | Type | Meaning |
|---|---|---|---|
| `answers` | the statement's `SUPPORTS` or `REFUTES` edge | string or absent | The key of the Evidence whose page was read the other way, written by the same post. Null (so not stored) on every other edge. |

```cypher
// 5b, extended again ({rel} and {label} from whitelists, as before). $answers is null on every row but a statement.
MATCH (e:Evidence {key: $evidence_key}), (t:{label} {key: $target_key})
CREATE (e)-[:{rel} {post_id: $post_id, created_at: $now,
                    check: $check, check_quote: $check_quote, checked_at: $checked_at,
                    check_claim: $check_claim, check_reason: $check_reason, personal: $personal,
                    check_quote_at: $check_quote_at, check_pasted: $check_pasted, answers: $answers}]->(t)
```

**The statement's name** is the writer's own sentence about the page, as the reading kept it (`check_claim`, which is in the statement saved with the post), through `clean_name()`; when the reading kept none, "Statement on {the page's evidence name}", for example "Statement on En.wikipedia.org/wiki/Climate_change". It never takes the key of another row on the same card, of an earlier statement on it, or of evidence the record holds with a link (Q8's evidence candidates, the 200 newest), so it can never gain a link; when neither name is free the row does not split. The name rule is the usual one: two posts whose statements have the same name share one Evidence, each with its own edges.

**Not personal.** The statement's edge never carries `personal`: that tick is the writer saying the evidence is something they saw or lived through, ticked by hand on a row with no link (revision round of 22 October). The statement is their reading of the page, so it must not read "From personal experience."; `answers` marks it instead.

**Editing (Q24, Q25).** The edit card reads the post's statements:

```cypher
// Q35b. The statements one post wrote beside a page read the other way.
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
WHERE r.post_id = $post_id AND r.answers IS NOT NULL
RETURN e.key AS evidence_key, r.answers AS answers, t.key AS target_key, type(r) AS stance
```

Each statement is left off the card, and the page's row shows the statement's side, the writer's, with the reading the page's edge holds, so the card looks as it did before posting. Saving runs the same rule again (the stored reading is kept as before), and Q25 step 1 removes every edge the post wrote, the statement's included, before the card is written again under the same post id; orphans go after, so an unchanged edit reuses the same statement and adds nothing. An edit that chooses the page's side writes one edge, and the statement, now with no edges, is removed as an orphan. Q35b lives in `app/graph_evidence.py` and is read only with the flag set; unset, the edit card shows the post's edges as they are (two rows) and saves them as Phase 1 rows.

**Deleting (Q11).** Unchanged: it removes every edge carrying the post's id, so both pieces, and orphans after.

**Reads.** Q39 also returns `r.answers`. Source confidence (`app/confidence.py`) never counts a statement as another piece of evidence saying the same or disagreeing, on either side, and gives it no source line; in place of "No source given." it says whose words they are and which page they answer (04_interface.md). Q41 (both forms) also returns `r.answers`, and the digest marks the piece `"writers_own_words_beside": "E1"` (the page's id, or `true` when the page is not among the digest's pieces); it has no link and no source line, so it is never described as a page that was read. Q1, Q4, Q5, Q6 and Q7 are unchanged: the statement is a piece of evidence on what the row was about, shown under the writer's side and counted in the issue's pieces of evidence, and the feed's sentences under the post name both.

**Export and restore.** `answers` travels in export version 2 with no format change. Restore checks it is text.

**Logging.** The `merge` line gains `both_sides`, the number of rows that split, beside `checks_kept`.


## Change of email (no-cost extra X2, added 20 October 2026)

John's "chain of custody" note, 17 October 2026. Properties only, on account `Person`s; no new label, type or constraint (`person_email` stays on `email` alone). Not behind `EVIDENCE_CHECK_ENABLED`: it is part of Your account, so it needs `ACCOUNTS_ENABLED` like the rest of it, and its own switch, `EMAIL_CHANGE_ENABLED` (added 20 October 2026, so Phase 2 can go live before John approves the wording). Unset, Your account has no change of email form, `/account/email` and `/email/{link}` answer not found, and nothing here is written; the properties below stay absent, and the back room and export show only what is there.

| Property | Value | Notes |
|---|---|---|
| `token_purpose` | gains `email` | The one live link may now also be a change of email. |
| `pending_email` | string or null | The address the `email` link would move the account to. Set with the link; a link field like the `token_*` ones: never in a template, a log or a copy. |
| `previous_emails` | list of strings or absent | Every address the account used before, oldest first. |
| `previous_emails_until` | list of datetimes or absent | When each address in `previous_emails` stopped being used, in the same order. Two parallel lists rather than `address|date` strings, so the dates stay datetimes and restore checks them as such. |

An address is never used by two people over time: a new address is refused when it is another account's `email` or in another account's `previous_emails` (both at asking and again at confirming), and entering a person (Q12) refuses an address in anyone's `previous_emails` with the same answer as an address already taken. Changing back to one's own earlier address is allowed. Sign in reads `email` only; earlier addresses are history. They show to the account's owner nowhere and in the back room's People list.

**Q37. Ask to change the email.** After the current password is checked in Python. Lock first, then check, as Q16 to Q18. No row: nothing is sent (the page says the same either way).

```cypher
MATCH (p:Person {key: $key})
SET p.key = p.key
WITH p
WHERE p.active AND p.accepted_at IS NOT NULL AND p.email <> $email
  AND NOT EXISTS { MATCH (other:Person) WHERE other.key <> p.key
                   AND (other.email = $email OR $email IN coalesce(other.previous_emails, [])) }
SET p.token_hash = $token_hash, p.token_purpose = 'email', p.token_expires_at = $expires_at,
    p.pending_email = $email
RETURN p.name AS name, p.email AS email
```

**Q38. Confirm through the link.** The link is used either way; the address moves only when it is still free.

```cypher
MATCH (p:Person {token_hash: $token_hash})
SET p.key = p.key
WITH p
WHERE p.token_hash = $token_hash AND p.token_purpose = 'email' AND p.token_expires_at > $now
  AND p.active AND p.pending_email IS NOT NULL
OPTIONAL MATCH (other:Person)
WHERE other.key <> p.key AND (other.email = p.pending_email OR p.pending_email IN coalesce(other.previous_emails, []))
WITH p, count(other) = 0 AS free, p.email AS old, p.pending_email AS new
SET p.previous_emails = CASE WHEN free THEN coalesce(p.previous_emails, []) + old ELSE p.previous_emails END,
    p.previous_emails_until = CASE WHEN free THEN coalesce(p.previous_emails_until, []) + $now ELSE p.previous_emails_until END,
    p.email = CASE WHEN free THEN new ELSE old END,
    p.token_hash = null, p.token_purpose = null, p.token_expires_at = null, p.pending_email = null
RETURN p.key AS key, free, old, new
```

Q15 (open a link) also returns `pending_email`; the back room's account list (Q20) also returns `previous_emails` and `previous_emails_until`.

**Export and restore.** `pending_email` joins the properties never in a copy (with the link it belongs to). `previous_emails` and `previous_emails_until` travel; restore checks they are a list of strings and a list of datetimes of the same length. No new format version: version 2 already carries any other property.


## Phase 3: talking to the record

Added 26 October 2026, before any Phase 3 code. This section is the binding spec for the Phase 3 Cypher; nothing in it is built before it is agreed here. **No new label, relationship type or constraint**: three place properties on `Post` and two range indexes; everything else reads the record as it is. Four switches, each off unless set in the Render dashboard, like `EVIDENCE_CHECK_ENABLED`: `ASK_ENABLED` (Ask the record), `FOLLOW_UPS_ENABLED` (follow-up questions on the card), `PLACES_ENABLED` (a place on each post and "issues near me"), `ABOUT_ENABLED` (the About page). Unset, nothing here is read or written and the site is the Phase 2 site. New Cypher lives in `app/graph_ask.py` (Q40 to Q42, Q45, Q46) and `app/graph_places.py` (Q43, Q44); the place properties join the Post statements already in `graph.py` and `graph_own_posts.py`.

### A place on each post

Written only with `PLACES_ENABLED` set, only by posting and by editing one's own post, only from the card's Place row. Absent on every post written before (read queries treat absent as null), on seed posts, and on every post written while the switch is unset.

| Property | Type | Meaning |
|---|---|---|
| `place_country` | string or null | ISO 3166 two-letter code, upper case (`US`, `DE`), from `places.country_code()`; null for "Not about one place". Never read from the statement text: chosen by the writer. |
| `place_area` | string or null | The town or area as typed, through `text.clean_name()`, at most 80 characters; null when empty. Kept only with a country: when `place_country` is null, `place_area` and `place_area_key` are null too. |
| `place_area_key` | string or null | `text.make_key(place_area)`, so "St. Louis" and "st louis" match; null when `place_area` is null or its key is rejected. |

The card prefills the country from the account's `country` (through `places.country_code()`, else empty) for a named post, and leaves both fields empty for an anonymous one (a town can name someone in a small group). The account's `country` and `postal_code` are never copied onto a post by the server, and postal codes are never used for places.

**Write path, revised.** The Post statement (`CREATE_POST`, statement 2 of the write path) gains `place_country: $place_country, place_area: $place_area, place_area_key: $place_area_key`, each null unless the switch is set and the card carries a valid place. **Q24, revised:** `OWN_POST`, and `POST_OWNER` (the edit page's read of the post), also return `post.place_country AS place_country, post.place_area AS place_area`, so the edit card shows the place. **Q25, revised:** after step 4, in the same transaction and only with the switch set, one more statement sets the place from the edited card; with the switch unset it is not run and the place stays as it is (an edit never clears a place it cannot show):

```cypher
MATCH (post:Post {id: $id})
SET post.place_country = $place_country, post.place_area = $place_area, post.place_area_key = $place_area_key
```

**Indexes,** made at startup only when `PLACES_ENABLED` is set (`graph.PLACE_INDEXES`, through `ensure_constraints(places=True)`), so an unset switch leaves the database as it was; idempotent like the others:

```cypher
CREATE INDEX post_place_country IF NOT EXISTS FOR (p:Post) ON (p.place_country);
CREATE INDEX post_place_area    IF NOT EXISTS FOR (p:Post) ON (p.place_area_key);
```

Two single range indexes rather than one composite, so Q43 by country alone uses one too.

**Export and restore.** The three properties travel in export version 2 with no format change. Restore checks they are text or null, `place_country` two upper-case letters ("A place has an unknown country."), `place_area` at most 80 characters ("A place's town or area is too long.").

### Q40. An issue's solutions, with their stances, posts and dates

For Ask the record. `$key`: the issue asked about; the query covers its sub-issues itself. On the record scope it runs once for each of the up to three issues the search picked. One row per solution, ranked by net support as Q4 revised ranks them, so a solution nobody has taken a stance on is still listed. `$limit` is 20 solutions; `$stance_limit` 20 dated stances under one solution, newest first. The counts are always whole: `COUNT {}` over every stance, never over the listed ones. Person keys are never returned: proposers are counted as in Q4 (by account and anonymity, D2), and a stance comes as its type, its date, whether it was a click and the posts that took it.

```cypher
// Q40. $key: the issue; $limit: 20; $stance_limit: 20.
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
WITH i, collect(child) AS children
UNWIND [i] + children AS x
MATCH (x)-[:HAVE_PROPOSED]->(s:Solution)
WITH DISTINCT s
WITH s, COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
LIMIT $limit
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[:HAVE_PROPOSED]->(s)
  WITH home ORDER BY home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
CALL (s) {
  OPTIONAL MATCH (pp:Person)-[pr:PROPOSE]->(s)
  RETURN count(DISTINCT pp.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END) AS proposers,
         [x IN collect(DISTINCT pr.post_id) WHERE x IS NOT NULL] AS proposed_in
}
CALL (s) {
  OPTIONAL MATCH (:Person)-[st:APPROVE|OPPOSE]->(s)
  WITH st ORDER BY st.created_at DESC
  RETURN [x IN collect({stance: toLower(type(st)), date: toString(date(st.created_at)),
                        click: coalesce(st.source = 'click', false),
                        post_ids: [p IN [st.post_id, st.last_post_id] WHERE p IS NOT NULL]})
          WHERE x.stance IS NOT NULL][..$stance_limit] AS stances
}
RETURN s.key AS key, s.name AS name, issues, proposers, proposed_in, approves, opposes, stances
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
```

`proposed_in` is the posts that proposed the solution. A stance's `post_ids` holds the post that took it and, when a later post said the same (`last_post_id`), that one too, so the first reason is kept with the later one; it is empty for a click stance, and `click` is true when the stance carries `source: "click"` (a click has no reason to cite). The digest gives each solution its approve and oppose counts and each stance's date ("approved by 5, opposed by 2, as of 30 October"), and lists the posts behind the stances (the reasons) first among the posts. Names come only from `Post.display_name`, which is null on an anonymous post.

### Q41. Evidence, and evidence on evidence

For Ask the record, so answers say how well backed a point is, and for "evidence most supported by other evidence" (John's question d). Two forms with one column list: one row per evidence edge, with the evidence's name, link and source facts (Phase 2), what it is about, which way, the reading kept on the edge and the personal tick.

```cypher
// Q41, for an issue. $key: the issue; $limit: 300 rows. Every evidence edge into the issue, its
// sub-issues or their solutions, then every edge from other evidence into that evidence (one step).
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
WITH i, collect(child) AS children
WITH [i] + children AS issues
UNWIND issues AS x
OPTIONAL MATCH (x)-[:HAVE_PROPOSED]->(s:Solution)
WITH issues, collect(DISTINCT s) AS solutions
UNWIND issues + solutions AS t
MATCH (e:Evidence)-[:SUPPORTS|REFUTES]->(t)
WITH collect(DISTINCT t) + collect(DISTINCT e) AS targets
UNWIND targets AS t
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
WITH DISTINCT e, r, t
ORDER BY r.created_at
LIMIT $limit
RETURN e.key AS key, e.name AS name, e.url AS url,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published,
       e.source_cites AS source_cites,
       CASE WHEN t:Issue THEN 'issue' WHEN t:Solution THEN 'solution' ELSE 'evidence' END AS target_kind,
       t.key AS target_key, t.name AS target_name, t.url AS target_url,
       toLower(type(r)) AS stance, r.check AS check, r.personal AS personal, r.post_id AS post_id,
       r.created_at AS created_at
```

```cypher
// Q41, record-wide. $limit: 10. The evidence most supported by other evidence (then least refuted,
// then submitted by most posts), with the edges into it and its own edges out.
MATCH (top:Evidence)
WITH top, COUNT { (:Evidence)-[:SUPPORTS]->(top) } AS supported,
     COUNT { (:Evidence)-[:REFUTES]->(top) } AS refuted, COUNT { (:Person)-[:SUBMIT]->(top) } AS submitted
ORDER BY supported DESC, refuted ASC, submitted DESC, top.created_at ASC
LIMIT $limit
CALL (top) {
  MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(top)
  RETURN e, r, top AS t
  UNION
  MATCH (top)-[r:SUPPORTS|REFUTES]->(t)
  RETURN top AS e, r, t
}
WITH DISTINCT e, r, t
ORDER BY r.created_at
RETURN e.key AS key, e.name AS name, e.url AS url,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published,
       e.source_cites AS source_cites,
       CASE WHEN t:Issue THEN 'issue' WHEN t:Solution THEN 'solution' ELSE 'evidence' END AS target_kind,
       t.key AS target_key, t.name AS target_name, t.url AS target_url,
       toLower(type(r)) AS stance, r.check AS check, r.personal AS personal, r.post_id AS post_id,
       r.created_at AS created_at
```

Python (`app/ask.py`, with `confidence.py`'s words) turns the rows into the digest's evidence: side, readings, the source confidence line, and which other evidence supports or refutes it. Q39 is not read for asking: it covers one issue key and returns no names or links.

### Q42. Top solutions record-wide

For Ask the record, record scope only. The same columns as Q40, ranked the same way, so "the most approved solutions" reads the same on both scopes. No floor on stances, so the list fills to 10.

```cypher
// Q42. $limit: 10; $stance_limit: 20.
MATCH (s:Solution)
WITH s, COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
LIMIT $limit
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[:HAVE_PROPOSED]->(s)
  WITH home ORDER BY home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
CALL (s) {
  OPTIONAL MATCH (pp:Person)-[pr:PROPOSE]->(s)
  RETURN count(DISTINCT pp.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END) AS proposers,
         [x IN collect(DISTINCT pr.post_id) WHERE x IS NOT NULL] AS proposed_in
}
CALL (s) {
  OPTIONAL MATCH (:Person)-[st:APPROVE|OPPOSE]->(s)
  WITH st ORDER BY st.created_at DESC
  RETURN [x IN collect({stance: toLower(type(st)), date: toString(date(st.created_at)),
                        click: coalesce(st.source = 'click', false),
                        post_ids: [p IN [st.post_id, st.last_post_id] WHERE p IS NOT NULL]})
          WHERE x.stance IS NOT NULL][..$stance_limit] AS stances
}
RETURN s.key AS key, s.name AS name, issues, proposers, proposed_in, approves, opposes, stances
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
```

The digest also reads, unchanged: Q2 (the issue's header), Q3 (counts only), Q6 (the posts, up to 200 per issue), Q7's post flags with `$me` null (edit dates only) and its structure query (which issues a matching post is about), and Q26 and Q27 with `search.question_query` for questions on the whole record (since 3 November 2026 Q26 also with the names of the guiding documents a question names, `ask.document_query`, keeping only its solutions, which Q40's third form then reads; they pick no issue); and, on the record scope, Q45 and Q46 below. No new index.

### Q43. Issues near a place

The Issues page's "Near" filter. `$country` is an ISO code; `$area_key` the `make_key` of the town or area, or null. Same area key when given, else same country. An issue is near when a post placed there touches it, by the same rule as Q6 (any edge carrying the post's id, or a stance on one of its solutions).

```cypher
// Q43. Keys of the issues a placed post touches. $post_limit: 1000; $issue_limit: 500.
MATCH (person:Person)-[:POSTED]->(post:Post)
WHERE post.place_country = $country
  AND ($area_key IS NULL OR post.place_area_key = $area_key)
WITH person, post ORDER BY post.created_at DESC LIMIT $post_limit
WITH person, collect(post.id) AS ids
MATCH (person)-[a:CLAIM|PROPOSE|SUBMIT|APPROVE|OPPOSE]->(n)
WHERE a.post_id IN ids OR (type(a) IN ['APPROVE', 'OPPOSE'] AND a.last_post_id IN ids)
WITH a, n, type(a) IN ['APPROVE', 'OPPOSE'] AS stance,
     CASE WHEN a.post_id IN ids THEN a.post_id ELSE a.last_post_id END AS id
UNWIND CASE WHEN n:Issue THEN [n] ELSE [] END
     + [(n)-[r:PART_OF]-(i:Issue) WHERE r.post_id = id | i]
     + [(n)-[r:SUPPORTS|REFUTES]->(i:Issue) WHERE r.post_id = id | i]
     + [(i:Issue)-[r:HAVE_PROPOSED]->(n) WHERE stance OR r.post_id = id | i] AS i
RETURN DISTINCT i.key AS key
LIMIT $issue_limit
```

It starts from the placed posts (the `place_country` range index) and reads each writer's own edges once, so its cost follows the posts placed there, not the size of the record. Every edge a post writes hangs off its writer: `CLAIM` to the issue, `PART_OF` from it, `PROPOSE` to a solution its `HAVE_PROPOSED` joins, `SUBMIT` to evidence whose `SUPPORTS` or `REFUTES` points at an issue, and a stance on a solution (a later post's stance carries `last_post_id`), which makes every issue that has proposed it near. It reads the newest 1000 placed posts (`NEAR_POSTS`) and returns at most 500 issues (`NEAR_ISSUES`). A live test checks it finds what the first, issue-first form of Q43 found.

Python then keeps Q1's rows for these keys and groups and sorts them with `group_issues()` exactly as the full list: a top-level issue shows when it or one of its sub-issues is near, with only its near sub-issues under it; counts are Q1's, over the whole record, so "near" chooses which issues show, never what they count.

```cypher
// Q43, the prefill: the member's last placed post.
MATCH (:Person {key: $me})-[:POSTED]->(post:Post)
WHERE post.place_country IS NOT NULL
RETURN post.place_country AS country, post.place_area AS area
ORDER BY post.created_at DESC
LIMIT 1
```

With no placed post the filter prefills from the account's `country` (through `places.country_code()`), else empty. An anonymous post counts for the prefill too: it is the member's own place, shown only to them.

### Q44. Places of a page of posts

Read once per list, inside `main._decorate_posts`, beside the post structure, only with `PLACES_ENABLED` set. So Q6, `LIST_POSTS`, Q27 and Q36 keep their columns, and every list (feed, issue page, search, My statements) shows the place line.

```cypher
// Q44. $post_ids: the page's post ids.
MATCH (post:Post)
WHERE post.id IN $post_ids AND post.place_country IS NOT NULL
RETURN post.id AS id, post.place_country AS country, post.place_area AS area
```

Python turns the code into the country's name from `app/places.py`: "In St. Louis, United States", or "In Germany" with no area.

### Q72. The places of an issue's posts

> **Added 19 December 2026 (John, "Location").** The plan named this Q60; Q60 and Q61 were already taken by kept questions (v0.3), so it is Q72, after the door's Q67 to Q71. Read only with `PLACE_PREFILL_ENABLED` (which needs `PLACES_ENABLED`), by `GET /api/place/suggest` when the form opens for a new statement. Nothing new is stored.

The place of every post tied to the issue, placed or not, newest first: a `CLAIM` to the issue, a `SUBMIT` to evidence whose `SUPPORTS` or `REFUTES` from the same post points at it, or a `PROPOSE` to a solution the issue `HAVE_PROPOSED` for that post (the merged edge keeps the first post as `post_id` and the latest other as `last_post_id`). `CLAIM`, `SUBMIT` and `PROPOSE` are written once per post, so `post_id` on them names the post. A post that only takes a stance is not one of them.

```cypher
// Q72. $key: the issue key; $limit: 500 (graph_places.PREFILL_POSTS).
MATCH (i:Issue {key: $key})
WITH [(:Person)-[c:CLAIM]->(i) | c.post_id]
   + [(:Person)-[s:SUBMIT]->(:Evidence)-[r:SUPPORTS|REFUTES]->(i) WHERE r.post_id = s.post_id | s.post_id]
   + [(:Person)-[p:PROPOSE]->(:Solution)<-[h:HAVE_PROPOSED]-(i)
      WHERE p.post_id IN [h.post_id, h.last_post_id] | p.post_id] AS ids
UNWIND ids AS id
WITH DISTINCT id
MATCH (post:Post {id: id})
RETURN post.place_country AS country, post.place_area AS area, post.place_area_key AS area_key,
       post.created_at AS created_at
ORDER BY created_at DESC
LIMIT $limit
```

**The agreement rule** (`places.agreed_place`, no I/O). A place is offered only when both hold: the placed posts all name the same country, and the placed posts are more than half of all the posts Q72 returned. The town or area goes with the country only when every placed post has the same `place_area_key` (none of them null), spelled as the newest of them spells it; otherwise the country alone. So an issue like Climate change, with one post of twenty placed at a hail storm, offers nothing, and an issue like Blu City Condominiums, placed in St. Louis each time, offers St. Louis, United States.

### Q73. The places of a piece of evidence's posts

> **Added 19 December 2026 (John: "Future statements about that evidence could have the location prefilled").** The plan named this Q61, taken since 14 November; so Q73. Read only with `PLACE_PREFILL_ENABLED`, by `GET /api/place/suggest`, for evidence the database already holds: a row's link is looked up in `graph.candidates().evidence_links` (by `payload.link_key`), else its name's key must be one of `candidates().evidence`; new evidence is not read.

Every post with a `SUBMIT` to the evidence, and every post whose own evidence `SUPPORTS` or `REFUTES` it from the same post, in Q72's row shape; the same agreement rule decides. All pieces of evidence with an agreed place must agree, as issues must; evidence that gives a place beats the issues.

```cypher
// Q73. $key: the evidence key; $limit: 500.
MATCH (e:Evidence {key: $key})
WITH [(:Person)-[s:SUBMIT]->(e) | s.post_id]
   + [(:Person)-[s:SUBMIT]->(:Evidence)-[r:SUPPORTS|REFUTES]->(e) WHERE r.post_id = s.post_id | s.post_id] AS ids
UNWIND ids AS id
WITH DISTINCT id
MATCH (post:Post {id: id})
RETURN post.place_country AS country, post.place_area AS area, post.place_area_key AS area_key,
       post.created_at AS created_at
ORDER BY created_at DESC
LIMIT $limit
```

### Q45. The most opposed solutions record-wide

For Ask the record, record scope only, read on every question on the whole record, so a question about opposition reads them even when its words find other issues. The same columns as Q40; only solutions with at least one opposing stance; `$limit` 5. Called "Q42, second form" in `app/graph_ask.py`.

```cypher
// Q45. $limit: 5; $stance_limit: 20.
MATCH (s:Solution)
WITH s, COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes
WHERE opposes > 0
ORDER BY opposes DESC, approves ASC, toLower(s.name) ASC
LIMIT $limit
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[:HAVE_PROPOSED]->(s)
  WITH home ORDER BY home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
CALL (s) {
  OPTIONAL MATCH (pp:Person)-[pr:PROPOSE]->(s)
  RETURN count(DISTINCT pp.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END) AS proposers,
         [x IN collect(DISTINCT pr.post_id) WHERE x IS NOT NULL] AS proposed_in
}
CALL (s) {
  OPTIONAL MATCH (:Person)-[st:APPROVE|OPPOSE]->(s)
  WITH st ORDER BY st.created_at DESC
  RETURN [x IN collect({stance: toLower(type(st)), date: toString(date(st.created_at)),
                        click: coalesce(st.source = 'click', false),
                        post_ids: [p IN [st.post_id, st.last_post_id] WHERE p IS NOT NULL]})
          WHERE x.stance IS NOT NULL][..$stance_limit] AS stances
}
RETURN s.key AS key, s.name AS name, issues, proposers, proposed_in, approves, opposes, stances
ORDER BY approves - opposes DESC, approves DESC, toLower(s.name) ASC
```

### Q46. Posts by id

For Ask the record, record scope only: the posts behind the stances of Q42 and Q45's solutions (at most 40), whose issues may not be among the three the question's words found. Shaped like Q6, with the edit date. Called "Q42, the posts behind those solutions' stances" in `app/graph_ask.py`.

```cypher
// Q46. $ids: post ids.
MATCH (post:Post) WHERE post.id IN $ids
RETURN post.id AS id, post.text AS text, post.display_name AS display_name, post.anonymous AS anonymous,
       post.created_at AS created_at, post.seed AS seed, post.edited_at AS edited_at
```

### Q47 to Q49. The questions people asked, and the answer each got

Added 28 October 2026, after the call: John asked for the latest questions under the Ask box, as the Write page lists the latest statements. The one new label of Phase 3, with no relationship type: `Question {key, text, issue_key, created_at, asked_at, asked}`. A question is kept only when Ask answered it (status `answered`) (since 14 November 2026 also when the whole database holds nothing on it, for the member who asked, with Home on for them: see "Questions with no answer yet" at the end), never when it was refused or failed, nor (since 8 November 2026) when it has no words of its own (`ask.has_own_words`: "Tell me more", "Why?"; every list also leaves out such questions kept before), and never with who asked: no `Person`, no account key, no edge (until v0.3: see "v0.3: who asked a question" at the end). `key` is the issue key (empty for the whole database), a bar and the question's words in lower case with spacing and a closing question mark or full stop dropped (`graph_questions.question_key`), so asking the same question again on the same issue moves it to the top and counts it. With `ASK_ENABLED`, startup makes a unique constraint on `Question.key` and a range index on `asked_at`. Copies carry it (`backup.LABEL_KEYS`); a restore needs no switch.

Since 30 October 2026 (John: "Each item in the list of questions asked definitely needs to be a link to the answer.") a question also keeps `id`, a uuid4 hex given the first time it is answered (a question kept before has none until it is answered again), with a unique constraint `question_id` made beside the other two, and `answer`, the JSON text of the answer it last got: `{"paragraphs": [{"text", "refs"}], "sources": [{"id", "kind", "name", "date", "text", "href", "issue", "post_id"}], "partial": text or null}`, as the page showed it, each post source with its post's id. Asking again replaces it; `asked_at` is when it was answered. `/ask/answers/<id>` shows it only while every post it cites is there, not edited since `asked_at` and under the same name (Q46 by id), because the answer may quote or name a post and must not keep what its writer took back; otherwise it shows the question, a line saying so and Ask again. A copy checks `answer` as text.

```cypher
// Q47. $key, $id (a new uuid4 hex, kept only if the question has none), $text (at most 500 characters),
// $issue_key (null for the whole database), $now, $answer (JSON text).
MERGE (q:Question {key: $key})
ON CREATE SET q.created_at = datetime($now), q.asked = 0
SET q.id = coalesce(q.id, $id), q.text = $text, q.issue_key = $issue_key, q.asked_at = datetime($now),
    q.asked = q.asked + 1, q.answer = $answer
RETURN q.id AS id
```

```cypher
// Q48. $issue_key: null on Ask the database (every question), an issue's key under its box; $limit: 10 or 5.
MATCH (q:Question)
WHERE $issue_key IS NULL OR q.issue_key = $issue_key
WITH q ORDER BY q.asked_at DESC LIMIT $limit
OPTIONAL MATCH (i:Issue {key: q.issue_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.id AS id, q.answer IS NOT NULL AS answered
ORDER BY q.asked_at DESC
```

```cypher
// Q49. $id: a question's id, from its link.
MATCH (q:Question {id: $id})
OPTIONAL MATCH (i:Issue {key: q.issue_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.answer AS answer, q.asked_at AS asked_at
```

A question whose issue was merged or renamed keeps its old `issue_key`; it still lists on Ask the database, without the issue's name. A failed write or read is logged (`question_not_kept`, `questions_not_read`) and never stops an answer or the page.

### What is never stored

Digests, an answer to a question that was not answered (refused, empty or failed; since 14 November 2026 an empty one keeps the question for its asker, never an answer), the questions of a visit sent with the next one (they stay in the open browser tab), and follow-up questions. A follow-up's answer is stored only as a line the writer added to their statement text, so it is part of the post like any other words. Nothing here is cached across requests, in the database or in process memory, and a kept answer (Q47) is never sent to the language model or reused for a new question.

### Logging

One line per call at INFO, JSON, as for extraction and the evidence check: the request id, sizes, tokens and cache hits, latency, counts; never a question, answer, digest, statement or place text above DEBUG.

```
{"event": "ask", "request_id": "…", "scope": "issue", "chars": 84, "history": 2, "issues": 1, "digest_chars": 21400, "posts_in": 31, "posts_left_out": 6, "status": "ok", "latency_ms": 14200, "prompt_tokens": 14100, "prompt_cache_hit_tokens": 6912, "completion_tokens": 420, "in_record": true, "paragraphs": 4, "paragraphs_dropped": 1, "sources_kept": 9, "sources_dropped": 1}
{"event": "follow_ups", "request_id": "…", "chars": 212, "new_rows": 2, "status": "ok", "latency_ms": 3900, "prompt_tokens": 8600, "prompt_cache_hit_tokens": 6912, "completion_tokens": 120, "questions": 2, "questions_dropped": 1, "missing_source": 1}
{"event": "near", "request_id": "…", "by": "area", "issues": 4, "latency_ms": 38}
```

`status` on the `ask` line is `ok` (a reply came, whatever the guard kept) or `failed` (no usable reply: late, refused or unreadable). No `ask` line is written when the question is refused before the call (empty, too long, no reading service, a limit); the page says why. On the `follow_ups` line it is `ok`, `none` (no new row left for the reading service, the card full with fixed questions, or an empty statement: no call), `unconfigured` (no `LLM_API_KEY`: the fixed questions only), `limited` (a per person or site limit: no call), `failed` (no reply) or `bad_reply` (a reply that is not the contract). Each call also writes `call_model`'s own line (`"event": "ask_call"` or `"follow_ups_call"`), whose `status` is `ok`, `timeout`, `http`, `auth` (401, 402 or 403), `network` or `invalid`, as for extraction. The raw reply goes to DEBUG only (`ask_raw`, `follow_ups_raw`).


## GitHub issue 55: a page for each solution and each piece of evidence

Added 30 October 2026 (John's GitHub issue 55, quoted and agreed the same day). `/solutions/<key>` and `/evidence/<key>` read the record as it is: **no new label, relationship type, constraint or index.** New Cypher lives in `app/graph_item_pages.py` (Q50 to Q54); the Ask forms join their siblings in `app/graph_ask.py`. Names behind anonymous edges are never read: a proposer or a submitter who posted anonymously comes back as "Anonymous", and proposers are counted by account and anonymity as Q3 counts claimants (D2).

"The posts that mention" a solution or a piece of evidence are, as Q6 reads an issue's, every post whose id is on an edge that touches it (`post_id`, or `last_post_id` for a later post that said the same): the post that proposed a solution, posts that took a stance on it, posts that cited evidence for or against it; for evidence, the post that submitted it, posts that cited it and posts that cited other evidence about it. A click stance has no post.

### Q50. A solution's page

Its issues in the order they took it up, by the date of each `HAVE_PROPOSED` (the oldest issue first only on a tie), each with its parent for the breadcrumbs; who proposed it; its stance counts and the member's own (`$me` null matches nothing); its evidence, one row per piece and side. Its first issue, the one the breadcrumbs, the Write page's card and source confidence start from, is the first that took it up, not the oldest.

```cypher
// Q50. $key: the solution; $me: the member's key or null.
MATCH (s:Solution {key: $key})
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[hp:HAVE_PROPOSED]->(s)
  OPTIONAL MATCH (home)-[:PART_OF]->(parent:Issue)
  WITH home, parent, hp ORDER BY hp.created_at, home.created_at
  RETURN [h IN collect({key: home.key, name: home.name, parent_key: parent.key, parent_name: parent.name})
          WHERE h.key IS NOT NULL] AS issues
}
CALL (s) {
  OPTIONAL MATCH (p:Person)-[pr:PROPOSE]->(s)
  WITH p.key + CASE WHEN coalesce(pr.anonymous, false) THEN '|anonymous' ELSE '' END AS who,
       CASE WHEN coalesce(pr.anonymous, false) THEN 'Anonymous' ELSE p.name END AS shown
  RETURN count(DISTINCT who) AS proposers, collect(DISTINCT shown) AS proposed_by
}
CALL (s) {
  OPTIONAL MATCH (:Person {key: $me})-[mine:APPROVE|OPPOSE]->(s)
  RETURN head(collect(type(mine))) AS my_stance
}
CALL (s) {
  OPTIONAL MATCH (ev:Evidence)-[r:SUPPORTS|REFUTES]->(s)
  WITH DISTINCT ev, type(r) AS stance
  ORDER BY ev.created_at
  RETURN [x IN collect({key: ev.key, name: ev.name, url: ev.url, stance: stance}) WHERE x.key IS NOT NULL]
         AS evidence
}
RETURN s.key AS key, s.name AS name, issues, proposers, proposed_by,
       COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes,
       my_stance, evidence
```

### Q51 and Q53. The posts that mention a solution or a piece of evidence

Shaped like the feed (Q7), newest first. `$limit`: 60, as on an issue page.

```cypher
// Q51. $key: the solution. Q53 starts MATCH (x:Evidence {key: $key}) instead.
// $stance_ids: Q59's posts for Q51 (10 November 2026), empty for Q53.
MATCH (x:Solution {key: $key})
WITH [(x)-[r]-() | r] AS rels
WITH [r IN rels | r.post_id] + [r IN rels | r.last_post_id] AS pids
UNWIND pids + $stance_ids AS pid
WITH DISTINCT pid
WHERE pid IS NOT NULL
MATCH (post:Post {id: pid})
RETURN post.id AS id, post.text AS text, post.display_name AS display_name,
       post.anonymous AS anonymous, post.created_at AS created_at, post.seed AS seed
ORDER BY post.created_at DESC
LIMIT $limit
```

### Q52. A piece of evidence's page

Who submitted it; what it supports or refutes, in the order this evidence was first cited for each (the earliest of its `SUPPORTS` or `REFUTES` edges there, `min(r.created_at)`; a piece that does both gives a row for each side), each an issue, a solution with the issue that first took it up (by the date of its `HAVE_PROPOSED`, as in Q50), or other evidence, with that issue's parent for the breadcrumbs; so "the first thing it speaks to", which the breadcrumbs and the Write page's card start from, is the first it was cited for, not the oldest; the evidence on it; whether a writer gave it as personal experience; the page it answers when it is a writer's own words beside a page read the other way (issue 29); and what its page says about itself (Phase 2).

```cypher
// Q52. $key: the evidence.
MATCH (e:Evidence {key: $key})
CALL (e) {
  OPTIONAL MATCH (p:Person)-[sub:SUBMIT]->(e)
  RETURN collect(DISTINCT CASE WHEN sub.anonymous THEN 'Anonymous' ELSE p.name END) AS submitted_by
}
CALL (e) {
  OPTIONAL MATCH (e)-[r:SUPPORTS|REFUTES]->(t)
  WITH t, type(r) AS stance, min(r.created_at) AS cited
  OPTIONAL MATCH (home:Issue)-[hp:HAVE_PROPOSED]->(t)
  WITH t, stance, cited, home, hp ORDER BY hp.created_at, home.created_at
  WITH t, stance, cited, head(collect(home)) AS home
  WITH t, stance, cited, home, CASE WHEN t:Issue THEN t ELSE home END AS issue
  OPTIONAL MATCH (issue)-[:PART_OF]->(parent:Issue)
  WITH t, stance, home, parent, cited ORDER BY cited, t.created_at
  RETURN [x IN collect({kind: CASE WHEN t:Issue THEN 'issue' WHEN t:Solution THEN 'solution' ELSE 'evidence' END,
                        key: t.key, name: t.name, stance: stance, home_key: home.key, home_name: home.name,
                        parent_key: parent.key, parent_name: parent.name})
          WHERE x.key IS NOT NULL] AS targets
}
CALL (e) {
  OPTIONAL MATCH (other:Evidence)-[r:SUPPORTS|REFUTES]->(e)
  WITH DISTINCT other, type(r) AS stance
  ORDER BY other.created_at
  RETURN [x IN collect({key: other.key, name: other.name, url: other.url, stance: stance}) WHERE x.key IS NOT NULL]
         AS evidence
}
CALL (e) {
  OPTIONAL MATCH (e)-[r:SUPPORTS|REFUTES]->()
  WITH collect(r) AS edges
  OPTIONAL MATCH (page:Evidence {key: head([r IN edges WHERE r.answers IS NOT NULL | r.answers])})
  RETURN any(r IN edges WHERE r.personal) AS personal, page.key AS answers_key, page.name AS answers_name
}
RETURN e.key AS key, e.name AS name, e.url AS url, submitted_by, targets, evidence, personal,
       answers_key, answers_name,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published, e.source_cites AS source_cites
```

### Q54. Source confidence on the evidence page

Only with `EVIDENCE_CHECK_ENABLED`. Q39's columns for every evidence edge into what this piece supports or refutes, so agreement there is counted exactly as the issue page counts it (`confidence.mark_targets`). The page's own source line is shown once, under its source link (`confidence.own_source`). On a solution's page the evidence lines come from Q39 for the solution's first issue, which holds every edge into the solution.

```cypher
// Q54. $key: the evidence.
MATCH (:Evidence {key: $key})-[:SUPPORTS|REFUTES]->(t)
WITH DISTINCT t
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
RETURN CASE WHEN t:Issue THEN 'issue' WHEN t:Solution THEN 'solution' ELSE 'evidence' END AS target_kind,
       t.key AS target_key, e.key AS evidence_key, type(r) AS stance, r.check AS check,
       r.check_quote AS check_quote, r.check_claim AS check_claim, r.check_reason AS check_reason,
       r.personal AS personal, r.check_quote_at AS check_quote_at, r.check_pasted AS check_pasted,
       r.answers AS answers,
       e.source_checked_at IS NOT NULL AS source_known, e.source_type AS source_type,
       e.source_primary AS source_primary, e.source_published AS source_published,
       e.source_cites AS source_cites
```

### Ask on these pages: Q40, third form, and Q41, two more forms

A question asked in the box on a solution's page is answered from that solution with its stances (Q40's columns for the one solution), its evidence and the evidence on that (Q41 for a solution), the posts that mention it (Q51), and its issues (Q2 and Q3, up to three) as context. On a piece of evidence's page: the edges into it and out of it (Q41 for a piece of evidence, as the record-wide form reads each top piece), the posts that mention it (Q53), and the issues it bears on as context; no solution rows. The digest's `asked_about` names the solution or the evidence. In an answer's sources a solution or a piece of evidence links to its own page (`page`), beside the link to its issue.

The third form lists the solution's issues in the order they took it up, as Q50 does, so the digest's first issue (its context, and the issue its source and its posts link to) is the page's. It does so with its own issues call in place of the first call of Q40's columns; the rest of the columns are shared. The issue form of Q40 and Q42 are left exactly as they are live since Phase 3, oldest issue first, so their digests do not change: in an answer asked on an issue's page or of the whole database, a solution's source still links to the oldest of its issues.

```cypher
// Q40, third form. $key: the solution; $stance_limit: 20. Then this issues call, then Q40's columns after
// their own issues call.
MATCH (s:Solution {key: $key})
WITH s, COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[hp:HAVE_PROPOSED]->(s)
  WITH home, hp ORDER BY hp.created_at, home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
```

```cypher
// Q41, for a solution. $key; $limit: 300. Then Q41's columns.
MATCH (s:Solution {key: $key})
OPTIONAL MATCH (piece:Evidence)-[:SUPPORTS|REFUTES]->(s)
WITH s, collect(DISTINCT piece) AS pieces
UNWIND [s] + pieces AS t
MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(t)
WITH DISTINCT e, r, t
ORDER BY r.created_at
LIMIT $limit
```

```cypher
// Q41, for a piece of evidence. $key; $limit: 300. Then Q41's columns.
MATCH (top:Evidence {key: $key})
CALL (top) {
  MATCH (e:Evidence)-[r:SUPPORTS|REFUTES]->(top)
  RETURN e, r, top AS t
  UNION
  MATCH (top)-[r:SUPPORTS|REFUTES]->(t)
  RETURN top AS e, r, t
}
WITH DISTINCT e, r, t
ORDER BY r.created_at
LIMIT $limit
```

### Questions asked on these pages: Q47 to Q49, revised

A question answered in the box on a solution's or a piece of evidence's page is kept like any other, with `solution_key` or `evidence_key` set and `issue_key` null; its `key` starts `solution:<key>|` or `evidence:<key>|` (a key never holds a colon, so it cannot read as an issue's). Q47 sets both properties (null for a question asked on an issue or the whole database). Q48 lists, under a solution's box, only the questions asked there (`$solution_key`), and likewise for evidence; on Ask the database it lists every question with the name of what it was asked on. Q49 returns those names too, so an earlier answer says "Asked about" the solution or the evidence while it still exists. A copy checks both as text. A kept answer's sources keep exactly the fields they had before issue 55 (`id, kind, name, date, text, href, issue, post_id`) and never `page`, so the site as it was before issue 55 still reads every kept answer if issue 55 is reverted. When a kept answer is shown, a solution's or a piece of evidence's `page` is worked out again from its kind and the `make_key` of its name: that is its key, since neither is ever renamed (tidying renames issues only, Q28 to Q32). So answers kept before issue 55 link to these pages too.

```cypher
// Q48. $issue_key, $solution_key, $evidence_key: at most one set (none on Ask the database); $limit: 10 or 5.
MATCH (q:Question)
WHERE ($issue_key IS NULL OR q.issue_key = $issue_key)
  AND ($solution_key IS NULL OR q.solution_key = $solution_key)
  AND ($evidence_key IS NULL OR q.evidence_key = $evidence_key)
WITH q ORDER BY q.asked_at DESC LIMIT $limit
OPTIONAL MATCH (i:Issue {key: q.issue_key})
OPTIONAL MATCH (s:Solution {key: q.solution_key})
OPTIONAL MATCH (e:Evidence {key: q.evidence_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.id AS id, q.answer IS NOT NULL AS answered,
       q.solution_key AS solution_key, s.name AS solution_name, q.evidence_key AS evidence_key, e.name AS evidence_name
ORDER BY q.asked_at DESC
```

## Readings changed by their writers (added 2 November 2026)

For the reading-quality loop (`05_extraction.md`): the back room lists the posts whose writer changed what the language model found before posting, so a misreading can become a test case.

* `Post` gains `reading_payload`: what the reading found, as JSON text in the shape of `payload` (the reading's card prepared as `/api/extract` prepared it, with the stance guard, then resolved as the post is). Written by `/api/posts` whenever the post carries `extraction_raw`, also when the writer sets the reading aside and posts the text as it is (the card keeps the reading for that). An edit sets it as `extraction_raw` is: this edit's reading, resolved as the edit is, without the post's own proposal links; the edit page does not read again today, so an edit clears both. Null for a manual post, the seed, and every post before this change went live. A copy carries it as text.

**Q55. Posts with a reading** (`app/graph_readings.py`), newest change first, at most 200. It never reads the `Person` behind a post, so an anonymous post stays anonymous (`display_name` is null).

```cypher
MATCH (post:Post)
WHERE post.extraction_raw IS NOT NULL AND coalesce(post.seed, false) = false
RETURN post.id AS id, post.text AS text, post.display_name AS display_name, post.created_at AS created_at,
       post.edited_at AS edited_at, post.payload AS payload, post.extraction_raw AS extraction_raw,
       post.reading_payload AS reading_payload
ORDER BY coalesce(post.edited_at, post.created_at) DESC
LIMIT $limit
```

`app/readings.py` keeps the rows whose reading and post differ: each side is turned into lines in the display verbs ("claims", "proposes solution … for …", "approves", "opposes", "submits evidence …, which supports issue of …"), and a post is listed when the two sets differ. A post without `reading_payload` (before this change) has its reading worked out from `extraction_raw` against the names as they are now, less what the post itself added (its rows that were new then, and its own proposal links), and says so; a row that cannot be read again is counted, not listed, and never stops the page.

## v0.3: who asked a question (added 8 November 2026)

John, 7 November: with Home on, "Recent posts" mixes everyone's statements and questions, newest first, and My statements becomes "My posts", the member's own statements and questions mixed the same way. For My posts to hold a member's questions on every device, the record keeps who asked:

* **`ASKED`**, from an account (`Person` with an `email`) to a `Question`, one per pair (MERGE), with `asked_at`, the last time that member asked it (a datetime). Written by Q47 only while Home is on for the member who asked (`home.home_on`, so `HOME_ENABLED` `preview` with the member in `HOME_PREVIEW`, or `on`); otherwise nobody is linked, as in Phase 3. The question node is still shared: two members asking the same question on the same issue link to one `Question`, each with their own `asked_at`, and the answer is the newest either got.
* **Never shown with a name.** Q57 reads a member's own links only (My posts); "Recent posts", Ask the database and the issue pages read questions through Q48, which never reads `ASKED`.
* Questions asked before this went live, or while Home was off for the member, have no `ASKED` and are not on anyone's My posts.
* A copy carries `ASKED` (`backup.DIRECTIONS`); `asked_at` is checked as a timestamp. Withdrawing an invitation (Q21) applies only to an account never accepted, so it never meets an `ASKED`.

**Q56. Keep a question and link who asked** (Q47 as revised; `$person_key` null links nobody):

```cypher
MERGE (q:Question {key: $key})
ON CREATE SET q.created_at = datetime($now), q.asked = 0
SET q.id = coalesce(q.id, $id), q.text = $text, q.issue_key = $issue_key, q.asked_at = datetime($now),
    q.asked = q.asked + 1, q.answer = $answer, q.solution_key = $solution_key, q.evidence_key = $evidence_key
WITH q
OPTIONAL MATCH (p:Person {key: $person_key})
FOREACH (_ IN CASE WHEN p IS NULL THEN [] ELSE [1] END |
  MERGE (p)-[a:ASKED]->(q)
  SET a.asked_at = datetime($now))
RETURN q.id AS id
```

**Q48** returns `asked_at` as well, so "Recent posts" can place each question among the statements (`app/home_lists.py`, newest first, at most 60 in all). Q48 and Q57 (and since 14 November 2026 Q61) share their tail in `graph_questions.py` (`_QUESTION_ROWS`): each ends `WITH q, <when> AS asked_at ORDER BY asked_at DESC LIMIT $limit`, then the three OPTIONAL MATCH lines and the RETURN below.

**Q57. A member's own questions**, newest first by their own `asked_at`:

```cypher
MATCH (:Person {key: $person_key})-[a:ASKED]->(q:Question)
WITH q, a.asked_at AS asked_at ORDER BY asked_at DESC LIMIT $limit
OPTIONAL MATCH (i:Issue {key: q.issue_key})
OPTIONAL MATCH (s:Solution {key: q.solution_key})
OPTIONAL MATCH (e:Evidence {key: q.evidence_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.id AS id, q.answer IS NOT NULL AS answered,
       q.solution_key AS solution_key, s.name AS solution_name, q.evidence_key AS evidence_key, e.name AS evidence_name,
       asked_at
ORDER BY asked_at DESC
```

My posts asks for one more of each than it shows (Q24 and Q57), mixes them and cuts to fifty, so "Show more" is offered exactly when more exist. A failed read of the questions is logged (`questions_not_read`) and leaves the statements.

## Questions with no answer yet (added 14 November 2026)

John, 14 November 2026 ("Questions stored"): a question that got "The database does not say anything about this yet." did not appear in his Recent posts. "I think that questions should be stored in the database even if they don't relate to anything that is already in the database. Those questions provide some context for the follow-up statement." So such a question is kept for the member who asked it. **No new label, relationship type, property, constraint or index**, and no switch beyond the ones already there.

* **When.** Only when the line shown is the empty line (`ask.EMPTY`): the whole database was read and holds nothing on it, whether the digest was empty (no language model call and no use counted, as before) or the answer came back empty. Only with Home on for the member (`home.home_on`; there is then a member to link, and the passphrase site never has one), and never for a question with no words of its own (`ask.has_own_words`). Not when the answer failed, nor on the line that says only the page was read ("Ask again from Home to ask the whole database."): nothing says the database is empty on it. A failed write is logged (`question_not_kept`) and the empty line still shows; the page's JSON is unchanged (`status: "empty"`, `question_id: null`).
* **As a question about the whole database.** An empty answer on an issue's, solution's or piece of evidence's page is kept with all three item keys null, as an answer found in the whole database is (13 November 2026): the empty line shows only once the whole database was read.
* **What it holds.** A `Question` made by Q60 holds `key`, `text`, `created_at`, `asked_at`, `asked = 1` and a new `id`, and no `answer`. That is how it is told from a question kept before 30 October 2026, which has neither an `id` nor an `answer`. `/ask/answers/<id>` answers not found for it, as for any question with no answer.
* **Already kept.** When a `Question` with the same key exists, answered or from before answers were, Q60 leaves it exactly as it is (answer, `asked`, `asked_at` and `id` included) and only links the member. Asking it again, empty again, makes no second question: the member's `ASKED.asked_at` moves.
* **Answered later.** Q47 (Q56) on the same key keeps its `id` (`coalesce`) and sets its `answer`; from then on Q48 lists it for everyone and the asker's row links to the answer.
* **Who sees it.** Q48 (Ask the database, the box on each item's page, everyone's Recent posts) leaves out a question with an `id` and no `answer`. Q57 (the member's own) is unchanged, so My posts shows it, and Home's Recent posts adds the reader's own such questions from Q61 to Q48's (`home_lists.everyones_questions`, one read of each). It is drawn as an unanswered row is (`_question.html`: the words as a button in a small form). A tap puts the question back in Home's box, neither asked nor posted until the member sends it: on Home `home.js` does it in place; on My posts, or without JavaScript, the form posts it to `/home` with `again` set and Home comes back with it in the box.
* **Undo.** Revert the change. Questions kept meanwhile stay; under the earlier code Q48 lists them as unanswered rows, harmless, and gone from view once answered.

**Q60. Keep a question with no answer yet for the member who asked** (`graph_questions.keep_unanswered`; `$key` is `graph_questions.question_key(text, None)`, `$id` a new uuid4 hex, `$text` at most 500 characters). Without that member nothing is written, since nobody could ever see it.

```cypher
MATCH (p:Person {key: $person_key})
MERGE (q:Question {key: $key})
ON CREATE SET q.created_at = datetime($now), q.asked_at = datetime($now), q.asked = 1, q.id = $id, q.text = $text
MERGE (p)-[a:ASKED]->(q)
SET a.asked_at = datetime($now)
```

**Q61. A member's own questions with no answer yet** (`graph_questions.mine_unanswered`; added after the review of the first build, 14 November 2026), for Home's Recent posts: the member's questions with an `id` and no `answer` (those Q60 kept), newest first by the member's own `asked_at`, at most `$limit` (the list's length), in Q57's row shape (`_QUESTION_ROWS`, as below). A question kept before 30 October 2026 (neither) is not one of them; Q48 lists it already. One read on every Home load for a member, in place of reading Q57 further and further back until the mixed list could reach no further.

```cypher
MATCH (:Person {key: $person_key})-[a:ASKED]->(q:Question)
WHERE q.id IS NOT NULL AND q.answer IS NULL
WITH q, a.asked_at AS asked_at ORDER BY asked_at DESC LIMIT $limit
OPTIONAL MATCH (i:Issue {key: q.issue_key})
OPTIONAL MATCH (s:Solution {key: q.solution_key})
OPTIONAL MATCH (e:Evidence {key: q.evidence_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.id AS id, q.answer IS NOT NULL AS answered,
       q.solution_key AS solution_key, s.name AS solution_name, q.evidence_key AS evidence_key, e.name AS evidence_name,
       asked_at
ORDER BY asked_at DESC
```

**Q48, revised.** One more condition, ahead of the item filters; the rest is as in "v0.3: who asked a question".

```cypher
MATCH (q:Question)
WHERE NOT (q.answer IS NULL AND q.id IS NOT NULL)
  AND ($issue_key IS NULL OR q.issue_key = $issue_key)
  AND ($solution_key IS NULL OR q.solution_key = $solution_key)
  AND ($evidence_key IS NULL OR q.evidence_key = $evidence_key)
WITH q, q.asked_at AS asked_at ORDER BY asked_at DESC LIMIT $limit
OPTIONAL MATCH (i:Issue {key: q.issue_key})
OPTIONAL MATCH (s:Solution {key: q.solution_key})
OPTIONAL MATCH (e:Evidence {key: q.evidence_key})
RETURN q.text AS text, q.issue_key AS issue_key, i.name AS issue_name, q.id AS id, q.answer IS NOT NULL AS answered,
       q.solution_key AS solution_key, s.name AS solution_name, q.evidence_key AS evidence_key, e.name AS evidence_name,
       asked_at
ORDER BY asked_at DESC
```

## Ask about me (added 14 December 2026)

John asked "Who am I?" on the live site and got "The database does not say anything about this yet."; he then asked for "Which proposed solution has the most approval?" and "What is the status of solutions that I have approved?". Five reads, all in `app/graph_ask_own.py`, none writing anything and none changing the schema. `app/ask_own.py` builds the answers from them with no call to the language model (`05_extraction.md`, "Ask about me").

* **Whose rows.** `$me` is the key of the signed-in account (`members.current_member`), never anything typed. Q62 and Q63 are read only for that member's own answer, which is shown to them alone and never kept as a `Question`, so nothing of theirs (an anonymous post included) is listed for anyone else. No read returns an email, a country or a postal code.
* **No decision.** `DECIDE` is deliberately absent, so the "status" of a solution is its counts, the evidence that speaks to it and the posts about it since. The answer says so in words.
* **Undo.** Revert the change. Nothing was written, so nothing is left behind. A tally answered meanwhile is a kept `Question` like any other; one about issues holds a source of kind `issue`, which earlier code draws as "Evidence: {name}." with no link.

**Q62. The issues a member raised** (`graph_ask_own.own_issues`): every `Issue` the member has a `CLAIM` to, in the order they first claimed each, with the posts that claimed it.

**Q63. A member's solutions, with where support stands** (`graph_ask_own.own_solutions`): every `Solution` the member has a `PROPOSE`, `APPROVE` or `OPPOSE` to, the one they last touched first, at most 100. For each: which of the three ties they hold, the date of the latest (`since`), its issues in the order they took it up (as Q50), `approves` and `opposes` (every person, as Q4 counts them), how many pieces of evidence `SUPPORTS` and `REFUTES` it, and the posts about it by other people that are newer than `since`: their count and the newest one's id. A post is about a solution when an edge that touches the solution carries its id as `post_id` or `last_post_id` (as Q51).

**Q64. The most approved and the most opposed solutions** (`graph_ask_own.tally`): every `Solution` with at least one approval (or opposition), most first, then fewest of the other, then by name, at most `$limit`, each with its counts and its issues. Q42 ranks by approvals less oppositions, which answers another question. The order is one of two fixed strings chosen by name from a whitelist.

**Q65. The same under one issue** (`graph_ask_own.tally` with an issue key): among the solutions the issue and its sub-issues `HAVE_PROPOSED`.

**Q66. The issues with the most posts** (`graph_ask_own.most_discussed`): for each `Issue`, the number of distinct posts behind the edges that touch it or one of its solutions (`post_id` and `last_post_id`), most first, then by name, at most `$limit`; an issue with none is left out.

## The door for phone apps (v0.4)

> **Extended 10 December 2026 for v0.4.** A member can make a key that lets an app on their phone use the site through `POST /mcp`. Three properties on `Person`, one constraint, and Q67 to Q71 in `app/graph_door.py` (numbered Q62 to Q66 on its branch; renumbered when it met Ask about me on `main`, 15 December 2026). No new label and no new relationship type. All of it is read and written only with `DOOR_ENABLED`, except the constraint, which is made at startup like the others.

* **Properties on an account's `Person`.** `door_key_hash`, the SHA-256 hash of the key as hex (the key itself is shown once and never kept); `door_key_made_at`, when it was made; `door_write`, true only after the member has let the key post. A member has one key at most. All three are absent with no key.
* **Constraint.** `CREATE CONSTRAINT person_door_key IF NOT EXISTS FOR (p:Person) REQUIRE p.door_key_hash IS UNIQUE`.
* **Never in a copy.** The three properties are in `backup.SECRET_PROPERTIES`, so an export leaves them out and a restore refuses a file that holds them. After a restore a member makes a new key.
* **Never an administrator.** None of these statements returns `admin`, so nothing done through the door can use John's rights.
* **A post made through the door** has `Post.source = "door"`. It is listed, edited and deleted like any other.
* **Its issue (15 December 2026).** One more rule applied in Python before the transaction, for a door post only (`door.existing_issue`): when the issue given is not in the record and exactly one issue there holds every word of its name (whole words, common endings and stop words aside, `search.name_words`), the form is resolved under that issue. None or several: the name given is used as it is. It reads only what Q8 (`graph.candidates`) already returns, so there is no new statement and no change to the schema.

**Q67. The member a key belongs to** (`graph_door.member_by_key`), on every call through the door. As Q13, only an active, accepted account.

```cypher
MATCH (p:Person {door_key_hash: $key_hash})
WHERE p.active AND p.accepted_at IS NOT NULL
RETURN p.key AS key, p.name AS name, p.email AS email, coalesce(p.door_write, false) AS write
```

**Q68. Make a key, or replace the one before it** (`graph_door.set_key`). The old key stops working at once, and the new one can only read.

```cypher
MATCH (p:Person {key: $key})
WHERE p.email IS NOT NULL AND p.active AND p.accepted_at IS NOT NULL
SET p.door_key_hash = $key_hash, p.door_key_made_at = $now, p.door_write = false
```

**Q69. Withdraw the key** (`graph_door.withdraw_key`).

```cypher
MATCH (p:Person {key: $key})
REMOVE p.door_key_hash, p.door_key_made_at, p.door_write
```

**Q70. Let the key post, or stop it** (`graph_door.set_write`). Nothing changes without a key.

```cypher
MATCH (p:Person {key: $key})
WHERE p.door_key_hash IS NOT NULL
SET p.door_write = $on
RETURN count(p) AS changed
```

**Q71. What My account shows about the key** (`graph_door.key_state`). Never the hash.

```cypher
MATCH (p:Person {key: $key})
WHERE p.door_key_hash IS NOT NULL
RETURN p.door_key_made_at AS made_at, coalesce(p.door_write, false) AS write
```
