"""How the verification commands of a card and of the Explore phase become argument lists, which run and card ids a
verification command is handed, and the environment its child is given."""

import re
import shlex
from collections.abc import Iterable, Mapping, Sequence

RUN_ID_ENV = "UNLIT_RUN_ID"
"""The variable a verification command reads to learn which run it verifies."""

CARD_ID_ENV = "UNLIT_CARD_ID"
"""The variable a verification command reads to learn which card it verifies."""

_NONE_LIKE = re.compile(r"^\s*(?:none|n/a|null|nil)\b", re.IGNORECASE)


def argv_for(command: object) -> list[str] | None:
    """`command` as a new argument list, or `None` for a blank entry to skip.

    A string blank after stripping is `None`; any other string is split with `shlex.split` and never handed to a
    shell, so `>`, `;` and quotes are argv words or quoting. A sequence other than `bytes` or `bytearray` is `None`
    when empty, else a new list of its elements. Raises `ValueError`, every message starting `verify.run_suite`: for a
    string `shlex` cannot split (chained from the `shlex` error), a sequence holding a non-string, any other type, and
    a split that yields no word.
    """
    if isinstance(command, str):
        if command.strip() == "":
            return None
        try:
            argv = shlex.split(command)
        except ValueError as exc:
            raise ValueError(f"verify.run_suite could not split command {command!r}: {exc}") from exc
    elif isinstance(command, Sequence) and not isinstance(command, (bytes, bytearray)):
        parts = list(command)
        if not parts:
            return None
        if not all(isinstance(part, str) for part in parts):
            raise ValueError(f"verify.run_suite needs a command of strings, got {command!r}")
        argv = [str(part) for part in parts]
    else:
        raise ValueError(f"verify.run_suite needs a command string or argv, got {command!r}")
    if not argv:
        raise ValueError(f"verify.run_suite got a command that splits to nothing: {command!r}")
    return argv


def plan_commands(commands: object) -> list[tuple[object, list[str]]]:
    """Each entry of `commands` that is not blank, in order, paired with its argv (`argv_for`); the entry is kept
    exactly as given.

    Raises `ValueError` when `commands` is a `str`, `bytes`, `bytearray` or not iterable, and the first malformed
    entry's `ValueError` otherwise, so a malformed list plans nothing. A command named here is never treated as
    none-like.
    """
    if isinstance(commands, (str, bytes, bytearray)) or not isinstance(commands, Iterable):
        raise ValueError(f"verify.run_suite needs a sequence of commands, got {commands!r}")
    planned: list[tuple[object, list[str]]] = []
    for command in commands:
        argv = argv_for(command)
        if argv is not None:
            planned.append((command, argv))
    return planned


def is_none_like(command: object) -> bool:
    """Whether `command` is a string saying there is no command: optional leading whitespace, then `none`, `n/a`,
    `null` or `nil` in any case, followed by a word boundary."""
    return isinstance(command, str) and _NONE_LIKE.match(command) is not None


def _field(mapping: object, name: str) -> object:
    return mapping.get(name) if isinstance(mapping, Mapping) else None


def plan_explore_commands(explore: object) -> list[tuple[object, list[str]]]:
    """The commands the Explore phase named, in order: `verification.typecheck`, then each `verification.lint` entry.

    `explore` and its `verification` are read only when they are mappings; anything else, or a missing key, names
    nothing. Only the keys `typecheck` and `lint` are read. A `None` or none-like typecheck is skipped, else it goes
    through `argv_for`. A `None` lint is skipped; a list or tuple lint has its none-like entries removed, then goes
    through `plan_commands`, as does a lint of any other type. Whether a program exists is not checked. Raises the
    `ValueError` of `argv_for` or `plan_commands` for a wrong-typed or unsplittable entry.
    """
    verification = _field(explore, "verification")
    planned: list[tuple[object, list[str]]] = []

    typecheck = _field(verification, "typecheck")
    if typecheck is not None and not is_none_like(typecheck):
        argv = argv_for(typecheck)
        if argv is not None:
            planned.append((typecheck, argv))

    lint = _field(verification, "lint")
    if lint is not None:
        if isinstance(lint, (list, tuple)):
            lint = [entry for entry in lint if not is_none_like(entry)]
        planned.extend(plan_commands(lint))

    return planned


def id_overlay(run_id: object, card: object) -> dict[str, str]:
    """`{RUN_ID_ENV: run_id, CARD_ID_ENV: card}` with only the present ids, in that key order.

    `None` or a string blank after stripping is absent; a present id is kept exactly as given. Any other non-string
    raises `ValueError` naming the parameter and the value's repr, `run_id` checked first.
    """
    overlay: dict[str, str] = {}
    for name, key, value in (("run_id", RUN_ID_ENV, run_id), ("card", CARD_ID_ENV, card)):
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"verify.run_suite needs {name} to be a string, got {value!r}")
        if value.strip() == "":
            continue
        overlay[key] = value
    return overlay


def child_environment(parent: Mapping[str, str], overlay: Mapping[str, str] | None) -> dict[str, str]:
    """A new environment: every key of `parent` except `UNLIT_RUN_ID` and `UNLIT_CARD_ID`, with `overlay` applied on
    top when it is not `None`.

    Neither argument is mutated. An id inherited from `parent` never reaches the child; only `overlay` can set one.
    """
    child = {key: value for key, value in parent.items() if key not in (RUN_ID_ENV, CARD_ID_ENV)}
    if overlay is not None:
        child.update(overlay)
    return child
