"""The door's tools (v0.4): what a phone app's small language model can do here, as plain functions.

No Cypher and no HTTP: routes_door.py speaks the protocol and hands each tool call to call(). Nothing here
calls a language model, so nothing a member asks through the door is sent to one.
"""
from dataclasses import dataclass
from typing import Any, Callable

SERVER_INSTRUCTIONS = ("Open Collective Intelligence is a shared database of issues, solutions and evidence that "
                       "people have written. Use search_records before answering a question about it, and give "
                       "the links it returns.")
# Sent as a tool's answer when something broke on our side; the detail goes to the log, never to the app.
WENT_WRONG = "Something went wrong. Please try again in a minute."


@dataclass(frozen=True)
class DoorMember:
    """The member a key belongs to. It has no `admin`: nothing done through the door uses those rights."""
    key: str
    name: str
    write: bool


class UnknownTool(Exception):
    """The app asked for a tool the door does not have."""


class Refused(Exception):
    """A tool call the door will not carry out; its message is one plain sentence for the app's model."""


# One definition per tool, as tools/list sends them, and the function each name runs.
TOOLS: list[dict[str, Any]] = []
_RUN: dict[str, Callable[..., str]] = {}


def call(member: DoorMember, name: str, arguments: dict, *, site_url: str, request_id: str | None) -> str:
    """Run one tool for `member` and return its text. Raises UnknownTool, or Refused with a sentence."""
    run = _RUN.get(name)
    if run is None:
        raise UnknownTool(name)
    return run(member, arguments, site_url=site_url, request_id=request_id)
