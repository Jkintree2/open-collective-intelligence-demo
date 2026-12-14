"""Ask, questions about the person asking and about the database's own counts (03_schema.md, "Ask about me",
Q62 to Q66; John, 14 December 2026). Read only.

app/ask_own.py turns the rows into the answer, with no call to the language model. The member's key comes from
their sign-in, never from what was typed. Their own rows are read only for them: an answer built from them is
shown to the asker alone and never kept. Nothing here returns an email, a country or a postal code.
"""

from typing import Any

from app.graph_runtime import _read

POSTS_LIMIT = 500      # a member's own posts read for one answer
SOLUTIONS_LIMIT = 100  # the solutions a member is tied to

# Q62. The issues a member raised, in the order they first claimed each. Seed claims are nobody's.
OWN_ISSUES = """
MATCH (:Person {key: $me})-[c:CLAIM]->(i:Issue)
WITH i, min(c.created_at) AS first, [x IN collect(DISTINCT c.post_id) WHERE x IS NOT NULL] AS post_ids
RETURN i.key AS key, i.name AS name, post_ids
ORDER BY first, toLower(i.name)
"""

# Q63. Every solution a member proposed or holds a stance on, with where support stands today: its counts, the
# evidence that speaks to it, and the posts about it by other people since the member last proposed it or took
# their stance (the edges that touch it, as Q51 reads a solution's posts). No decision is kept anywhere (DECIDE
# is deliberately absent), so this is all "status" can mean.
OWN_SOLUTIONS = """
MATCH (me:Person {key: $me})-[mine:PROPOSE|APPROVE|OPPOSE]->(s:Solution)
WITH me, s, collect(DISTINCT toLower(type(mine))) AS ties, max(mine.created_at) AS since,
     [x IN collect(DISTINCT mine.post_id) WHERE x IS NOT NULL] AS own_post_ids
ORDER BY since DESC, toLower(s.name)
LIMIT $limit
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[hp:HAVE_PROPOSED]->(s)
  WITH home, hp ORDER BY hp.created_at, home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
CALL (me, s, since) {
  WITH me, s, since, [(s)-[r]-() | r] AS rels
  WITH me, since, [r IN rels | r.post_id] + [r IN rels | r.last_post_id] AS pids
  OPTIONAL MATCH (post:Post)
  WHERE post.id IN pids AND post.created_at > since AND NOT (me)-[:POSTED]->(post)
  WITH post ORDER BY post.created_at DESC
  RETURN count(post) AS newer, head(collect(post.id)) AS newest_post_id
}
RETURN s.key AS key, s.name AS name, ties, since, own_post_ids, issues, newer, newest_post_id,
       COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes,
       COUNT { (:Evidence)-[:SUPPORTS]->(s) } AS supports, COUNT { (:Evidence)-[:REFUTES]->(s) } AS refutes
ORDER BY since DESC, toLower(s.name)
"""

# One solution's row in a tally: its counts and the issues that took it up, the first one first.
_TALLY_ROW = """
CALL (s) {
  OPTIONAL MATCH (home:Issue)-[hp:HAVE_PROPOSED]->(s)
  WITH home, hp ORDER BY hp.created_at, home.created_at
  RETURN [h IN collect({key: home.key, name: home.name}) WHERE h.key IS NOT NULL] AS issues
}
RETURN s.key AS key, s.name AS name, issues, approves, opposes
"""
# The order of each tally, chosen by name from this whitelist and never from what was typed.
_TALLY_ORDERS = {
    "approved": ("approves > 0", "approves DESC, opposes ASC, toLower(s.name) ASC"),
    "opposed": ("opposes > 0", "opposes DESC, approves ASC, toLower(s.name) ASC"),
}
_COUNTED = """
WITH s, COUNT { (:Person)-[:APPROVE]->(s) } AS approves, COUNT { (:Person)-[:OPPOSE]->(s) } AS opposes
WHERE %s
ORDER BY %s
LIMIT $limit
"""
# Q64. The solutions with the most approvals, or the most oppositions, in the whole database (Q42 ranks by
# approvals less oppositions, which is another question).
TALLY = {which: "MATCH (s:Solution)" + _COUNTED % (where, order) + _TALLY_ROW + "ORDER BY " + order
         for which, (where, order) in _TALLY_ORDERS.items()}
# Q65. The same among the solutions proposed for one issue and its sub-issues.
ISSUE_TALLY = {which: """
MATCH (i:Issue {key: $key})
OPTIONAL MATCH (child:Issue)-[:PART_OF]->(i)
WITH i, collect(child) AS children
UNWIND [i] + children AS x
MATCH (x)-[:HAVE_PROPOSED]->(s:Solution)
WITH DISTINCT s""" + _COUNTED % (where, order) + _TALLY_ROW + "ORDER BY " + order
               for which, (where, order) in _TALLY_ORDERS.items()}

# Q66. The issues with the most posts: every post behind an edge that touches the issue or one of its solutions.
MOST_DISCUSSED = """
MATCH (i:Issue)
OPTIONAL MATCH (i)-[:HAVE_PROPOSED]->(s:Solution)
WITH i, collect(DISTINCT s) AS solutions
UNWIND [i] + solutions AS x
WITH i, [(x)-[r]-() | r.post_id] + [(x)-[r]-() | r.last_post_id] AS found
UNWIND found AS pid
WITH i, count(DISTINCT pid) AS posts
WHERE posts > 0
RETURN i.key AS key, i.name AS name, posts
ORDER BY posts DESC, toLower(i.name) ASC
LIMIT $limit
"""


def own_issues(me: str) -> list[dict[str, Any]]:
    """Q62."""
    return _read(OWN_ISSUES, me=me)


def own_solutions(me: str, limit: int = SOLUTIONS_LIMIT) -> list[dict[str, Any]]:
    """Q63: one row a solution, the one the member last touched first."""
    return _read(OWN_SOLUTIONS, me=me, limit=limit)


def tally(which: str, issue_key: str | None = None, limit: int = 10) -> list[dict[str, Any]]:
    """Q64, or Q65 for one issue. `which` is "approved" or "opposed"."""
    if issue_key is None:
        return _read(TALLY[which], limit=limit)
    return _read(ISSUE_TALLY[which], key=issue_key, limit=limit)


def most_discussed(limit: int = 10) -> list[dict[str, Any]]:
    """Q66."""
    return _read(MOST_DISCUSSED, limit=limit)
