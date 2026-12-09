"""Composing one flow into the phase tables of the run's `task`: its work steps in order, each step's table in the
engine's grammar, and the bookkeeping steps placed around them."""

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from unlit.modules.workflow.application.logic.flow_rules import (
    ABSENT_NOTES,
    GATE_FALLBACKS,
    GATE_NEEDS,
    INPUT_FALLBACKS,
    INPUT_SOURCES,
    REPAIR_INPUTS,
    STEP_FALLBACKS,
    STEP_NEEDS,
    VERIFICATION_HOME,
)
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.domain.declaration import BUILT_IN_STEPS, WORK_STEPS, DeclarationProblem, Flow, FlowPlan, LeftOut

_DOCUMENT_STEPS = ("spec", "validate_spec", "plan", "validate_plan")
_SUBJECTS = ("spec", "validate_spec", "plan")
_FIRST_INPUTS = ("card", "parent_story", "branch", "base_branch")
_OWN_MINUTES = 30
_OWN_RETRY = {"max_attempts": 2, "on": ["schema_invalid"]}
_STEP_OK = "step_ok"
_NO_VERIFY = "no verification: this flow has no verify step, so no suite runs on a subtask"
_UNKNOWN = "names no built-in step and has no [step.{name}] table; the built-in steps are: " + ", ".join(WORK_STEPS)
_NEEDS = "{step!r} needs the step {need!r} before it"
_NOT_IN_FLOW = "is not a step of this flow"
_NO_ANCHOR = "names no step of this flow; the steps are: {names}"
_NOT_BEFORE = "must name a step that comes before {name!r}"
_NO_ON_FAIL = "needs on_fail: say which step a failure goes back to"
_ADVISORY_ON_FAIL = "does nothing on a step with blocks = false"
_NOT_PRODUCED = "{input!r} is produced by no step before {name!r}"
_NO_INPUT = "is no input; the inputs are: " + ", ".join(sorted(INPUT_NAMES))
_SKIPPED = "{input!r} may leave {name!r} no answer: plan_check skips it when the card has a validated plan"
_ADVISORY = "{input!r} may leave {name!r} no answer: it does not block, so a failure gives none"
_NOT_IN_REPAIR = ("{input!r} is not given to fix when it runs again after Integrate; fix may read: "
                  + ", ".join(sorted(REPAIR_INPUTS)))
_FIX = "fix"
_DOCS_COMMIT = "docs_commit"
_ANSWER_NOTES = {"explore": "answer_explore", "spec": "answer_spec", "plan": "answer_plan", "validate_spec": "answer_critic",
                 "validate_plan": "answer_critic", "implement": "answer_implement"}


def compose_flow(
    bundled: Sequence[Mapping[str, object]],
    checks: Sequence[Mapping[str, object]],
    flow: Flow,
) -> tuple[FlowPlan | None, tuple[DeclarationProblem, ...]]:
    """The phase tables of the run's `task` for `flow`, the built-in steps it leaves out and its warnings; or `None`
    with every problem of the flow's composition.

    `bundled` is the `task` declaration's phase tables, `checks` the check phases' or `()` for a run with no checker.
    The plan is `None` exactly when the problem tuple is not empty. It never raises for a `Flow` that `read_flow`
    returns, reads no file, clock or environment and changes no argument: every returned table is a new dict that shares
    no list or dict with `bundled`, `checks` or `flow.tables`.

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
    bundled `on_fail`). An empty flow gives `bundled`, with `checks` before `verify`, table for table.

    A built-in step then fits the flow. When the repository wrote no `inputs` for it, each bundled input whose
    `INPUT_SOURCES` step is neither the step nor one before it is left out and its `INPUT_FALLBACKS` are resolved the
    same way in its place, none repeated and none the step reads later itself; `notes` lists the `ABSENT_NOTES` name of
    each input left out, in the bundled order, set only when not empty and the repository wrote no `prompt`. Each gate of
    `GATE_NEEDS` whose step is not in the flow becomes its `GATE_FALLBACKS` gate or is dropped; a `STEP_FALLBACKS` step
    word becomes the word of the first missing work step. Then every agent step whose table holds a repository's
    `prompt` gets `notes`, in this order: `one_shot`; `no_commit` when `docs_commit` comes after it; `writes_spec` for
    `spec`, `writes_plan` for `plan`; `trailer` when `docs_commit` comes before it; the answer note of `explore`, `spec`,
    `plan`, `validate_spec`, `validate_plan` (`answer_critic`) and `implement`; for `review`, `review_facts_tagged` when
    `docs_commit` comes before it and `review_facts` when the flow has no `docs_commit`; `fix_rules` for `fix`. Such a
    step after `docs_commit` reads `plan_hash`, appended when missing. Then every agent step an `on_fail` names reads
    `feedback`, appended when missing, and when the flow has `verify` and no table holds the gate `verification`, the
    `VERIFICATION_HOME` table gets it. Written `inputs` are kept as written, except that a step with a repository's
    prompt after `docs_commit` always reads `plan_hash`.

    The problems, each a `DeclarationProblem`: first, by index, a name of `steps` that is neither built-in nor an own
    step with a table, or a step of `STEP_NEEDS` listed with no subject before it; then, table by table in the order of
    `flow.tables`, a table of a step not in the flow, or else an `after` whose anchor is no work step at its turn, or
    else an `on_fail` on an own step that does not block, or one naming no work step before the step (any work step for
    `fix`), and a `max_loops` with no `on_fail` written or bundled, then each written input, by index, that is neither
    a name of `INPUT_NAMES` whose `INPUT_SOURCES` step is the step or one before it, nor a step before it, or that is a
    step before it which may leave no answer: one between `plan_check` and `docs_commit`, which `plan_check` skips when
    the card has a validated plan, or one that does not block (an own step with `blocks = false`, a best-effort
    bundled step), which leaves none when it fails; and each written input of `fix` that is not one of
    `REPAIR_INPUTS`, which the `repair` walk does not give it when it runs `fix` again after Integrate. None is reported
    twice.
    """
    found: list[DeclarationProblem] = []
    work, left_out = _kept(flow) if flow.steps is None else _listed(flow, flow.steps, found)
    unplaced = _place(flow, work)
    by_name = {str(table["name"]): table for table in (*bundled, *checks)}
    names = _bookkept(work, [str(table["name"]) for table in checks], flow.verify)
    silent = _silent(flow, names, by_name)
    for name, written in flow.tables.items():
        found.extend(_table_problems(name, written, work, names, unplaced, bool(checks), by_name, silent))
    if found:
        return None, tuple(found)
    tables = [_table(name, flow, names, by_name) for name in names]
    _tell_own_prompts(tables, names)
    _give_feedback(tables)
    _carry_verification(tables, names)
    return FlowPlan(tuple(tables), left_out, () if flow.verify else (_NO_VERIFY,)), ()


def _kept(flow: Flow) -> tuple[list[str], tuple[LeftOut, ...]]:
    """The work steps of a flow with no `steps` before any `after` is placed, and the steps of `STEP_NEEDS` dropped
    because their subject is not kept, in `WORK_STEPS` order."""
    kept = [name for name in WORK_STEPS if name not in flow.remove]
    left_out = tuple(LeftOut(name, STEP_NEEDS[name]) for name in kept if name in STEP_NEEDS and STEP_NEEDS[name] not in kept)
    dropped = {entry.step for entry in left_out}
    return [name for name in kept if name not in dropped], left_out


def _listed(flow: Flow, steps: tuple[str, ...], found: list[DeclarationProblem]) -> tuple[list[str], tuple[LeftOut, ...]]:
    """The work steps of a flow with `steps`: each listed name that is built-in or an own step with a table, in order,
    and no step left out; a name that is neither, and a step of `STEP_NEEDS` whose subject is not listed before it,
    added to `found` by index."""
    work: list[str] = []
    for index, name in enumerate(steps):
        if name not in WORK_STEPS and (name in BUILT_IN_STEPS or name not in flow.tables):
            found.append(DeclarationProblem(f"steps[{index}]", _UNKNOWN.format(name=name)))
            continue
        need = STEP_NEEDS.get(name)
        if need is not None and need not in steps[:index]:
            found.append(DeclarationProblem(f"steps[{index}]", _NEEDS.format(step=name, need=need)))
        work.append(name)
    return work, ()


def _place(flow: Flow, work: list[str]) -> dict[str, str]:
    """Insert into `work`, for a flow with no `steps`, each own step whose `after` names a step of `work` at its turn, in
    the order of `flow.tables`: directly after that step and after the own steps placed on it earlier. The `after`
    problem of each own step not placed, by its name."""
    unplaced: dict[str, str] = {}
    if flow.steps is not None:
        return unplaced
    anchors: dict[str, str] = {}
    for name, written in flow.tables.items():
        anchor = written.get("after")
        if name in BUILT_IN_STEPS or not isinstance(anchor, str):
            continue
        if anchor not in work:
            unplaced[name] = _NO_ANCHOR.format(names=", ".join(work))
            continue
        at = work.index(anchor) + 1
        while at < len(work) and anchors.get(work[at]) == anchor:
            at += 1
        work.insert(at, name)
        anchors[name] = anchor
    return unplaced


def _table_problems(
    name: str,
    written: Mapping[str, Any],
    work: list[str],
    names: list[str],
    unplaced: Mapping[str, str],
    checked: bool,
    by_name: Mapping[str, Mapping[str, object]],
    silent: Mapping[str, str],
) -> list[DeclarationProblem]:
    """The problems of the flow's table of the step `name`, given the final `work` steps and the composed `names`: its
    unplaced `after` alone, or else its not being a step of the flow alone (`fix` is one when `checked`), or else its
    `on_fail` problem, then its `max_loops` problem, then its written inputs' problems."""
    path = f"step.{name}"
    if name in unplaced:
        return [DeclarationProblem(f"{path}.after", unplaced[name])]
    if name not in work and not (name == "fix" and checked):
        return [DeclarationProblem(path, _NOT_IN_FLOW)]
    problems: list[DeclarationProblem] = []
    if "on_fail" in written:
        before = work[:work.index(name)] if name in work else work
        if name not in BUILT_IN_STEPS and written.get("blocks", True) is False:
            problems.append(DeclarationProblem(f"{path}.on_fail", _ADVISORY_ON_FAIL))
        elif written["on_fail"] not in before:
            problems.append(DeclarationProblem(f"{path}.on_fail", _NOT_BEFORE.format(name=name)))
    if "max_loops" in written and "on_fail" not in written and "on_fail" not in by_name.get(name, {}):
        problems.append(DeclarationProblem(f"{path}.max_loops", _NO_ON_FAIL))
    problems.extend(_input_problems(name, written, names, silent))
    return problems


def _silent(flow: Flow, names: list[str], by_name: Mapping[str, Mapping[str, object]]) -> dict[str, str]:
    """The steps of `names` that may leave no answer, each with the message that says why: those between `plan_check`
    and `docs_commit`, then those that do not block (an own step with `blocks = false`, a best-effort bundled step)."""
    silent: dict[str, str] = {}
    if "plan_check" in names:
        for step in names[names.index("plan_check") + 1:names.index(_DOCS_COMMIT)]:
            silent[step] = _SKIPPED
    for step in names:
        own = flow.tables.get(step, {}) if step not in by_name else {}
        if step not in silent and (own.get("blocks", True) is False or by_name.get(step, {}).get("best_effort")):
            silent[step] = _ADVISORY
    return silent


def _input_problems(
    name: str, written: Mapping[str, Any], names: list[str], silent: Mapping[str, str],
) -> list[DeclarationProblem]:
    """A problem for each written input of the step `name`, by index, that is neither available to it (see
    `_produced`) nor a name before it in `names`, or that is a name before it in `silent`: not produced before it when
    the input is a name of `INPUT_NAMES` or of `names`, else no input at all; the `silent` message of a step that may
    leave no answer. An input of `fix` that is available to it but not one of `REPAIR_INPUTS` is refused as not given
    to `fix` in the `repair` walk."""
    before = names[:names.index(name)]
    problems: list[DeclarationProblem] = []
    for index, entry in enumerate(written.get("inputs", ())):
        if entry in INPUT_NAMES and _produced(entry, name, before) or entry in before and entry not in silent:
            if name != _FIX or entry in REPAIR_INPUTS:
                continue
            message = _NOT_IN_REPAIR.format(input=entry)
        elif entry in before:
            message = silent[entry].format(input=entry, name=name)
        else:
            known = entry in INPUT_NAMES or entry in names
            message = _NOT_PRODUCED.format(input=entry, name=name) if known else _NO_INPUT
        problems.append(DeclarationProblem(f"step.{name}.inputs[{index}]", message))
    return problems


def _produced(entry: str, name: str, before: Sequence[str]) -> bool:
    """Whether the step `name` can read the input `entry`: it has no `INPUT_SOURCES` step, or that step is `name` or one
    of `before`."""
    source = INPUT_SOURCES.get(entry)
    return source is None or source == name or source in before


def _bookkept(work: list[str], checked: list[str], verify: bool) -> list[str]:
    """The names of the composed `task` in order: `work` with each bookkeeping step placed around it, the `checked`
    names after it, then `verify` when `verify` is true, then `mark_done`. `plan_check` is placed only when `work` has
    one of `spec`, `validate_spec` and `plan`."""
    names = ["worktree", *work]
    names.insert(names.index("explore") + 1 if "explore" in names else 1, "mark_in_progress")
    if "validate_plan" in names:
        subjects = [names.index(name) for name in _SUBJECTS if name in names]
        if subjects:
            names.insert(min(subjects), "plan_check")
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


def _table(name: str, flow: Flow, names: list[str], by_name: Mapping[str, Mapping[str, object]]) -> dict[str, Any]:
    """The phase table of the step `name`, given the composed `names`: an own step's in the engine's grammar; any other
    its bundled table as a new dict, `check` skipping to `mark_done` when the flow has no `verify`, with the flow's table
    of it laid over it, fitted to the flow."""
    if name not in by_name:
        return _own(name, flow.tables[name], names)
    table = _fresh(by_name[name])
    if name == "check" and not flow.verify:
        table["skip_to"] = "mark_done"
    written = flow.tables.get(name, {})
    _lay_over(table, written)
    _fit(table, written, names)
    return table


def _fit(table: dict[str, Any], written: Mapping[str, Any], names: list[str]) -> None:
    """Fit a built-in `table` to the composed `names`: its inputs, unless `written` has `inputs`, with the `notes` of
    the inputs it lost unless `written` has `prompt`; its gates; its step word."""
    name = str(table["name"])
    if "inputs" in table and "inputs" not in written:
        inputs, notes = _fitted_inputs(name, table["inputs"], names[:names.index(name)])
        table["inputs"] = inputs
        if notes and "prompt" not in written:
            table["notes"] = notes
    if "gates" in table:
        fitted = [_fitted_gate(gate, names) for gate in table["gates"]]
        table["gates"] = [gate for gate in fitted if gate is not None]
    words = STEP_FALLBACKS.get(str(table.get("step")), {})
    missing = next((step for step in words if step not in names), None)
    if missing is not None:
        table["step"] = words[missing]


def _fitted_inputs(name: str, inputs: Sequence[str], before: Sequence[str]) -> tuple[list[str], list[str]]:
    """The bundled `inputs` of the step `name` fitted to the steps `before` it, and the `ABSENT_NOTES` names of those
    left out, in the bundled order."""
    kept: list[str] = []
    notes: list[str] = []
    for at, entry in enumerate(inputs):
        if not _produced(entry, name, before) and entry in ABSENT_NOTES:
            notes.append(ABSENT_NOTES[entry])
        _resolve(entry, name, before, kept, inputs[at + 1:])
    return kept, notes


def _resolve(entry: str, name: str, before: Sequence[str], kept: list[str], later: Sequence[str]) -> None:
    """Append `entry` to `kept` when the step `name` can read it and it is not there yet; else resolve each of its
    `INPUT_FALLBACKS` the same way, in place, except one in `later`."""
    if entry in kept:
        return
    if _produced(entry, name, before):
        kept.append(entry)
        return
    for fallback in INPUT_FALLBACKS.get(entry, ()):
        if fallback not in later:
            _resolve(fallback, name, before, kept, later)


def _fitted_gate(gate: str, names: Sequence[str]) -> str | None:
    """`gate` when it reads no step of `GATE_NEEDS` or that step is in `names`; else its `GATE_FALLBACKS` gate, or
    `None` for a gate with none."""
    if gate not in GATE_NEEDS or GATE_NEEDS[gate] in names:
        return gate
    return GATE_FALLBACKS.get(gate)


def _tell_own_prompts(tables: Sequence[dict[str, Any]], names: list[str]) -> None:
    """Give each agent table (one with `role`) of `tables` that holds a repository's `prompt` its `_prompt_notes` as a
    new list, and append `plan_hash` to its inputs when `docs_commit` comes before it in `names` and it does not read it
    yet. `tables` and `names` are in the same order."""
    for at, table in enumerate(tables):
        if "role" not in table or "prompt" not in table:
            continue
        before, after = names[:at], names[at + 1:]
        table["notes"] = _prompt_notes(str(table["name"]), before, after)
        inputs = table.get("inputs", [])
        if _DOCS_COMMIT in before and "plan_hash" not in inputs:
            table["inputs"] = [*inputs, "plan_hash"]


def _prompt_notes(name: str, before: Sequence[str], after: Sequence[str]) -> list[str]:
    """The engine notes of the step `name` with a repository's prompt, given the composed names `before` and `after`
    it."""
    committed = _DOCS_COMMIT in before
    notes = ["one_shot"]
    if _DOCS_COMMIT in after:
        notes.append("no_commit")
    if name in ("spec", "plan"):
        notes.append(f"writes_{name}")
    if committed:
        notes.append("trailer")
    if name in _ANSWER_NOTES:
        notes.append(_ANSWER_NOTES[name])
    if name == "review" and committed:
        notes.append("review_facts_tagged")
    if name == "review" and _DOCS_COMMIT not in (*before, *after):
        notes.append("review_facts")
    if name == "fix":
        notes.append("fix_rules")
    return notes


def _give_feedback(tables: Sequence[dict[str, Any]]) -> None:
    """Append `feedback` to the inputs of each agent table (one with `role`) that an `on_fail` of `tables` names and
    that does not read it yet."""
    targets = {table["on_fail"]["phase"] for table in tables if "on_fail" in table}
    for table in tables:
        if "role" in table and table["name"] in targets and "feedback" not in table.get("inputs", ()):
            table["inputs"] = [*table.get("inputs", ()), "feedback"]


def _carry_verification(tables: Sequence[dict[str, Any]], names: Sequence[str]) -> None:
    """Give the `VERIFICATION_HOME` table the gate `verification` when `verify` is in `names` and no table holds it."""
    if "verify" not in names or any("verification" in table.get("gates", ()) for table in tables):
        return
    home = next(table for table in tables if table["name"] == VERIFICATION_HOME)
    home["gates"] = [*home.get("gates", ()), "verification"]


def _own(name: str, written: Mapping[str, Any], names: list[str]) -> dict[str, Any]:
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
        inputs = list(written["inputs"]) if "inputs" in written else _default_inputs(name, names)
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


def _default_inputs(name: str, names: list[str]) -> list[str]:
    """An own agent step's inputs when it writes none: `card`, `parent_story`, `branch`, `base_branch`, then `spec_path`
    and `plan_path` when `spec` and `plan` come before it in `names`, then `feedback`."""
    before = names[:names.index(name)]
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
    the written value."""
    for key, value in written.items():
        if key == "timeout_minutes":
            table["timeout_minutes"] = table["limit_minutes"] = value
        elif key not in ("on_fail", "max_loops"):
            table[key] = copy.deepcopy(value)
    if "on_fail" in written:
        table["on_fail"] = _on_fail(written)
    elif "max_loops" in written:
        table["on_fail"] = {**table["on_fail"], "max_loops": written["max_loops"]}


def _fresh(table: Mapping[str, object]) -> dict[str, Any]:
    """A new dict of `table` whose values share no mutable object with it."""
    return {key: copy.deepcopy(value) for key, value in table.items()}
