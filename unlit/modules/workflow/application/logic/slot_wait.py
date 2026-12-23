"""How often a step whose governor slot is withheld asks again, and the texts its wait records."""

from unlit.modules.workflow.domain.slots import SlotAnswer

SLOT_POLL = 5.0
"""The seconds between two claims of a step whose slot is withheld."""

SLOT_INTERRUPTED_DETAIL = "slot wait interrupted by a stop request"
"""The detail of a phase whose slot wait a stop interrupted."""


def slot_waiting_detail(kind: str, answer: SlotAnswer) -> str:
    """The detail of a step waiting for a slot of class `kind` that `answer` withheld:
    `waiting for a <kind> slot: <running> running, limit <limit> (<reason>)`, the numbers printed as given, a running
    count of `-1` included."""
    return f"waiting for a {kind} slot: {answer.running} running, limit {answer.limit} ({answer.reason})"
