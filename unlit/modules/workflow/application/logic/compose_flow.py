"""Composing one flow into the phase tables of the run's `task`: its work steps in order, and the bookkeeping steps
placed around them."""

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
from unlit.modules.workflow.domain.declaration import BUILT_IN_STEPS, WORK_STEPS, DeclarationProblem, Flow, FlowPlan, LeftOut

_DOCUMENT_STEPS = ("spec", "validate_spec", "plan", "validate_plan")
_SUBJECTS = ("spec", "validate_spec", "plan")
_NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"


def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]:
    """The phase tables of the run's `task` for `flow`, the built-in steps it leaves out and its warnings, with `()`.

    `bundled` is the `task` declaration's phase tables, `checks` the check phases' or `()` for a run with no checker.
    It reads no file, clock or environment and changes no argument: every returned table is a new dict that shares no
    list or dict with `bundled` or `checks`.

    The work steps are `flow.steps`, or `WORK_STEPS` less `flow.remove` and less each step of `STEP_NEEDS` whose subject
    is not kept (each a `LeftOut`, in `WORK_STEPS` order); then each own step's `after` is placed directly after its
    anchor and after the own steps placed on that anchor earlier, in the order of `flow.tables`. `worktree` comes first,
    `mark_in_progress` directly after `explore` (else after `worktree`), `plan_check` directly before the first of
    `spec`, `validate_spec`, `plan` and `mark_validated` directly after `validate_plan` when the flow has
    `validate_plan`, `docs_commit` when the flow has `spec` or `plan` (directly before `implement` when that follows the
    last document step, else after that step, or after `mark_validated` when that follows it), the check phases after
    the work steps, `verify` after them unless `flow.verify` is false, and `mark_done` last. Each is its bundled table;
    `check` skips to `mark_done` when there is no `verify`, and the warnings then hold the one about it. An empty flow
    gives `bundled`, with `checks` before `verify`, table for table.
    """
    work, left_out = _kept(flow) if flow.steps is None else (list(flow.steps), ())
    _place(flow, work)
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    tables = tuple(_table(name, flow, by_name) for name in names)
    return FlowPlan(tables, left_out, () if flow.verify else (_NO_VERIFY,)), ()


def _kept(flow: Flow) -> tuple[list[str], tuple[LeftOut, ...]]:
    """The work steps of a flow with no `steps` before any `after` is placed, and the steps of `STEP_NEEDS` dropped
    because their subject is not kept, in `WORK_STEPS` order."""
    kept = [name for name in WORK_STEPS if name not in flow.remove]
    left_out = tuple(LeftOut(name, STEP_NEEDS[name]) for name in kept if name in STEP_NEEDS and STEP_NEEDS[name] not in kept)
    dropped = {entry.step for entry in left_out}
    return [name for name in kept if name not in dropped], left_out


def _place(flow: Flow, work: list[str]) -> None:
    """Insert into `work`, for a flow with no `steps`, each own step whose `after` names a step of `work` at its turn, in
    the order of `flow.tables`: directly after that step and after the own steps placed on it earlier."""
    if flow.steps is not None:
        return
    anchors: dict[str, str] = {}
    for name, written in flow.tables.items():
        anchor = written.get("after")
        if name in BUILT_IN_STEPS or not isinstance(anchor, str) or anchor not in work:
            continue
        at = work.index(anchor) + 1
        while at < len(work) and anchors.get(work[at]) == anchor:
            at += 1
        work.insert(at, name)
        anchors[name] = anchor


def _bookkept(work: list[str], checked: list[str], verify: bool) -> list[str]:
    """The names of the composed `task` in order: `work` with each bookkeeping step placed around it, the `checked`
    names after it, then `verify` when `verify` is true, then `mark_done`."""
    names = ["worktree", *work]
    names.insert(names.index("explore") + 1 if "explore" in names else 1, "mark_in_progress")
    if "validate_plan" in names:
        names.insert(min(names.index(name) for name in _SUBJECTS if name in names), "plan_check")
        names.insert(names.index("validate_plan") + 1, "mark_validated")
    documents = [name for name in names if name in _DOCUMENT_STEPS]
    if documents:
        names.insert(_docs_commit_at(names, documents[-1]), "docs_commit")
    names.extend(checked)
    if verify:
        names.append("verify")
    names.append("mark_done")
    return names


def _docs_commit_at(names: list[str], last: str) -> int:
    """Where `docs_commit` goes in `names`: directly before `implement` when it comes after `last`, the last document
    step; else directly after `last`, or after `mark_validated` when that follows it."""
    if "implement" in names and names.index("implement") > names.index(last):
        return names.index("implement")
    at = names.index(last) + 1
    return at + 1 if names[at:at + 1] == ["mark_validated"] else at


def _table(name: str, flow: Flow, by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`: its bundled table as a new dict, `check` skipping to `mark_done` when the flow
    has no `verify`; an own step's holds its name."""
    if name not in by_name:
        return {"name": name}
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    return table


def _fresh(table: Mapping[str, object]) -> dict[str, Any]:
    """A new dict of `table` whose values share no mutable object with it."""
    return {key: copy.deepcopy(value) for key, value in table.items()}
