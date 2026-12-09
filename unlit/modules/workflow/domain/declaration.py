"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, and a bundled workflow as
read."""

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
    `()` when none."""

    run: Callable[..., Any]
    args: Mapping[str, tuple[object, ...]] = field(default_factory=dict)
    texts: tuple[str, ...] = ()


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
