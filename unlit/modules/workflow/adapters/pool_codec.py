"""The two reserved items of the context pool, and the binding table read from the pool and the feedback queue."""

from collections.abc import Mapping
from typing import Any

from pygents import ContextItem, ContextPool, ContextQueue

from unlit.modules.workflow.domain.context_codec import ContextCodec
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

SUBTASK = "subtask"
"""The id of the pool item that holds the subtask's fixed context."""
SKIPPED = "skipped"
"""The id of the pool item that holds the phases skipped so far."""


class PoolCodec:
    """Reads and writes the engine's values in a `pygents` context pool and feedback queue."""

    @staticmethod
    def seed_item(binding: Mapping[str, Any]) -> ContextItem:
        """The `SUBTASK` item, described as `"fixed subtask context"`, holding `binding` encoded."""
        return ContextItem(id=SUBTASK, description="fixed subtask context", content=ContextCodec.encode(dict(binding)))

    @staticmethod
    def binding_table(pool: ContextPool, memory: ContextQueue, phase: str) -> dict[str, Any]:
        """The seed, every phase result and this phase's feedback, as one table.

        The table starts from the decoded `SUBTASK` item (`KeyError` when the pool has none), then holds every other
        item under its id, in the pool's order, decoded; an item whose id is `SUBTASK`, `SKIPPED` or a reserved context
        key stays in the pool but never replaces the seed's value. `"feedback"` is a new `dict` copy of each queue
        item, in queue order, whose content is a mapping whose `"for"` is `phase`.
        """
        table: dict[str, Any] = dict(ContextCodec.decode(pool.get(SUBTASK).content))
        for item in pool.items:
            if item.id in (SUBTASK, SKIPPED) or item.id in RESERVED_CONTEXT_KEYS:
                continue
            table[item.id] = ContextCodec.decode(item.content)
        table["feedback"] = [
            dict(entry.content)
            for entry in memory.items
            if isinstance(entry.content, Mapping) and entry.content.get("for") == phase
        ]
        return table
