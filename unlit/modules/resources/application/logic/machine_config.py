from collections.abc import Mapping
from typing import get_args

from unlit.modules.resources.domain.errors import MachineConfigError
from unlit.modules.resources.domain.limits import MachineConfig, Mode

MODES: tuple[str, ...] = get_args(Mode)
"""The values `resources.mode` may take."""

AUTO = "auto"
"""The value of `agents_max` and `gates_max` that leaves the ceiling to the machine."""

_MAX = 'must be an integer from 1 to 64 or "auto"'
_RULES = {
    "mode": 'must be "adaptive" or "fixed"',
    "agents_max": _MAX,
    "gates_max": _MAX,
    "gate_nice": "must be an integer from 0 to 19",
}
_VERSION = ("version", "must be exactly 1")


def read_machine_config(document: Mapping[str, object] | None) -> MachineConfig:
    """The settings of the machine file's TOML `document`; `None` (no file) is `MachineConfig()`, and every key of
    `[resources]` left out keeps its default, `"auto"` read as `None`. Raises `MachineConfigError` with every problem
    at once: a missing `version` first, then the top-level keys in the document's order, the keys of `resources` in
    theirs. `version` must be the integer 1; `resources` must be a table, and nothing in it is checked when it is not;
    any other top-level key, and any key of `resources` other than `mode`, `agents_max`, `gates_max` and `gate_nice`,
    is not known; `mode` is `"adaptive"` or `"fixed"`; `agents_max` and `gates_max` are an integer from 1 to 64 or
    `"auto"`; `gate_nice` an integer from 0 to 19. A boolean or a float is never an integer here."""
    if document is None:
        return MachineConfig()
    problems: list[tuple[str, str]] = [] if "version" in document else [_VERSION]
    accepted: dict[str, object] = {}
    for key, value in document.items():
        if key == "version":
            problems.extend([] if _integer_in(value, 1, 1) else [_VERSION])
        elif key != "resources":
            problems.append((key, "is not a known key"))
        elif not isinstance(value, Mapping):
            problems.append(("resources", "must be a table"))
        else:
            problems.extend(_resources(value, accepted))
    if problems:
        raise MachineConfigError(tuple(problems))
    return MachineConfig(**accepted)


def _resources(table: Mapping[str, object], accepted: dict[str, object]) -> list[tuple[str, str]]:
    problems: list[tuple[str, str]] = []
    for key, value in table.items():
        if key not in _RULES:
            problems.append((f"resources.{key}", "is not a known key"))
        elif not _valid(key, value):
            problems.append((f"resources.{key}", _RULES[key]))
        else:
            accepted[key] = None if value == AUTO else value
    return problems


def _valid(key: str, value: object) -> bool:
    if key == "mode":
        return value in MODES
    if key == "gate_nice":
        return _integer_in(value, 0, 19)
    return value == AUTO or _integer_in(value, 1, 64)


def _integer_in(value: object, low: int, high: int) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and low <= value <= high
