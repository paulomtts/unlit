"""Composing one flow into the phase tables of the run's `task`: its work steps in order, each step's table in the
engine's grammar, and the bookkeeping steps placed around them."""

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.workflow.application.logic.flow_rules import STEP_NEEDS
from unlit.modules.workflow.domain.declaration import BUILT_IN_STEPS, WORK_STEPS, DeclarationProblem, Flow, FlowPlan, LeftOut

_DOCUMENT_STEPS = ("spec", "validate_spec", "plan", "validate_plan")
_SUBJECTS = ("spec", "validate_spec", "plan")
_FIRST_INPUTS = ("card", "parent_story", "branch", "base_branch")
_OWN_MINUTES = 30
_OWN_RETRY = {"max_attempts": 2, "on": ["schema_invalid"]}
_STEP_OK = "step_ok"
_NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"


def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]:
    """The phase tables of the run's `task` for `flow`, the built-in steps it leaves out and its warnings, with `()`.

    `bundled` is the `task` declaration's phase tables, `checks` the check phases' or `()` for a run with no checker.
    It reads no file, clock or environment and changes no argument: every returned table is a new dict that shares no
    list or dict with `bundled`, `checks` or `flow.tables`.

    The work steps are `flow.steps`, or `WORK_STEPS` less `flow.remove` and less each step of `STEP_NEEDS` whose subject
    is not kept (each a `LeftOut`, in `WORK_STEPS` order); then each own step's `after` is placed directly after its
    anchor and after the own steps placed on that anchor earlier, in the order of `flow.tables`. `worktree` comes first,
    `mark_in_progress` directly after `explore` (else after `worktree`), `plan_check` directly before the first of
    `spec`, `validate_spec`, `plan` and `mark_validated` directly after `validate_plan` when the flow has
    `validate_plan`, `docs_commit` when the flow has `spec` or `plan` (directly before `implement` when that follows the
    last document step, else after that step, or after `mark_validated` when that follows it), the check phases after
    the work steps, `verify` after them unless `flow.verify` is false, and `mark_done` last. Each is its bundled table;
    `check` skips to `mark_done` when there is no `verify`, and the warnings then hold the one about it.

    An own step's table is in the engine's grammar. An agent step runs the role of its name, answers `step`, reads its
    written `inputs` or `card`, `parent_story`, `branch`, `base_branch`, `spec_path` and `plan_path` when `spec` and
    `plan` come before it, and `feedback`; it has `timeout_minutes` (30 unless written), `limit_minutes` only when
    written, `model` when written, `blocks`, and a retry on a bad answer. A command step runs `run_commands` with its
    `run`, `best_effort` when it does not block. A step that blocks is held by `step_ok` and carries its `on_fail` as
    `{phase, max_loops?}`. A built-in step with a table is its bundled table with each written key laid over it
    (`timeout_minutes` also as `limit_minutes`, `on_fail` as `{phase, max_loops?}`, a `max_loops` alone set in the
    bundled `on_fail`) and `_written`, the written keys in the document's order. An empty flow gives `bundled`, with
    `checks` before `verify`, table for table.
    """
    work, left_out = _kept(flow) if flow.steps is None else (list(flow.steps), ())
    _place(flow, work)
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    tables = tuple(_table(name, flow, work, by_name) for name in names)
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


def _table(name: str, flow: Flow, work: list[str], by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`: an own step's in the engine's grammar; any other its bundled table as a new
    dict, `check` skipping to `mark_done` when the flow has no `verify`, with the flow's table of it laid over it."""
    if name not in by_name:
        return _own(name, flow.tables[name], work)
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    if name in flow.tables:
        _lay_over(table, flow.tables[name])
    return table


def _own(name: str, written: Mapping[str, Any], work: list[str]) -> dict[str, Any]:
    """An own step's table in the engine's grammar: a command step runs `run_commands`, an agent step runs the role
    `name` and answers `step`; a step that blocks is held by `step_ok` and carries its `on_fail`, one that does not never
    stops the card."""
    blocks = written.get("blocks", True)
    if "run" in written:
        table: dict[str, Any] = {"name": name, "step": "run_commands", "args": {"step_commands": list(written["run"])}}
        if not blocks:
            table["best_effort"] = True
    else:
        minutes = written.get("timeout_minutes", _OWN_MINUTES)
        inputs = list(written["inputs"]) if "inputs" in written else _default_inputs(name, work)
        table = {"name": name, "role": name, "prompt": dict(written["prompt"]), "inputs": inputs, "result": "step",
                 "blocks": blocks, "timeout_minutes": minutes, "retry": copy.deepcopy(_OWN_RETRY)}
        if "model" in written:
            table["model"] = written["model"]
        if "timeout_minutes" in written:
            table["limit_minutes"] = minutes
    if blocks:
        table["gates"] = [_STEP_OK]
        if "on_fail" in written:
            table["on_fail"] = _on_fail(written)
    return table


def _default_inputs(name: str, work: list[str]) -> list[str]:
    """An own agent step's inputs when it writes none: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path`
    and `plan_path` when `spec` and `plan` come before it in `work`, then `feedback`."""
    before = work[:work.index(name)]
    return [*_FIRST_INPUTS, *(f"{step}_path" for step in ("spec", "plan") if step in before), "feedback"]


def _on_fail(written: Mapping[str, Any]) -> dict[str, Any]:
    """The engine's `on_fail` of a step table that writes one: the step it names as `phase`, and `max_loops` when
    written."""
    target: dict[str, Any] = {"phase": written["on_fail"]}
    if "max_loops" in written:
        target["max_loops"] = written["max_loops"]
    return target


def _lay_over(table: dict[str, Any], written: Mapping[str, Any]) -> None:
    """Lay each key `written` for a built-in step over its bundled `table`: `timeout_minutes` also as `limit_minutes`,
    `on_fail` in the engine's form, a `max_loops` written alone into the bundled `on_fail`, any other key as a copy of
    the written value; then record the written keys, in order, as `_written`."""
    for key, value in written.items():
        if key == "timeout_minutes":
            table["timeout_minutes"] = table["limit_minutes"] = value
        elif key not in ("on_fail", "max_loops"):
            table[key] = copy.deepcopy(value)
    if "on_fail" in written:
        table["on_fail"] = _on_fail(written)
    elif "max_loops" in written:
        table["on_fail"] = {**table["on_fail"], "max_loops": written["max_loops"]}
    table["_written"] = tuple(written)


def _fresh(table: Mapping[str, object]) -> dict[str, Any]:
    """A new dict of `table` whose values share no mutable object with it."""
    return {key: copy.deepcopy(value) for key, value in table.items()}
