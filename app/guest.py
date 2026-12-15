"""Looking without an account (GUEST_VIEW_ENABLED, 15 December 2026): what a guest reads in place of a member's
name. Members joined a closed group, so a guest never sees who wrote, claimed, proposed or submitted anything: a
post's byline and its "show what was added" lines say "A member", and the lists of names under an issue, a
solution or a piece of evidence are left out (their counts stay). The pages reuse the members' reads; the names
are taken out here, before a template sees them. No Cypher, no I/O."""

from __future__ import annotations

# Client facing, a draft for John (04_interface.md, "Looking without an account").
A_MEMBER = "A member"


def byline(post: dict) -> None:
    """A post's own name, for a guest: "A member" in place of the writer's name; an anonymous post stays
    "Anonymous", as it reads for everyone."""
    if not post.get("anonymous") and post.get("display_name"):
        post["display_name"] = A_MEMBER


def without_names(row: dict | None, field: str) -> dict | None:
    """The row with its list of names emptied, so the page shows the count alone."""
    return None if row is None else {**row, field: []}
