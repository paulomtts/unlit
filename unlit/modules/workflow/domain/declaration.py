"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, a bundled workflow as read, a
flow as read, a flow's plan, and one line of a composed `task`."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
from unlit.modules.workflow.domain.phases import Workflow

UNDECLARABLE_PHASE_NAMES: frozenset[str] = frozenset(RESERVED_CONTEXT_KEYS) | frozenset({
    "result",
    "feedback",
    "repo_documents",
    "suite_cmds",
    "allow_no_verification",
    "caller_provided",
    "provided_verification",
    "merge_tip",
    "conflict_files",
    "checks",
    "protected",
})
"""The names a declared phase may not take: every key of `RESERVED_CONTEXT_KEYS` and the other names the walk's binding
owns."""


@dataclass(frozen=True)
class DeclarationProblem:
    """One thing wrong with a declaration: `key` is the path into the table at fault (`gates[1]`, `args.status`)."""

    key: str
    message: str


@dataclass(frozen=True)
class StepEntry:
    """The code of a named step, and for each argument a declaration may set, the values it may take; with no `args`, a
    fresh empty mapping. `texts` names the arguments a declaration may set to a list of one or more strings, none blank;
    `()` when none. `heavy` says whether a step of this entry runs a suite and so holds a `gate` slot; `False` when not
    given."""

    run: Callable[..., Any]
    args: Mapping[str, tuple[object, ...]] = field(default_factory=dict)
    texts: tuple[str, ...] = ()
    heavy: bool = False


@dataclass(frozen=True)
class Registry:
    """What each word of a declaration stands for: its steps, gates, predicates and result records, by name."""

    steps: Mapping[str, StepEntry]
    gates: Mapping[str, Callable[..., Any]]
    predicates: Mapping[str, Callable[..., bool]]
    results: Mapping[str, type[BaseModel]]


@dataclass(frozen=True)
class Bundled:
    """A bundled workflow as read: the `workflow`, and the names of its phases its declaration marks `fixed`."""

    workflow: Workflow
    fixed: frozenset[str]


MAX_STEPS = 20
"""The most steps a flow's `steps` list holds."""

MAX_COMMANDS = 8
"""The most commands an own command step's `run` list holds."""

MAX_INSTRUCTIONS = 2000
"""The most characters a step's `instructions` holds."""

WORK_STEPS: tuple[str, ...] = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The seven built-in agent steps a flow is made of, in their order: the only names a flow's `remove` takes."""

BUILT_IN_STEPS: frozenset[str] = frozenset(WORK_STEPS) | frozenset({"fix"})
"""The names whose step table changes a built-in step: the seven of `WORK_STEPS`, and `fix`."""

BOOKKEEPING: tuple[str, ...] = (
    "worktree",
    "mark_in_progress",
    "plan_check",
    "mark_validated",
    "docs_commit",
    "check",
    "recheck",
    "verify",
    "mark_done",
)
"""The steps the engine places in every flow: a flow names none of them, in `steps`, in `remove` or as a step."""


@dataclass(frozen=True)
class FlowStep:
    """One step table of a flow, by the step's name."""

    name: str
    table: Mapping[str, object]


@dataclass(frozen=True)
class Flow:
    """One flow as read: its `name` or `None`; its `steps` in order, or `None` when it lists none; the built-in steps it
    `remove`s, in order; whether it `verify`s; and each step table by the step's name, in the document's order."""

    name: str | None
    steps: tuple[str, ...] | None
    remove: tuple[str, ...]
    verify: bool
    tables: Mapping[str, Mapping[str, object]]


@dataclass(frozen=True)
class LeftOut:
    """A built-in `step` the flow does not run because the step it `needs` was removed."""

    step: str
    needs: str


@dataclass(frozen=True)
class FlowLine:
    """One phase of a composed `task`, as it is shown to a person.

    `name` is the phase's name and `kind` is `agent`, `command` (an own command step) or `engine` (any other step).
    `does` is the role an agent phase runs, the commands of a command step joined by `" && "`, or the step word of an
    engine step. `prompt` is the path of the repository's prompt or `built-in` for an agent phase, else `None`; `model`,
    `minutes` (its time limit) and `text` (what each of its briefs holds before the rendered inputs, then its engine
    notes) are an agent phase's, else `None`; `inputs` and `notes` are an agent phase's, else empty. `blocks` is whether
    a failure stops the card, and `on_fail` the phase a failure goes back to, or `None`."""

    name: str
    kind: str
    does: str
    prompt: str | None
    model: str | None
    minutes: float | None
    inputs: tuple[str, ...]
    blocks: bool
    on_fail: str | None
    notes: tuple[str, ...]
    text: str | None


@dataclass(frozen=True)
class FlowPlan:
    """A flow composed: the phase `tables` of the run's `task` in order, the built-in steps `left_out`, in `WORK_STEPS`
    order, and the flow's `warnings`, in a fixed order."""

    tables: tuple[Mapping[str, object], ...]
    left_out: tuple[LeftOut, ...]
    warnings: tuple[str, ...]
