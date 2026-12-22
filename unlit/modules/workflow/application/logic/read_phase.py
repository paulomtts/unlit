"""Reading one phase table of a workflow declaration into the `Step` or `AgentPhase` it describes, or into every problem
the table has."""

import json
import re
from collections.abc import Mapping
from datetime import timedelta
from typing import Any, get_args

from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.writes_path import expand_writes
from unlit.modules.workflow.domain.declaration import UNDECLARABLE_PHASE_NAMES, DeclarationProblem, Registry, StepEntry
from unlit.modules.workflow.domain.dispatch import VerdictStatus
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import DEFAULT_AGENT_TIMEOUT, AgentPhase, Goto, Retry, Step

_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_STEP_KEYS = ("name", "step", "args", "best_effort", "when", "skip_to", "gates", "on_fail")
_AGENT_KEYS = ("name", "role", "inputs", "result", "retry", "writes", "timeout_minutes", "gates", "on_fail", "prompt",
               "instructions", "model", "limit_minutes", "blocks", "notes")
_OWNED_ELSEWHERE = ("after", "before")
_BUNDLED_ONLY = ("fixed",)
_RETRY_KEYS = ("max_attempts", "on")
_ON_FAIL_KEYS = ("phase", "max_loops")
_PROMPT_KEYS = frozenset({"path", "text"})
_RETRY_OUTCOMES = tuple(status for status in get_args(VerdictStatus) if status != "ok")
_ATTEMPTS_OR_LOOPS = range(1, 6)
_MINUTES = range(1, 1441)

_TABLE = "must be a table"
_TEXT = "must be a non-empty string"
_TEXTS = "must be a list of non-empty strings"
_REQUIRED = "is required"
_NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_ONE_KIND = "must have exactly one of `step` and `role`"
_TOGETHER = "`when` and `skip_to` must be given together"
_WRITES = "must be a relative path with no .. and no placeholder but {stem}"
_PROMPT = "must be a table with path and text"
_BOOLEAN = "must be true or false"
_OUTCOMES = ", ".join(_RETRY_OUTCOMES)

type _Found = list[tuple[str, str]]


def read_phase(
    table: object,
    registry: Registry,
    *,
    key: str,
    bundled: bool = False,
) -> tuple[Step | AgentPhase | None, tuple[DeclarationProblem, ...]]:
    """The `Step` or `AgentPhase` that `table` describes, or `None` with every problem the table has.

    The phase is `None` exactly when the problem tuple is not empty. It never raises, whatever `table` holds; it only
    looks names up in `registry` and never calls what they stand for; it reads no file, clock or environment.

    A table with `step` is a step, carrying the `heavy` of the registry entry its `step` names; one with `role` is an
    agent phase; neither or both is one problem. Every problem's key is
    `key` joined by `.` to the path inside the table (`add[0].gates[1]`), the path alone when `key` is empty, and `key`
    itself for a problem about the table as a whole. A boolean is never an integer, and an `args` value matches an
    allowed value only with its exact type; an `args` key the step's entry names in `texts` takes a list of one or more
    strings, none blank, read as a tuple. The problems come key by key in the order `name`, `step`, `args`,
    `best_effort`, `when`, `skip_to`, `role`, `inputs`, `result`, `retry`, `writes`, `timeout_minutes`, `gates`,
    `on_fail`, `prompt`, `instructions`, `model`, `limit_minutes`, `blocks`, `notes` (a kind judges only its own keys,
    each at most once), then one per key the kind does not have, in the table's order. A problem about a name the
    registry lacks lists the names it holds, sorted.

    `after` and `before` are skipped, not judged; with `bundled`, `fixed` is too, and without it `fixed` is a key the
    kind does not have. A name of `UNDECLARABLE_PHASE_NAMES` is a problem without `bundled` and accepted with it; the
    name's presence and form are judged either way. What only the whole workflow can judge (where `skip_to` and
    `on_fail.phase` point, the role, the inputs, a duplicate name, `best_effort` beside `on_fail`) is accepted.
    """
    found: _Found = []
    phase = _read(table, registry, bundled, found)
    return phase, tuple(DeclarationProblem(_join(key, path), message) for path, message in found)


def _join(key: str, path: str) -> str:
    """`key` and `path` joined by `.`, or whichever of them is not empty."""
    return f"{key}.{path}" if key and path else key or path


def _read(table: object, registry: Registry, bundled: bool, found: _Found) -> Step | AgentPhase | None:
    """The phase of `table`, its problems added to `found`."""
    if not isinstance(table, Mapping):
        found.append(("", _TABLE))
        return None
    name = _read_name(table, bundled, found)
    if ("step" in table) == ("role" in table):
        found.append(("", _ONE_KIND))
        return None
    skipped = _OWNED_ELSEWHERE + (_BUNDLED_ONLY if bundled else ())
    if "step" in table:
        phase: Step | AgentPhase | None = _read_step(table, name, registry, found)
        _refuse_unknown(table, _STEP_KEYS + skipped, "", "is not a key of a step", found)
    else:
        phase = _read_agent(table, name, registry, found)
        _refuse_unknown(table, _AGENT_KEYS + skipped, "", "is not a key of an agent phase", found)
    return None if found else phase


def _is_text(value: object) -> bool:
    """Whether `value` is a `str` of at least one character."""
    return isinstance(value, str) and value != ""


def _is_filled(value: object) -> bool:
    """Whether `value` is a `str` that is not blank once stripped."""
    return isinstance(value, str) and value.strip() != ""


def _is_filled_list(value: object) -> bool:
    """Whether `value` is a list of at least one string, none blank once stripped."""
    return isinstance(value, list) and len(value) > 0 and all(_is_filled(entry) for entry in value)


def _is_count(value: object, allowed: range) -> bool:
    """Whether `value` is an `int`, not a `bool`, inside `allowed`."""
    return isinstance(value, int) and not isinstance(value, bool) and value in allowed


def _count_message(allowed: range) -> str:
    """The problem of a value outside `allowed`."""
    return f"must be an integer from {allowed.start} to {allowed.stop - 1}"


def _refuse_unknown(table: Mapping[Any, Any], known: tuple[str, ...], prefix: str, message: str, found: _Found) -> None:
    """One problem per key of `table` not in `known`, in the table's order, its path under `prefix`."""
    found.extend((_join(prefix, str(k)), message) for k in table if k not in known)


def _lookup(value: object, names: Mapping[str, Any], path: str, noun: str, found: _Found) -> Any:
    """What `value` names in `names`, or `None` with its problem added to `found`; the type is checked first."""
    if not _is_text(value):
        found.append((path, _TEXT))
        return None
    if value not in names:
        found.append((path, f"names no {noun}; the {noun}s are: {', '.join(sorted(names))}"))
        return None
    return names[value]


def _read_name(table: Mapping[Any, Any], bundled: bool, found: _Found) -> str:
    """The table's `name`, or `""` with its problem added to `found`; a name the engine's binding owns is a problem
    only when not `bundled`."""
    if "name" not in table:
        found.append(("name", _REQUIRED))
        return ""
    name = table["name"]
    if not isinstance(name, str) or _NAME.fullmatch(name) is None:
        found.append(("name", _NAME_FORM))
        return ""
    if name in UNDECLARABLE_PHASE_NAMES and not bundled:
        found.append(("name", f"{name!r} is a name the engine's binding owns"))
    return name


def _read_step(table: Mapping[Any, Any], name: str, registry: Registry, found: _Found) -> Step | None:
    """The step `table` describes, or `None` when `found` holds a problem."""
    entry: StepEntry | None = _lookup(table["step"], registry.steps, "step", "step", found)
    args = _read_args(table, entry, found)
    best_effort = table.get("best_effort", False)
    if not isinstance(best_effort, bool):
        found.append(("best_effort", "must be a boolean"))
    when, skip_to = _read_when(table, registry, found)
    gates = _read_names(table, "gates", registry.gates, "gate", found)
    on_fail = _read_on_fail(table, found)
    if found or entry is None:
        return None
    return Step(name, entry.run, args=args, gates=gates, best_effort=best_effort, when=when, skip_to=skip_to,
                on_fail=on_fail, heavy=entry.heavy)


def _read_args(table: Mapping[Any, Any], entry: StepEntry | None, found: _Found) -> dict[str, Any]:
    """The step's `args` as a new dict, a `texts` argument as a tuple; its keys are judged only against a known step's
    entry."""
    if "args" not in table:
        return {}
    args = table["args"]
    if not isinstance(args, Mapping):
        found.append(("args", _TABLE))
        return {}
    if entry is None:
        return {}
    may_set = ", ".join((*entry.args, *entry.texts)) or "nothing"
    read: dict[str, Any] = {}
    for k, value in args.items():
        path = _join("args", str(k))
        if k in entry.args:
            if any(type(value) is type(allowed) and value == allowed for allowed in entry.args[k]):
                read[k] = value
            else:
                found.append((path, f"must be one of {', '.join(json.dumps(allowed) for allowed in entry.args[k])}"))
        elif k in entry.texts:
            if _is_filled_list(value):
                read[k] = tuple(value)
            else:
                found.append((path, _TEXTS))
        else:
            found.append((path, f"is not an argument a declaration may set for this step (it may set: {may_set})"))
    return read


def _read_when(table: Mapping[Any, Any], registry: Registry, found: _Found) -> tuple[Any, str | None]:
    """The step's `when` predicate and `skip_to`, each `None` when absent or at fault."""
    has_when, has_skip_to = "when" in table, "skip_to" in table
    if has_when != has_skip_to:
        found.append(("when", _TOGETHER))
    when = _lookup(table["when"], registry.predicates, "when", "predicate", found) if has_when else None
    skip_to = table.get("skip_to")
    if has_skip_to and not _is_text(skip_to):
        found.append(("skip_to", _TEXT))
        skip_to = None
    return when, skip_to


def _read_names(table: Mapping[Any, Any], list_key: str, names: Mapping[str, Any], noun: str, found: _Found) -> tuple[Any, ...]:
    """What each entry of the list under `list_key` names in `names`, in the list's order; `()` when absent."""
    if list_key not in table:
        return ()
    entries = table[list_key]
    if not isinstance(entries, list):
        found.append((list_key, _TEXTS))
        return ()
    return tuple(_lookup(entry, names, f"{list_key}[{index}]", noun, found) for index, entry in enumerate(entries))


def _read_on_fail(table: Mapping[Any, Any], found: _Found) -> Goto | None:
    """The phase's `on_fail` as a `Goto`, or `None` when absent or at fault."""
    if "on_fail" not in table:
        return None
    on_fail = table["on_fail"]
    if not isinstance(on_fail, Mapping):
        found.append(("on_fail", _TABLE))
        return None
    before = len(found)
    if "phase" not in on_fail:
        found.append(("on_fail.phase", _REQUIRED))
    elif not _is_text(on_fail["phase"]):
        found.append(("on_fail.phase", _TEXT))
    max_loops = on_fail.get("max_loops", 1)
    if not _is_count(max_loops, _ATTEMPTS_OR_LOOPS):
        found.append(("on_fail.max_loops", _count_message(_ATTEMPTS_OR_LOOPS)))
    _refuse_unknown(on_fail, _ON_FAIL_KEYS, "on_fail", "is not a key of on_fail", found)
    if len(found) > before:
        return None
    return Goto(on_fail["phase"], max_loops)


def _read_agent(table: Mapping[Any, Any], name: str, registry: Registry, found: _Found) -> AgentPhase | None:
    """The agent phase `table` describes, or `None` when `found` holds a problem."""
    role = table["role"]
    if not _is_text(role):
        found.append(("role", _TEXT))
    inputs = _read_inputs(table, found)
    result = _lookup(table["result"], registry.results, "result", "result", found) if "result" in table else None
    retry = _read_retry(table, found)
    writes = _read_writes(table, found)
    timeout = _read_timeout(table, found)
    gates = _read_names(table, "gates", registry.gates, "gate", found)
    on_fail = _read_on_fail(table, found)
    prompt = _read_prompt(table, found)
    instructions = _read_filled(table, "instructions", found)
    model = _read_filled(table, "model", found)
    limit = _read_limit(table, found)
    blocks = _read_blocks(table, found)
    notes = _read_notes(table, found)
    if found:
        return None
    return AgentPhase(name, role, inputs, result, gates=gates, retry=retry, writes=writes, timeout=timeout,
                      on_fail=on_fail, prompt=prompt, instructions=instructions, model=model, limit=limit,
                      blocks=blocks, notes=notes)


def _read_inputs(table: Mapping[Any, Any], found: _Found) -> tuple[str, ...]:
    """The agent phase's `inputs` as a tuple, possibly empty."""
    if "inputs" not in table:
        found.append(("inputs", _REQUIRED))
        return ()
    inputs = table["inputs"]
    if not isinstance(inputs, list):
        found.append(("inputs", _TEXTS))
        return ()
    found.extend((f"inputs[{index}]", _TEXT) for index, entry in enumerate(inputs) if not _is_text(entry))
    return tuple(inputs)


def _read_retry(table: Mapping[Any, Any], found: _Found) -> Retry | None:
    """The agent phase's `retry`, or `None` when absent or at fault."""
    if "retry" not in table:
        return None
    retry = table["retry"]
    if not isinstance(retry, Mapping):
        found.append(("retry", _TABLE))
        return None
    before = len(found)
    if "max_attempts" not in retry:
        found.append(("retry.max_attempts", _REQUIRED))
    elif not _is_count(retry["max_attempts"], _ATTEMPTS_OR_LOOPS):
        found.append(("retry.max_attempts", _count_message(_ATTEMPTS_OR_LOOPS)))
    if "on" not in retry:
        found.append(("retry.on", _REQUIRED))
    else:
        _judge_outcomes(retry["on"], found)
    _refuse_unknown(retry, _RETRY_KEYS, "retry", "is not a key of retry", found)
    if len(found) > before:
        return None
    return Retry(retry["max_attempts"], tuple(retry["on"]))


def _judge_outcomes(on: object, found: _Found) -> None:
    """The problems of `retry.on`: a non-empty list of the retry outcomes, each entry judged."""
    if not isinstance(on, list) or not on:
        found.append(("retry.on", f"must be a non-empty list of {_OUTCOMES}"))
        return
    found.extend((f"retry.on[{index}]", f"must be one of {_OUTCOMES}")
                 for index, entry in enumerate(on) if not (isinstance(entry, str) and entry in _RETRY_OUTCOMES))


def _read_writes(table: Mapping[Any, Any], found: _Found) -> str | None:
    """The agent phase's `writes` template, or `None` when absent or at fault."""
    if "writes" not in table:
        return None
    writes = table["writes"]
    if not isinstance(writes, str) or not writes:
        found.append(("writes", _TEXT))
        return None
    try:
        expand_writes(writes, "stem", phase="", input_name="writes")
    except EngineError:
        found.append(("writes", _WRITES))
        return None
    return writes


def _read_timeout(table: Mapping[Any, Any], found: _Found) -> timedelta:
    """The agent phase's timeout from `timeout_minutes`; `DEFAULT_AGENT_TIMEOUT` when absent or at fault."""
    if "timeout_minutes" not in table:
        return DEFAULT_AGENT_TIMEOUT
    minutes = table["timeout_minutes"]
    if not _is_count(minutes, _MINUTES):
        found.append(("timeout_minutes", _count_message(_MINUTES)))
        return DEFAULT_AGENT_TIMEOUT
    return agent_timeout(minutes)


def _read_prompt(table: Mapping[Any, Any], found: _Found) -> str | None:
    """The text of the agent phase's `prompt` table, as given; `None` when absent or at fault. The table must hold
    exactly `path` and `text`, both strings not blank once stripped."""
    if "prompt" not in table:
        return None
    prompt = table["prompt"]
    if not isinstance(prompt, Mapping) or set(prompt) != _PROMPT_KEYS or not all(_is_filled(v) for v in prompt.values()):
        found.append(("prompt", _PROMPT))
        return None
    return prompt["text"]


def _read_filled(table: Mapping[Any, Any], key: str, found: _Found) -> str | None:
    """The string under `key`, as given, when it is not blank once stripped; `None` when absent or at fault."""
    if key not in table:
        return None
    value = table[key]
    if not _is_filled(value):
        found.append((key, _TEXT))
        return None
    return value


def _read_limit(table: Mapping[Any, Any], found: _Found) -> timedelta | None:
    """The agent phase's launcher time limit from `limit_minutes`; `None` when absent or at fault."""
    if "limit_minutes" not in table:
        return None
    minutes = table["limit_minutes"]
    if not _is_count(minutes, _MINUTES):
        found.append(("limit_minutes", _count_message(_MINUTES)))
        return None
    return timedelta(minutes=minutes)


def _read_blocks(table: Mapping[Any, Any], found: _Found) -> bool:
    """The agent phase's `blocks`; `True` when absent or at fault."""
    blocks = table.get("blocks", True)
    if not isinstance(blocks, bool):
        found.append(("blocks", _BOOLEAN))
        return True
    return blocks


def _read_notes(table: Mapping[Any, Any], found: _Found) -> tuple[str, ...]:
    """The agent phase's `notes` as a tuple, in order, possibly empty; one problem for the whole list at fault."""
    if "notes" not in table:
        return ()
    notes = table["notes"]
    if not isinstance(notes, list) or not all(_is_text(entry) for entry in notes):
        found.append(("notes", _TEXTS))
        return ()
    return tuple(notes)
