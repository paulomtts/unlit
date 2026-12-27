from collections.abc import Mapping
from typing import Any

from unlit.modules.runs.application.logic.checkpoint_card_text import checkpoint_card_text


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


def stale_fields(agent: Mapping[str, Any], title: str, description: str | None) -> tuple[str, ...]:
    """The names, in the order `("title", "description")`, of the fields whose text in the card saved in `agent`
    (`checkpoint_card_text`) differs exactly from `title` and `description`; a `None` description reads as `""`. `()`
    when both are equal or when `agent` holds no card, so such a checkpoint is continued by this rule."""
    saved = checkpoint_card_text(agent)
    if saved is None:
        return ()
    given = (title, "" if description is None else description)
    return tuple(name for name, was, now in zip(("title", "description"), saved, given, strict=True) if was != now)
