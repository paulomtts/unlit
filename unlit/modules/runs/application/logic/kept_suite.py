from collections.abc import Mapping
from typing import Any


def kept_suite(agent: Mapping[str, Any]) -> list[str] | None:
    """The verification suite the saved agent state `agent` keeps: the `commands` of the first item of
    `agent["context_pool"]["items"]` whose `id` is `subtask`, as a new list. An item that is not a mapping is skipped.
    `None` when there is no pool, the pool is not a mapping, its `items` is not a list, no item has that id, that item's
    `content` is not a mapping, it has no `commands`, or its `commands` is not a list. Never raises on a malformed
    state."""
    pool = agent.get("context_pool")
    items = pool.get("items") if isinstance(pool, Mapping) else None
    if not isinstance(items, list):
        return None
    for item in items:
        if not isinstance(item, Mapping) or item.get("id") != "subtask":
            continue
        content = item.get("content")
        commands = content.get("commands") if isinstance(content, Mapping) else None
        return list(commands) if isinstance(commands, list) else None
    return None
