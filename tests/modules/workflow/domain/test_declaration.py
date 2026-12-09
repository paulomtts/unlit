import dataclasses

import pytest

from unlit.modules.workflow.domain.declaration import (
    UNDECLARABLE_PHASE_NAMES,
    Bundled,
    DeclarationProblem,
    Registry,
    StepEntry,
)
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
from unlit.modules.workflow.domain.phases import Step, Workflow
from unlit.modules.workflow.domain.results import CriticResult, ExploreResult

OTHER_UNDECLARABLE = {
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
}


def run_a(worktree): return {"ok": True}
def run_b(worktree): return {"ok": True}
def gate_a(result): return None
def when_a(state): return True


def registry(**tables):
    return Registry(**{
        "steps": {"a": StepEntry(run_a)},
        "gates": {"a": gate_a},
        "predicates": {"a": when_a},
        "results": {"a": ExploreResult},
    } | tables)


def test_a_declaration_problem_is_frozen_and_compares_by_value():
    problem = DeclarationProblem("gates[1]", "no gate named 'nope'")
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(problem, "key", "args.status")
    assert (
        problem == DeclarationProblem("gates[1]", "no gate named 'nope'"),
        problem == DeclarationProblem("args.status", "no gate named 'nope'"),
        problem == DeclarationProblem("gates[1]", "another message"),
    ) == (True, False, False)


def test_a_step_entry_defaults_to_no_arguments():
    first, second = StepEntry(run_a), StepEntry(run_a)
    assert (first.args, first.args is second.args) == ({}, False)


def test_step_entry_has_no_texts_by_default():
    assert StepEntry(run_a).texts == ()
    assert StepEntry(run_a, {"shell": ("bash",)}).texts == ()
    assert StepEntry(run_a, texts=("commands",)).texts == ("commands",)


def test_a_step_entry_is_frozen_and_compares_by_value():
    entry = StepEntry(run_a, {"status": ("in_progress", "done")})
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(entry, "run", run_b)
    assert (
        entry == StepEntry(run_a, {"status": ("in_progress", "done")}),
        entry == StepEntry(run_b, {"status": ("in_progress", "done")}),
        entry == StepEntry(run_a, {"status": ("done",)}),
        entry == StepEntry(run_a),
    ) == (True, False, False, False)


def test_a_registry_is_frozen_and_compares_by_value():
    built = registry()
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(built, "gates", {})
    assert (
        built == registry(),
        built == registry(steps={"a": StepEntry(run_b)}),
        built == registry(gates={"b": gate_a}),
        built == registry(predicates={}),
        built == registry(results={"a": CriticResult}),
    ) == (True, False, False, False, False)


def test_the_undeclarable_names_are_the_reserved_keys_and_these_eleven():
    assert UNDECLARABLE_PHASE_NAMES == frozenset(set(RESERVED_CONTEXT_KEYS) | OTHER_UNDECLARABLE)
    assert (len(UNDECLARABLE_PHASE_NAMES), isinstance(UNDECLARABLE_PHASE_NAMES, frozenset)) == (22, True)


def test_a_bundled_record_compares_by_value():
    workflow = Workflow("task", (Step("verify", run_a),))
    bundled = Bundled(workflow, frozenset({"verify"}))
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(bundled, "fixed", frozenset())
    assert (
        bundled == Bundled(Workflow("task", (Step("verify", run_a),)), frozenset({"verify"})),
        bundled == Bundled(workflow, frozenset()),
        bundled == Bundled(Workflow("integrate", workflow.phases), frozenset({"verify"})),
    ) == (True, False, False)
