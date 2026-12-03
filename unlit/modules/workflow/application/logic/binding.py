"""Binding a function's arguments by name from a table of values, and the table a phase's gates are bound from."""

import inspect
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

_VARIADIC = (inspect.Parameter.VAR_POSITIONAL, inspect.Parameter.VAR_KEYWORD)


def bind_arguments(
    fn: Callable[..., Any],
    values: Mapping[str, Any],
    args: Mapping[str, Any] | None = None,
    *,
    phase: str,
    function: str,
) -> dict[str, Any]:
    """The keyword arguments for `fn`, by name, from `values` overlaid by `args`; `fn` is read, never called.

    Only the parameters `fn` declares are bound; `*args` and `**kwargs` get nothing, and a parameter with a default and
    no value is left out. `EngineError` with `phase`, `function` and the offending `parameter` when `args` holds a key
    `fn` does not take, when a required parameter has no value, or when a positional-only parameter has one.
    """
    given = {} if args is None else args
    parameters = inspect.signature(fn).parameters
    for key in given:
        if key not in parameters:
            raise EngineError(
                f"the document declares args key {key!r}, which this function does not "
                f"take (it takes: {', '.join(parameters) or 'nothing'})",
                phase=phase,
                function=function,
                parameter=key,
            )
    supplied = {**values, **given}
    bound: dict[str, Any] = {}
    for parameter in parameters.values():
        if parameter.kind in _VARIADIC:
            continue
        if parameter.name not in supplied:
            if parameter.default is inspect.Parameter.empty:
                raise EngineError(
                    f"no value for a required parameter (available: {', '.join(sorted(supplied)) or 'nothing'})",
                    phase=phase,
                    function=function,
                    parameter=parameter.name,
                )
            continue
        if parameter.kind is inspect.Parameter.POSITIONAL_ONLY:
            raise EngineError(
                "is positional-only, and the engine binds every argument by name",
                phase=phase,
                function=function,
                parameter=parameter.name,
            )
        bound[parameter.name] = supplied[parameter.name]
    return bound


def gate_values(context: Mapping[str, Any], phase_name: str, result: Any) -> dict[str, Any]:
    """The table a phase's gates are bound from: `context`, with `result` under `"result"` and under `phase_name`
    too, unless `phase_name` is one of `RESERVED_CONTEXT_KEYS`."""
    values = {**context, "result": result}
    if phase_name not in RESERVED_CONTEXT_KEYS:
        values[phase_name] = result
    return values
