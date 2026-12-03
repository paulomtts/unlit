"""The arguments the engine itself hands a step, over what the step was bound from."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any


def with_engine_value(fn: Callable[..., Any], kwargs: Mapping[str, Any], name: str, value: object | None) -> dict[str, Any]:
    """A new dict of `kwargs` with the engine's `value` under `name`, for a `fn` that declares `name`.

    When `fn`'s signature has no parameter `name`, the copy is unchanged. Otherwise the key `name` is dropped and, when
    `value` is not `None`, set to `value`: the engine's value wins over whatever `kwargs` held, and no value leaves
    `fn`'s own default. `fn` is read, never called; `kwargs` is never changed.
    """
    if name not in inspect.signature(fn).parameters:
        return dict(kwargs)
    bound = {key: item for key, item in kwargs.items() if key != name}
    if value is not None:
        bound[name] = value
    return bound
