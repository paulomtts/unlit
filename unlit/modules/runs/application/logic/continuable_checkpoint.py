from collections.abc import Mapping
from typing import Any


def pending_phase(agent: Mapping[str, Any]) -> str | None:
    """The phase of the next turn of `agent`, an agent's state as `Agent.to_dict()` gives it: the turn in flight
    (`current_turn`) when set and not empty, else the head of `queue`; a missing key counts as empty. `None` when there
    is no turn. A turn without `kwargs.phase` raises `KeyError`."""
    turn = agent.get("current_turn") or next(iter(agent.get("queue") or ()), None)
    return None if turn is None else turn["kwargs"]["phase"]


def is_continuable(digest: str, agent: Mapping[str, Any], task_digest: str) -> bool:
    """Whether a saved checkpoint is continued: its `digest` is `task_digest` and its `agent` still holds a turn. Under
    another digest the answer is `False` and `agent` is not read."""
    return digest == task_digest and pending_phase(agent) is not None
