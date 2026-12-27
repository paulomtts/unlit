from collections.abc import Mapping
from typing import Any


def checkpoint_card_text(agent: Mapping[str, Any]) -> tuple[str, str] | None:
    """The title and description of the card saved in the agent state `agent` (as `Agent.to_dict()` gives it): the
    `card_details` of the `content` of the first item of `agent["context_pool"]["items"]` that is a mapping whose `id` is
    `subtask`. An item that is not a mapping is skipped; a later `subtask` item is never read. A `card_details` mapping
    with a `$model` key holds the card's fields in its `data`, any other mapping holds them itself; the `$model` path is
    not checked. The title is the `title` field when it is a `str`; the description is the `description` field when it
    is a `str`, and `""` when it is missing or `None`; neither is stripped. `None` when there is no pool, the pool is not
    a mapping, its `items` is not a list, no item has that id, that item's `content` is not a mapping, `card_details` is
    not a mapping, the `$model` mapping's `data` is not a mapping, or the title or the description is of another type.
    Never raises on a malformed state."""
    pool = agent.get("context_pool")
    items = pool.get("items") if isinstance(pool, Mapping) else None
    if not isinstance(items, list):
        return None
    content = next(
        (item.get("content") for item in items if isinstance(item, Mapping) and item.get("id") == "subtask"), None,
    )
    details = content.get("card_details") if isinstance(content, Mapping) else None
    if not isinstance(details, Mapping):
        return None
    fields = details.get("data") if "$model" in details else details
    if not isinstance(fields, Mapping):
        return None
    title = fields.get("title")
    description = fields.get("description")
    description = "" if description is None else description
    if not isinstance(title, str) or not isinstance(description, str):
        return None
    return title, description
