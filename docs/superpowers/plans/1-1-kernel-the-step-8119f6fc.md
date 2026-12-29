# 1.1 kernel: the step-order rules, stated once — design spec

Card: `8119f6fc` (Plan-Key `bootstrap-untangle/step-order`). Kind: refactor. Estimate: 130 changed lines.

Parent design: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `### step-order`.

## 1. Goal

The two rules that `RunConfig` applies to `task_step_order` become pure functions in `unlit/kernel/logic/step_order.py`,
so that the second set of run records (`runstore`, a later card) can call them instead of copying them. `RunConfig`
keeps its two methods; each becomes one line that calls its function. Nothing a caller of `RunConfig` can observe
changes, with the one exception named in 4.3.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The two rules both record sets need exist once (`R-TWINS`, last sentence). | parent spec, requirements table, line 45 |
| Every contract of section 8 holds, pinned by tests that are not edited (`R-SAME`). | parent spec, line 51 |
| `step_order.py` holds `STEP_ORDER_KEY`, `step_order_restored(data)`, `config_dump(dumped, check, task_edits)`: the bodies of `RunConfig._step_order_restored` and `RunConfig._without_absent_values` as pure functions. `models.py` keeps both methods, one line each; `STEP_ORDER_KEY` leaves `models.py`. | parent spec §5.1, first bullet (lines 259-262) |
| `runs/domain/models.py` loses those two bodies and nothing else. | parent spec §D1, "Decision" paragraph (lines 141-146) |
| The file is a pure function two modules share, not a record; it fits the `kernel/logic/` litmus. | parent spec §D1, "Consequences", third bullet (line 172) |
| `tests/kernel/logic/test_step_order.py`: a table per function; inputs and answers are those `tests/modules/runs/domain/test_models.py` already pins; that file is not edited and stays green. For this task the new file has one user module. | parent plan, `### step-order` |
| No `#` comments; contract-only docstrings; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched; nothing added to `tests/fakes/`; new tests written first; `uv run xarch where <path>` before creating a file. | parent plan, "Rules that bind every task"; `CLAUDE.md` "Rules for every card" |
| Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. | `CLAUDE.md` "Gates"; card |
| At most 300 changed lines (`git diff -M --numstat`); stop and report if a change would pass it. | `CLAUDE.md` "Cutting cards"; card |

Where the card and the parent plan differ, the card is right (card text).

## 3. Files

| File | Change |
|---|---|
| `unlit/kernel/logic/step_order.py` | New. `xarch where` places it in part `kernel/logic/`: may import `kernel/logic/` and `kernel/` only, no third-party libraries (standard library `typing` is allowed). |
| `unlit/modules/runs/domain/models.py` | `STEP_ORDER_KEY` and its docstring removed (they move to the new file). One import line added: `from unlit.kernel.logic.step_order import config_dump, step_order_restored`, in ruff's isort order next to the existing `unlit.kernel.logic.canceled` import. The two method bodies each become one `return` line. The decorators, signatures, method names and the `task_edits` field docstring stay. Nothing else changes. |
| `tests/kernel/logic/test_step_order.py` | New. Unit tier. One parametrised table per function plus the non-mutation tests. |

No other file changes. `grep -rn STEP_ORDER_KEY unlit tests` must, after the change, find it only in the new module and
its test.

## 4. Behaviour

### 4.1 `STEP_ORDER_KEY`

A module constant equal to `"task_step_order"`, with the docstring
"The key of a dumped `RunConfig` that keeps the order of its flow's step tables." (moved verbatim from `models.py`).

### 4.2 `step_order_restored(data: Any) -> Any`

The before-validation rule. Contract:

1. `data` that is not a `dict` is returned as given (the same object).
2. A `dict` without the key `task_step_order` is returned as given (the same object).
3. Otherwise the result is a new `dict`: a shallow copy of `data` without `task_step_order`, whose `task_edits` is a new
   `dict` equal to the input `task_edits` but whose `step` table has its entries in the order `task_step_order` names.
   Other keys of `data` and of `task_edits` are carried over unchanged.
4. The input is never mutated: `data`, its `task_edits` and its `step` table compare equal to, and keep the key order
   of, what they were before the call.
5. A `ValueError` whose message is exactly `task_step_order must name exactly the tables of task_edits.step` is raised
   when any of these holds:
   - `task_edits` is absent, is not a `dict`, or has no `step` key whose value is a `dict`;
   - `task_step_order` is not a `list`;
   - `task_step_order` misses a name of the `step` table, names one it does not have, or names one twice;
   - `task_step_order` holds an item that is not a `str` (see 4.3).

The function's docstring states items 1-5 (contract only).

### 4.3 The one deliberate fix: a non-string name

Today `sorted(map(str, order)) == sorted(tables)` lets an order such as `[1]` past the check against a step table keyed
`"1"`, and the next line, `tables[name]`, raises `KeyError` (or `TypeError` for an unhashable item such as `[["a"]]`).
Pydantic turns only `ValueError` and `AssertionError` from a validator into a `ValidationError`, so
`RunConfig.model_validate({"task_step_order": [1], "task_edits": {"step": {"1": {}}}})` crashes with a bare `KeyError`
instead of being refused. `CLAUDE.md` ("An obvious, fixable issue is fixed") applies: an order holding an item that is
not a `str` is refused with the same `ValueError` message as every other bad order. No test in `test_models.py` pins the
crash; every case it pins keeps its answer.

### 4.4 `config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]`

The serialisation rule, applied to what pydantic's default serialiser produced (`dumped`). Contract:

1. When `check` is `None`, the key `check` is absent from the result; otherwise the `check` entry of `dumped` is kept
   as given.
2. When `task_edits` is `None`, the key `task_edits` is absent from the result; otherwise it is kept as given.
3. When `task_edits` is not `None` and its `step` value is a `dict` with two entries or more, the result carries
   `task_step_order`: the list of the `step` table's names in their order in `task_edits` (not in `dumped`, whose order
   a mode may not keep).
4. When the `step` table has one entry or none, or `step` is absent or not a `dict`, the result has no
   `task_step_order`.
5. All other keys of `dumped` are kept as given. A missing `check` or `task_edits` key in `dumped` while the matching
   argument is `None` is not an error.
6. The function may update and return `dumped` itself (pydantic hands the wrap serialiser a fresh dict each call); a
   caller may rely only on the returned value.

`RunConfig._without_absent_values` becomes `return config_dump(handler(self), self.check, self.task_edits)`.
`RunConfig._step_order_restored` becomes `return step_order_restored(data)`.

### 4.5 What must not change

How a `RunConfig` (and a `Run` holding one) loads and dumps, in every mode (`model_dump()`, `model_dump(mode="json")`,
`model_dump_json()`, nested in `Run`), including the error text
`task_step_order must name exactly the tables of task_edits.step` inside the `ValidationError`.
`tests/modules/runs/domain/test_models.py` pins this and is not edited; it must stay green unchanged, in particular:

- `test_the_step_order_survives_a_store_that_sorts_keys`
- `test_a_flow_with_fewer_than_two_step_tables_dumps_no_order` (ids `no-step-table`, `one-step-table`)
- `test_a_step_order_that_does_not_name_the_step_tables_is_refused` (ids `missing-a-name`, `extra-name`, `no-edits`,
  `not-a-list`)
- `test_the_checker_and_the_edits_are_left_out_apart`, `test_a_config_without_a_checker_dumps_without_the_key`,
  `test_a_run_without_edits_dumps_its_config_without_the_key`, `test_a_config_with_no_edits_dumps_as_it_did`.

## 5. Tests

All new tests live in `tests/kernel/logic/test_step_order.py`, **unit tier**: the functions are pure (no I/O, clock,
process or pydantic), so a direct call with literal inputs is the whole proof; no fake is needed. The integration of
the functions with `RunConfig` is already proven by the existing `test_models.py` tests listed in 4.5 (domain unit tier,
unchanged), which is why no new `RunConfig` test is added.

Inputs are taken from `test_models.py` and repeated as literals in the new file (tests do not import from other test
modules): the four-step flow `OWN_STEPS_OUT_OF_NAME_ORDER` (steps `zed`, `alpha`, `lint`, `build`; order
`["zed", "alpha", "lint", "build"]`), `AN_EDITS = {"name": "task", "remove": ["validate_plan"]}` (no step table),
`A_LOADED_PROMPT_EDITS` (one step table `changelog`), and the checker dump `{"commands": ["c1", "c2"], "max_fixes": 3,
"protected": ["a/"]}`.

### 5.1 `step_order_restored`

| Test | Case | Expected |
|---|---|---|
| `test_data_without_an_order_comes_back_as_given` (param) | `None`, `"text"`, `["task_step_order"]`, `{}`, `{"task_edits": AN_EDITS}` | the result `is` the input |
| `test_the_step_table_is_put_in_the_named_order` | the four-step flow with its `step` table keyed in sorted order (`alpha`, `build`, `lint`, `zed`, as a store that sorts keys gives it), plus `task_step_order: ["zed", "alpha", "lint", "build"]` and another top-level key (`dry_run: True`) | `list(result["task_edits"]["step"]) == ["zed", "alpha", "lint", "build"]`; `"task_step_order" not in result`; `result["dry_run"] is True`; `result["task_edits"]["name"] == "task"`; each step table equal to its input |
| `test_the_input_is_not_mutated` | same payload, deep-copied beforehand | after the call, `data == copy`, `"task_step_order" in data`, and `list(data["task_edits"]["step"])` is still the sorted order |
| `test_an_order_that_does_not_name_the_step_tables_is_refused` (param, `pytest.raises(ValueError, match=...)` with the exact message) | ids: `missing-a-name` (`["zed"]`), `extra-name` (the four plus `"x"`), `a-name-twice` (`["zed", "zed", "alpha", "lint"]`), `not-a-list` (`"zed"`), `no-edits` (`{"task_step_order": ["zed"]}`), `edits-not-a-mapping` (`task_edits: "x"`), `no-step-table` (`task_edits: AN_EDITS`, order `[]`), `step-not-a-mapping` (`task_edits: {"step": ["zed"]}`), `a-name-not-a-string` (order `[1]`, step `{"1": {}}`), `an-unhashable-name` (order `[["zed"]]`, step `{"['zed']": {}}`) | `ValueError` with message `task_step_order must name exactly the tables of task_edits.step` |

The last two ids prove 4.3; they fail (with `KeyError`/`TypeError`) against a verbatim copy of today's body, which is the
red step for that fix.

### 5.2 `config_dump`

| Test | Case | Expected |
|---|---|---|
| `test_absent_check_and_edits_leave_the_dump` (param) | ids `neither`, `checker-only`, `edits-only`, `both`, on a base dump `{"dry_run": False, "check": None, "task_edits": None}` with the present values filled in (checker dump; `AN_EDITS`) | exactly the base without the keys whose argument is `None`; present values kept as given |
| `test_a_flow_with_two_step_tables_or_more_adds_the_order` (param) | ids `four-tables` (the four-step flow, order in `task_edits` is `zed, alpha, lint, build` while `dumped["task_edits"]["step"]` is keyed sorted), `two-tables` | `result["task_step_order"]` equals the names in `task_edits`' order (`["zed", "alpha", "lint", "build"]` for the first) |
| `test_a_flow_with_fewer_than_two_step_tables_adds_no_order` (param) | ids `no-edits` (`None`), `no-step-table` (`AN_EDITS`), `one-step-table` (`A_LOADED_PROMPT_EDITS`), `empty-step-table` (`{"step": {}}`), `step-not-a-mapping` (`{"step": ["zed", "alpha"]}`) | `"task_step_order" not in result` |
| `test_a_dump_missing_an_absent_key_is_accepted` | `dumped = {"dry_run": False}`, `check=None`, `task_edits=None` | result `== {"dry_run": False}` |

## 6. Out of scope

- Any record of `runstore`, `runstore/domain/run_config.py`, `run_tree.py`, the published re-exports and the adapters'
  repointing: sibling card `store-config` and the parent's 5.1 bullets after the first (they add the second user module
  of `step_order.py`).
- Any other rule of `models.py`: other validators, fields, defaults, `Status`, `canonical_status`, docstrings other
  than the removed `STEP_ORDER_KEY` one.
- The twin-drift gate tests of the parent's 5.3.
- Editing `tests/modules/runs/domain/test_models.py`, `tests/architecture/`, the profile or any gate.

## 7. Stop conditions

- `xarch where unlit/kernel/logic/step_order.py` or `uv run xarch check --strict` refuses the file with one user
  module: stop and report (the card says it was tried and accepted).
- Any test in `tests/modules/runs/domain/test_models.py` turns red: the move is wrong; find the mistake, never edit the
  test.
- The change passes 300 changed lines in `git diff -M --numstat`: stop and report.

## 8. Review focus (inputs no existing test exercised)

1. An order whose items are not strings (`[1]`, `[["a"]]`): refused with the `ValueError`, not a `KeyError` crash (4.3;
   pinned in 5.1).
2. An order naming a step twice while missing another: refused (pinned, `a-name-twice`).
3. A caller holding on to the payload after validation: the payload is not reordered or stripped (pinned,
   `test_the_input_is_not_mutated`).
4. A dump whose `step` keys came back in another order than `task_edits` (e.g. a mode that sorts): the order is taken
   from `task_edits`, the source of truth (pinned, `four-tables`).
5. `task_edits` present but `step` not a mapping (a hand-written profile): no order is dumped, and loading with an order
   is refused (pinned in 5.1 and 5.2, `step-not-a-mapping`).

---

# 1.1 kernel: the step-order rules, stated once — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move the two `task_step_order` rules of `RunConfig` into pure functions in `unlit/kernel/logic/step_order.py`, and make the two `RunConfig` methods one-line calls to them, refusing a non-string order item with the usual `ValueError`.

**Architecture:** A new `kernel/logic/` module holds `STEP_ORDER_KEY`, `step_order_restored(data)` and `config_dump(dumped, check, task_edits)`, standard library only. `unlit/modules/runs/domain/models.py` imports them; its `@model_validator`/`@model_serializer` methods keep their decorators and signatures and each body becomes one `return`. The new unit test file pins both functions; `tests/modules/runs/domain/test_models.py` (not edited) pins that `RunConfig` behaves as before.

**Tech Stack:** Python 3.13, pydantic v2 (only in `models.py`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/1-1-kernel-the-step-8119f6fc.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`; add nothing to `tests/fakes/`.
- Do not edit `tests/modules/runs/domain/test_models.py`; it must stay green unchanged.
- `unlit/kernel/logic/step_order.py` may import `kernel/logic/` and `kernel/` only, no third-party libraries (standard library `typing` is allowed).
- The refusal message is exactly `task_step_order must name exactly the tables of task_edits.step`.
- At most 300 changed lines (`git diff -M --numstat`); stop and report if a change would pass it.
- Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. (In this repository the verify step runs the whole suite; while working, run only the named test files.)
- Ruff: line length 140; `pytest.mark.parametrize` names as one comma-separated string, values as a list of `pytest.param(...)`.
- After the change, `grep -rn STEP_ORDER_KEY unlit tests` finds it only in `unlit/kernel/logic/step_order.py` and `tests/kernel/logic/test_step_order.py`.
- Tests and agents write temporary files only through `tempfile` or `tmp_path` (none are needed here).

## Review Focus

1. An order whose items are not strings (`[1]`, `[["zed"]]`): refused with the `ValueError`, never a `KeyError`/`TypeError` crash — pinned in Task 1 (`a-name-not-a-string`, `an-unhashable-name`).
2. An order naming a step twice while missing another: refused — pinned in Task 1 (`a-name-twice`).
3. A caller holding on to the payload after validation: the payload is not reordered or stripped — pinned in Task 1 (`test_the_input_is_not_mutated`).
4. A dump whose `step` keys came back in another order than `task_edits` (a mode that sorts): the order comes from `task_edits` — pinned in Task 1 (`four-tables`).
5. `task_edits` present but `step` not a mapping (a hand-written profile): no order is dumped, and loading with an order is refused — pinned in Task 1 (`step-not-a-mapping`, both tables).

---

## File Structure

| File | Responsibility |
|---|---|
| `unlit/kernel/logic/step_order.py` (new) | The step-order key and the two pure rules: restoring the `step` table order on load, and shaping a `RunConfig` dump. |
| `tests/kernel/logic/test_step_order.py` (new) | Unit tables for both functions plus the non-mutation test. |
| `unlit/modules/runs/domain/models.py` (modify, lines 15, 152-153, 203-224) | `RunConfig` delegates its two methods to the new functions. |

---

### Task 1: The pure step-order rules in `kernel/logic/`

**Files:**
- Create: `unlit/kernel/logic/step_order.py`
- Test: `tests/kernel/logic/test_step_order.py`

**Interfaces:**
- Consumes: nothing.
- Produces (Task 2 imports these from `unlit.kernel.logic.step_order`):
  - `STEP_ORDER_KEY: str` equal to `"task_step_order"`
  - `def step_order_restored(data: Any) -> Any`
  - `def config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]`

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/kernel/logic/step_order.py && uv run xarch where tests/kernel/logic/test_step_order.py`
Expected: part `kernel/logic/` ("may import: `kernel/logic/`, `kernel/`", "libraries: none"), and the test as "test, unit tier". If xarch places either elsewhere, stop and report (spec §7).

- [ ] **Step 2: Write the failing tests**

Create `tests/kernel/logic/test_step_order.py` with exactly this content:

```python
import copy

import pytest

from unlit.kernel.logic.step_order import STEP_ORDER_KEY, config_dump, step_order_restored

REFUSAL = "task_step_order must name exactly the tables of task_edits.step"

OWN_STEPS_OUT_OF_NAME_ORDER = {
    "name": "task",
    "step": {
        "zed": {"after": "implement", "run": ["true"]},
        "alpha": {"after": "implement", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
    },
}
"""A flow whose own steps are written out of their names' order."""

THE_FLOW_ORDER = ["zed", "alpha", "lint", "build"]

SORTED_STEPS = {
    "name": "task",
    "step": {
        "alpha": {"after": "implement", "run": ["true"]},
        "build": {"after": "lint", "run": ["true"]},
        "lint": {"after": "review", "run": ["true"]},
        "zed": {"after": "implement", "run": ["true"]},
    },
}
"""The same flow as a store that sorts keys gives it back."""

AN_EDITS = {"name": "task", "remove": ["validate_plan"]}

A_LOADED_PROMPT_EDITS = {
    "name": "task",
    "steps": ["plan", "changelog"],
    "step": {"changelog": {"after": "plan", "prompt": {"path": "p.md", "text": "Write the changelog.\n"}}},
}

A_CHECKER_DUMP = {"commands": ["c1", "c2"], "max_fixes": 3, "protected": ["a/"]}


def test_the_key_is_task_step_order():
    assert STEP_ORDER_KEY == "task_step_order"


@pytest.mark.parametrize("data", [
    pytest.param(None, id="none"),
    pytest.param("text", id="a-string"),
    pytest.param(["task_step_order"], id="a-list"),
    pytest.param({}, id="an-empty-mapping"),
    pytest.param({"task_edits": AN_EDITS}, id="a-mapping-without-the-order"),
])
def test_data_without_an_order_comes_back_as_given(data):
    assert step_order_restored(data) is data


def test_the_step_table_is_put_in_the_named_order():
    data = {"dry_run": True, "task_edits": SORTED_STEPS, "task_step_order": THE_FLOW_ORDER}

    result = step_order_restored(data)

    assert list(result["task_edits"]["step"]) == THE_FLOW_ORDER
    assert "task_step_order" not in result
    assert result["dry_run"] is True
    assert result["task_edits"]["name"] == "task"
    assert result["task_edits"]["step"] == OWN_STEPS_OUT_OF_NAME_ORDER["step"]
    assert all(result["task_edits"]["step"][name] == SORTED_STEPS["step"][name] for name in THE_FLOW_ORDER)


def test_the_input_is_not_mutated():
    data = {"dry_run": True, "task_edits": copy.deepcopy(SORTED_STEPS), "task_step_order": list(THE_FLOW_ORDER)}
    before = copy.deepcopy(data)

    step_order_restored(data)

    assert data == before
    assert "task_step_order" in data
    assert list(data) == ["dry_run", "task_edits", "task_step_order"]
    assert list(data["task_edits"]) == ["name", "step"]
    assert list(data["task_edits"]["step"]) == ["alpha", "build", "lint", "zed"]


@pytest.mark.parametrize("data", [
    pytest.param({"task_step_order": ["zed"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="missing-a-name"),
    pytest.param({"task_step_order": [*THE_FLOW_ORDER, "x"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="extra-name"),
    pytest.param({"task_step_order": ["zed", "zed", "alpha", "lint"], "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="a-name-twice"),
    pytest.param({"task_step_order": "zed", "task_edits": OWN_STEPS_OUT_OF_NAME_ORDER}, id="not-a-list"),
    pytest.param({"task_step_order": ["zed"]}, id="no-edits"),
    pytest.param({"task_step_order": ["zed"], "task_edits": "x"}, id="edits-not-a-mapping"),
    pytest.param({"task_step_order": [], "task_edits": AN_EDITS}, id="no-step-table"),
    pytest.param({"task_step_order": ["zed"], "task_edits": {"step": ["zed"]}}, id="step-not-a-mapping"),
    pytest.param({"task_step_order": [1], "task_edits": {"step": {"1": {}}}}, id="a-name-not-a-string"),
    pytest.param({"task_step_order": [["zed"]], "task_edits": {"step": {"['zed']": {}}}}, id="an-unhashable-name"),
])
def test_an_order_that_does_not_name_the_step_tables_is_refused(data):
    with pytest.raises(ValueError, match=f"^{REFUSAL}$"):
        step_order_restored(data)


@pytest.mark.parametrize("check, task_edits, expected", [
    pytest.param(None, None, {"dry_run": False}, id="neither"),
    pytest.param(A_CHECKER_DUMP, None, {"dry_run": False, "check": A_CHECKER_DUMP}, id="checker-only"),
    pytest.param(None, AN_EDITS, {"dry_run": False, "task_edits": AN_EDITS}, id="edits-only"),
    pytest.param(A_CHECKER_DUMP, AN_EDITS, {"dry_run": False, "check": A_CHECKER_DUMP, "task_edits": AN_EDITS}, id="both"),
])
def test_absent_check_and_edits_leave_the_dump(check, task_edits, expected):
    dumped = {"dry_run": False, "check": check, "task_edits": task_edits}

    result = config_dump(dumped, check, task_edits)

    assert result == expected
    assert list(result) == list(expected)
    if check is not None:
        assert result["check"] is check
    if task_edits is not None:
        assert result["task_edits"] is task_edits


@pytest.mark.parametrize("task_edits, dumped_edits, expected", [
    pytest.param(OWN_STEPS_OUT_OF_NAME_ORDER, SORTED_STEPS, THE_FLOW_ORDER, id="four-tables"),
    pytest.param({"step": {"b": {}, "a": {}}}, {"step": {"a": {}, "b": {}}}, ["b", "a"], id="two-tables"),
])
def test_a_flow_with_two_step_tables_or_more_adds_the_order(task_edits, dumped_edits, expected):
    dumped = {"dry_run": False, "check": None, "task_edits": dumped_edits}

    result = config_dump(dumped, None, task_edits)

    assert result["task_step_order"] == expected
    assert result["task_edits"] is dumped_edits
    assert "check" not in result


@pytest.mark.parametrize("task_edits", [
    pytest.param(None, id="no-edits"),
    pytest.param(AN_EDITS, id="no-step-table"),
    pytest.param(A_LOADED_PROMPT_EDITS, id="one-step-table"),
    pytest.param({"step": {}}, id="empty-step-table"),
    pytest.param({"step": ["zed", "alpha"]}, id="step-not-a-mapping"),
])
def test_a_flow_with_fewer_than_two_step_tables_adds_no_order(task_edits):
    dumped = {"dry_run": False, "check": None, "task_edits": task_edits}

    result = config_dump(dumped, None, task_edits)

    assert "task_step_order" not in result


def test_a_dump_missing_an_absent_key_is_accepted():
    assert config_dump({"dry_run": False}, None, None) == {"dry_run": False}
```

Notes for the engineer:
- The test imports only `copy`, `pytest` and `unlit.kernel.logic.step_order` — a unit test of `kernel/logic/` may not import pydantic, fakes or another module.
- The step tables in `OWN_STEPS_OUT_OF_NAME_ORDER` and `SORTED_STEPS` are equal as dicts (dict equality ignores order); the order check is `list(...)`.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/kernel/logic/test_step_order.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.kernel.logic.step_order'`.

- [ ] **Step 4: Write the module**

Create `unlit/kernel/logic/step_order.py` with exactly this content:

```python
from typing import Any

STEP_ORDER_KEY = "task_step_order"
"""The key of a dumped `RunConfig` that keeps the order of its flow's step tables."""

_REFUSAL = f"{STEP_ORDER_KEY} must name exactly the tables of task_edits.step"


def step_order_restored(data: Any) -> Any:
    """The payload with its `step` table in the order `task_step_order` names.

    `data` that is not a `dict`, or a `dict` without `task_step_order`, is returned as given (the same object).
    Otherwise the result is a new `dict`: a shallow copy of `data` without `task_step_order`, whose `task_edits` is a new
    `dict` equal to the given one except that its `step` table has its entries in the order `task_step_order` names;
    every other key of `data` and of `task_edits` is carried over unchanged. `data`, its `task_edits` and its `step`
    table are never mutated.

    Raises `ValueError` with the message `task_step_order must name exactly the tables of task_edits.step` when
    `task_edits` is absent, is not a `dict` or has no `step` value that is a `dict`; when `task_step_order` is not a
    `list`, holds an item that is not a `str`, or does not name every table of `step` exactly once and nothing else.
    """
    if not isinstance(data, dict) or STEP_ORDER_KEY not in data:
        return data
    restored = dict(data)
    order = restored.pop(STEP_ORDER_KEY)
    edits = restored.get("task_edits")
    tables = edits.get("step") if isinstance(edits, dict) else None
    if not (
        isinstance(tables, dict)
        and isinstance(order, list)
        and all(isinstance(name, str) for name in order)
        and len(order) == len(tables)
        and set(order) == set(tables)
    ):
        raise ValueError(_REFUSAL)
    restored["task_edits"] = {**edits, "step": {name: tables[name] for name in order}}
    return restored


def config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]:
    """The dump of a `RunConfig`, from what its default serialiser produced (`dumped`).

    The `check` key is absent when `check` is `None`, and the `task_edits` key when `task_edits` is `None`; a `dumped`
    already missing either key is accepted. When the `step` value of `task_edits` is a `dict` of two entries or more,
    the result also carries `task_step_order`: the names of those entries in their order in `task_edits`. Every other key
    of `dumped` is kept as given. `dumped` may be updated and returned; a caller relies only on the returned value.
    """
    if check is None:
        dumped.pop("check", None)
    if task_edits is None:
        dumped.pop("task_edits", None)
    tables = task_edits.get("step") if task_edits is not None else None
    if isinstance(tables, dict) and len(tables) > 1:
        dumped[STEP_ORDER_KEY] = list(tables)
    return dumped
```

Why `len(order) == len(tables) and set(order) == set(tables)`: with every item a `str`, equal sets and equal lengths mean each table is named exactly once (a repeated name would make the order's set smaller than its length), and unlike `sorted(...)` it never compares values of different types.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/kernel/logic/test_step_order.py`
Expected: all pass (30 tests).

- [ ] **Step 6: Lint and architecture check**

Run: `uv run ruff check unlit/kernel/logic/step_order.py tests/kernel/logic/test_step_order.py && uv run xarch check --strict`
Expected: no violations. At this point the module has no user module in `unlit/` yet; if `xarch check --strict` reports a strict finding for that (for example "a rule only one module needs" or a file only its test reaches), go on to Task 2 before committing and fold both tasks into one commit; any other finding: fix it by its `fix:` line.

- [ ] **Step 7: Commit**

```bash
git add unlit/kernel/logic/step_order.py tests/kernel/logic/test_step_order.py
git commit -m "feat(kernel): the step-order rules as pure functions"
```

---

### Task 2: `RunConfig` delegates to the step-order rules

**Files:**
- Modify: `unlit/modules/runs/domain/models.py:15` (imports), `:152-153` (remove `STEP_ORDER_KEY`), `:203-224` (the two method bodies)
- Test (not edited, must stay green): `tests/modules/runs/domain/test_models.py`

**Interfaces:**
- Consumes (from Task 1, `unlit.kernel.logic.step_order`): `config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]`, `step_order_restored(data: Any) -> Any`.
- Produces: nothing new; `RunConfig` keeps the methods `_step_order_restored` (classmethod, `@model_validator(mode="before")`) and `_without_absent_values` (`@model_serializer(mode="wrap")`) with their signatures.

This is a refactor: the RED for it is already in place as the unchanged `test_models.py` tests of spec §4.5. Run them first to have a green baseline.

- [ ] **Step 1: Run the pinning tests for a baseline**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_models.py`
Expected: all pass.

- [ ] **Step 2: Add the import**

In `unlit/modules/runs/domain/models.py`, replace

```python
from unlit.kernel.logic.canceled import canonical_status
```

with

```python
from unlit.kernel.logic.canceled import canonical_status
from unlit.kernel.logic.step_order import config_dump, step_order_restored
```

- [ ] **Step 3: Remove `STEP_ORDER_KEY` from `models.py`**

Delete these lines (and the blank line pair before `class RunConfig` stays two blank lines after `CheckConfig`):

```python
STEP_ORDER_KEY = "task_step_order"
"""The key of a dumped `RunConfig` that keeps the order of its flow's step tables."""


```

So that `CheckConfig`'s last line `    protected: list[str] = Field(default_factory=list)` is followed by two blank lines and then `class RunConfig(_Model):`.

- [ ] **Step 4: Replace the two method bodies**

Replace

```python
    @model_validator(mode="before")
    @classmethod
    def _step_order_restored(cls, data: Any) -> Any:
        if not isinstance(data, dict) or STEP_ORDER_KEY not in data:
            return data
        restored = dict(data)
        order = restored.pop(STEP_ORDER_KEY)
        edits = restored.get("task_edits")
        tables = edits.get("step") if isinstance(edits, dict) else None
        if not (isinstance(tables, dict) and isinstance(order, list) and sorted(map(str, order)) == sorted(tables)):
            raise ValueError(f"{STEP_ORDER_KEY} must name exactly the tables of task_edits.step")
        restored["task_edits"] = {**edits, "step": {name: tables[name] for name in order}}
        return restored

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        dumped = handler(self)
        for key in ("check", "task_edits"):
            if getattr(self, key) is None:
                dumped.pop(key, None)
        tables = self.task_edits.get("step") if self.task_edits is not None else None
        if isinstance(tables, dict) and len(tables) > 1:
            dumped[STEP_ORDER_KEY] = list(tables)
        return dumped
```

with

```python
    @model_validator(mode="before")
    @classmethod
    def _step_order_restored(cls, data: Any) -> Any:
        return step_order_restored(data)

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        return config_dump(handler(self), self.check, self.task_edits)
```

Nothing else in `models.py` changes: `Any` and `SerializerFunctionWrapHandler` are still used, the `task_edits` field docstring stays.

- [ ] **Step 5: Run the pinning tests and the new tests**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_models.py tests/kernel/logic/test_step_order.py`
Expected: all pass. If any `test_models.py` test is red, the move is wrong: find the mistake in `models.py` or `step_order.py`; never edit the test (spec §7).

- [ ] **Step 6: Check the key lives in one place and the size**

Run: `grep -rn STEP_ORDER_KEY unlit tests; git diff -M --numstat HEAD~1; git status --short`
Expected: `STEP_ORDER_KEY` only in `unlit/kernel/logic/step_order.py` and `tests/kernel/logic/test_step_order.py`; the card's total changed lines (Task 1 plus this diff) well under 300 (about 230); only `models.py` modified in this task.

- [ ] **Step 7: Lint and architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: no violations. If `xarch check --strict` refuses `step_order.py` with one user module, or flags the two one-line methods as "a method that only forwards", stop and report (spec §7: the card says it was tried and accepted) — do not loosen the profile and do not inline the functions back.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/domain/models.py
git commit -m "refactor(runs): RunConfig calls the step-order rules of kernel/logic"
```

---

## Self-review against the spec

- §3 files: Task 1 creates `step_order.py` and its test; Task 2 changes `models.py` (import, key removed, two one-line bodies). No other file.
- §4.1 key and verbatim docstring: Task 1 Step 4, pinned by `test_the_key_is_task_step_order`.
- §4.2 items 1-5: Step 4 body and docstring; tests `test_data_without_an_order_comes_back_as_given`, `test_the_step_table_is_put_in_the_named_order`, `test_the_input_is_not_mutated`, `test_an_order_that_does_not_name_the_step_tables_is_refused` (all ten ids of §5.1).
- §4.3 fix: `all(isinstance(name, str) ...)` plus the set/length check; ids `a-name-not-a-string`, `an-unhashable-name`.
- §4.4 items 1-6: `config_dump` body; tests of §5.2 (`neither`, `checker-only`, `edits-only`, `both`, `four-tables`, `two-tables`, the five fewer-than-two ids, the missing-key case).
- §4.5: Task 2 Steps 1 and 5 run `test_models.py` unchanged.
- §7 stop conditions: Task 1 Step 1, Task 2 Steps 5-7.
- Names match across tasks: `STEP_ORDER_KEY`, `step_order_restored`, `config_dump` with the same signatures.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 9c225cab -->
