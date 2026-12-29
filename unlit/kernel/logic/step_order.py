from typing import Any

STEP_ORDER_KEY = "task_step_order"
"""The key of a dumped `RunConfig` that keeps the order of its flow's step tables."""

_REFUSAL = f"{STEP_ORDER_KEY} must name exactly the tables of task_edits.step"


def step_order_restored(data: Any) -> Any:
    """The payload with its `step` table in the order `task_step_order` names.

    `data` that is not a `dict`, or a `dict` without `task_step_order`, is returned as given (the same object).
    Otherwise the result is a new `dict`: a shallow copy of `data` without `task_step_order`, whose `task_edits` is a new
    `dict` equal to the given one except that its `step` table has its entries in the order `task_step_order` names;
    every other key of `data` and of `task_edits` is carried over unchanged. `data`, its `task_edits` and its `step`
    table are never mutated.

    Raises `ValueError` with the message `task_step_order must name exactly the tables of task_edits.step` when
    `task_edits` is absent, is not a `dict` or has no `step` value that is a `dict`; when `task_step_order` is not a
    `list`, holds an item that is not a `str`, or does not name every table of `step` exactly once and nothing else.
    """
    if not isinstance(data, dict) or STEP_ORDER_KEY not in data:
        return data
    restored = dict(data)
    order = restored.pop(STEP_ORDER_KEY)
    edits = restored.get("task_edits")
    tables = edits.get("step") if isinstance(edits, dict) else None
    if not (
        isinstance(tables, dict)
        and isinstance(order, list)
        and all(isinstance(name, str) for name in order)
        and len(order) == len(tables)
        and set(order) == set(tables)
    ):
        raise ValueError(_REFUSAL)
    restored["task_edits"] = {**edits, "step": {name: tables[name] for name in order}}
    return restored


def config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]:
    """The dump of a `RunConfig`, from what its default serialiser produced (`dumped`).

    The `check` key is absent when `check` is `None`, and the `task_edits` key when `task_edits` is `None`; a `dumped`
    already missing either key is accepted. When the `step` value of `task_edits` is a `dict` of two entries or more,
    the result also carries `task_step_order`: the names of those entries in their order in `task_edits`. Every other key
    of `dumped` is kept as given. `dumped` may be updated and returned; a caller relies only on the returned value.
    """
    if check is None:
        dumped.pop("check", None)
    if task_edits is None:
        dumped.pop("task_edits", None)
    tables = task_edits.get("step") if task_edits is not None else None
    if isinstance(tables, dict) and len(tables) > 1:
        dumped[STEP_ORDER_KEY] = list(tables)
    return dumped
