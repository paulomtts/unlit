"""Reading one flow's document into the `Flow` it describes, or into every problem of its form."""

import re
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.workflow.domain.declaration import (
    BOOKKEEPING,
    BUILT_IN_STEPS,
    MAX_COMMANDS,
    MAX_INSTRUCTIONS,
    MAX_STEPS,
    UNDECLARABLE_PHASE_NAMES,
    WORK_STEPS,
    DeclarationProblem,
    Flow,
)

_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_FLOW_KEYS = ("name", "steps", "remove", "verify", "step")
_STEP_KEYS = ("prompt", "run", "instructions", "model", "inputs", "blocks", "on_fail", "max_loops", "timeout_minutes",
              "after")
_PROMPT_KEYS = frozenset({"path", "text"})
_LOOPS = range(1, 6)
_MINUTES = range(1, 1441)

_TABLE = "must be a table"
_TEXT = "must be a non-empty string"
_TEXTS = "must be a list of non-empty strings"
_BOOLEAN = "must be true or false"
_STEP_NAME = "must be a step name"
_FLOW_KEY = "is not a key of a flow; the keys are steps, remove, verify, step"
_COMBINED = "cannot be combined with remove: list the steps, or remove from the built-in ones"
_TWICE = "is named twice"
_NOT_WORK = f"names no built-in step; they are: {', '.join(WORK_STEPS)}"
_TABLES = "must be a table of tables"
_NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_NO_KIND = "is no built-in step: give it a prompt or run"
_NEEDS_AFTER = "needs after: say which step it follows"
_STEP_KEY = "is not a key of a step"
_WITH_PROMPT = "cannot be combined with prompt"
_INSTRUCTIONS_WITH_PROMPT = "cannot be combined with prompt: put the rule in the prompt file"
_AFTER_WITH_STEPS = "is for a flow with no steps list: place the step in steps"

_BUILT_IN = "built-in"
_AGENT = "agent"
_COMMAND = "command"
_UNDETERMINED = "undetermined"
_REFUSED: dict[str, tuple[tuple[str, ...], str]] = {
    _BUILT_IN: (("run", "blocks", "after"), "is not a key of a built-in step"),
    _AGENT: (("instructions",), "is not a key of an own agent step"),
    _COMMAND: (("instructions", "model", "inputs", "timeout_minutes"), "is not a key of a command step"),
    _UNDETERMINED: ((), ""),
}

type _Found = list[tuple[str, str]]


def read_flow(document: object) -> tuple[Flow | None, tuple[DeclarationProblem, ...]]:
    """The `Flow` that one flow's `document` describes, or `None` with every problem of its form.

    The flow is `None` exactly when the problem tuple is not empty. It never raises, whatever `document` holds, and
    reads no file, clock, environment or registry. Every problem's key is a path inside the flow (`""`, `steps`,
    `steps[3]`, `step.build.run`), a non-string key written as `str(key)`; the problems come in the document's order,
    each table's whole-table problems before its keys', none twice. A boolean is never an integer.

    It judges the form only: the keys of the flow and of each step table, their types and limits, `steps` beside
    `remove`, a name written twice, and a name of `BOOKKEEPING` or `UNDECLARABLE_PHASE_NAMES` in `steps`, in `remove`,
    as a step's name or as its `on_fail` or `after`. A step whose name is in `BUILT_IN_STEPS` is built-in; an own
    step with `run` and no `prompt` is a command step, with `prompt` and no `run` an own agent step. Whether a name of
    `steps` has a table, where `on_fail` and `after` point, and the order of the steps are not judged.

    A flow that reads has the document's `name` or `None`, its `steps` as a tuple or `None`, its `remove` as a tuple
    (`()` when not written), its `verify` (`True` when not written), and `tables`: a new dict of each step table by
    name, in the document's order, each table a new dict whose values are the document's own.
    """
    found: _Found = []
    flow = _read(document, found)
    return (None if found else flow), tuple(DeclarationProblem(path, message) for path, message in found)


def _read(document: object, found: _Found) -> Flow | None:
    """The flow of `document`, its problems added to `found`."""
    if not isinstance(document, Mapping):
        found.append(("", _TABLE))
        return None
    has_steps = "steps" in document
    combined = has_steps and "remove" in document
    name: str | None = None
    steps: tuple[str, ...] | None = None
    remove: tuple[str, ...] = ()
    verify = True
    tables: dict[str, Mapping[str, object]] = {}
    for key, value in document.items():
        if key == "name":
            name = _read_name(value, found)
        elif key == "steps":
            if combined:
                found.append(("steps", _COMBINED))
            steps = _read_names(value, "steps", found)
        elif key == "remove":
            remove = _read_names(value, "remove", found) or ()
        elif key == "verify":
            verify = _read_verify(value, found)
        elif key == "step":
            tables = _read_tables(value, has_steps, found)
        else:
            found.append((str(key), _FLOW_KEY))
    return Flow(name=name, steps=steps, remove=remove, verify=verify, tables=tables)


def _is_filled(value: object) -> bool:
    """Whether `value` is a `str` that is not blank once stripped."""
    return isinstance(value, str) and value.strip() != ""


def _is_texts(value: object) -> bool:
    """Whether `value` is a list whose every entry is a `str` not blank once stripped."""
    return isinstance(value, list) and all(_is_filled(entry) for entry in value)


def _is_count(value: object, allowed: range) -> bool:
    """Whether `value` is an `int`, not a `bool`, inside `allowed`."""
    return isinstance(value, int) and not isinstance(value, bool) and value in allowed


def _reserved(name: object) -> str | None:
    """The problem of a name the engine owns: a `BOOKKEEPING` name first, then one of `UNDECLARABLE_PHASE_NAMES`;
    `None` for any other value."""
    if not isinstance(name, str):
        return None
    if name in BOOKKEEPING:
        return f"{name!r} is placed by the engine and is not written"
    if name in UNDECLARABLE_PHASE_NAMES:
        return f"{name!r} is a name the engine's binding owns"
    return None


def _read_name(value: object, found: _Found) -> str | None:
    """The flow's `name`, or `None` with its problem added to `found`."""
    if not _is_filled(value):
        found.append(("name", _TEXT))
        return None
    return str(value)


def _read_verify(value: object, found: _Found) -> bool:
    """The flow's `verify`, or `True` with its problem added to `found`."""
    if not isinstance(value, bool):
        found.append(("verify", _BOOLEAN))
        return True
    return value


def _read_names(value: object, key: str, found: _Found) -> tuple[str, ...] | None:
    """The `steps` or `remove` list as a tuple, or `None` when it is not a list of names; its problems, then each
    entry's, added to `found`."""
    if not _is_texts(value) or (key == "steps" and not value):
        found.append((key, _TEXTS))
        return None
    names = tuple(str(entry) for entry in value)
    if key == "steps" and len(names) > MAX_STEPS:
        found.append((key, f"holds {len(names)} steps; at most {MAX_STEPS}"))
    for index, entry in enumerate(names):
        problem = _reserved(entry)
        if problem is None and key == "remove" and entry not in WORK_STEPS:
            problem = _NOT_WORK
        if problem is None and entry in names[:index]:
            problem = _TWICE
        if problem is not None:
            found.append((f"{key}[{index}]", problem))
    return names


def _read_tables(value: object, has_steps: bool, found: _Found) -> dict[str, Mapping[str, object]]:
    """Each step table of `step` by name, as a new dict, the problems of each added to `found`."""
    if not isinstance(value, Mapping):
        found.append(("step", _TABLES))
        return {}
    tables: dict[str, Mapping[str, object]] = {}
    for name, table in value.items():
        path = f"step.{name}"
        if _read_table(name, table, has_steps, path, found):
            tables[name] = dict(table)
    return tables


def _read_table(name: object, table: object, has_steps: bool, path: str, found: _Found) -> bool:
    """Whether the step table `table` of the step `name` is a table under a name it may take; its problems added to
    `found`, the whole table's first and then its keys' in the table's order."""
    built_in = name in BUILT_IN_STEPS
    problem = _reserved(name)
    if problem is None and not built_in and not (isinstance(name, str) and _NAME.fullmatch(name)):
        problem = _NAME_FORM
    if problem is not None or not isinstance(table, Mapping):
        found.append((path, problem or _TABLE))
        return False
    kind = _kind(built_in, table)
    if not built_in and "prompt" not in table and "run" not in table:
        found.append((path, _NO_KIND))
    if not built_in and not has_steps and "after" not in table:
        found.append((path, _NEEDS_AFTER))
    for key, value in table.items():
        problem = _key_problem(key, value, kind, table, has_steps)
        if problem is not None:
            found.append((f"{path}.{key}", problem))
    return True


def _kind(built_in: bool, table: Mapping[Any, Any]) -> str:
    """The kind of a step: built-in by its name, otherwise by which of `prompt` and `run` its table holds."""
    if built_in:
        return _BUILT_IN
    has_prompt, has_run = "prompt" in table, "run" in table
    if has_run and not has_prompt:
        return _COMMAND
    if has_prompt and not has_run:
        return _AGENT
    return _UNDETERMINED


def _key_problem(key: object, value: object, kind: str, table: Mapping[Any, Any], has_steps: bool) -> str | None:
    """The first problem of one key of a step table, or `None`."""
    if key not in _STEP_KEYS:
        return _STEP_KEY
    refused, message = _REFUSED[kind]
    if key in refused:
        return message
    if key == "run" and "prompt" in table:
        return _WITH_PROMPT
    if key == "instructions" and kind == _BUILT_IN and "prompt" in table:
        return _INSTRUCTIONS_WITH_PROMPT
    if key == "after" and has_steps:
        return _AFTER_WITH_STEPS
    accepts, wrong = _VALUES[str(key)]
    if not accepts(value):
        return wrong
    if key in ("on_fail", "after"):
        return _reserved(value)
    return None


def _is_prompt(value: object) -> bool:
    """Whether `value` is a table of exactly `path` and `text`, both strings not blank once stripped."""
    return (isinstance(value, Mapping) and frozenset(value) == _PROMPT_KEYS
            and _is_filled(value["path"]) and _is_filled(value["text"]))


def _is_commands(value: object) -> bool:
    """Whether `value` is a list of 1 to `MAX_COMMANDS` strings, none blank once stripped."""
    return _is_texts(value) and isinstance(value, list) and 1 <= len(value) <= MAX_COMMANDS


def _is_instructions(value: object) -> bool:
    """Whether `value` is a string not blank once stripped, of at most `MAX_INSTRUCTIONS` characters."""
    return _is_filled(value) and isinstance(value, str) and len(value) <= MAX_INSTRUCTIONS


_VALUES: dict[str, tuple[Callable[[object], bool], str]] = {
    "prompt": (_is_prompt, "must be a table with path and text"),
    "run": (_is_commands, f"must be a list of 1 to {MAX_COMMANDS} non-empty strings"),
    "instructions": (_is_instructions, f"must be a non-empty string of at most {MAX_INSTRUCTIONS} characters"),
    "model": (_is_filled, _TEXT),
    "inputs": (_is_texts, _TEXTS),
    "blocks": (lambda value: isinstance(value, bool), _BOOLEAN),
    "on_fail": (_is_filled, _STEP_NAME),
    "after": (_is_filled, _STEP_NAME),
    "max_loops": (lambda value: _is_count(value, _LOOPS), "must be an integer from 1 to 5"),
    "timeout_minutes": (lambda value: _is_count(value, _MINUTES), "must be an integer from 1 to 1440"),
}
