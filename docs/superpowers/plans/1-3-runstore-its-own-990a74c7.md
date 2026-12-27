# 1.3 runstore: its own run tree records, published: design

Card `990a74c7` (story `0b17941c`, plan key `bootstrap-untangle/store-tree`), blocked by `73e66693` (1.2, the run
config records in `unlit/modules/runstore/domain/run_config.py`, on this branch as `059916e6`..`2a801e3e`).

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below. Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>` (commit `c9aa55b4`). Line numbers below are of that commit.
Where the card and PLAN differ, the card is right.

## 1. Goal

`runstore` states, in its own `domain/`, the run tree it stores: `Status`, `PhaseKind`, `AttemptStatus`, `Dispatch`,
`Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun` and `Run`. They behave exactly as the aliases and classes of the same names in
`unlit/modules/runs/domain/models.py`: same fields, types, constraints,
defaults, `extra` settings and class names, so a `ValidationError` reads the same and a dump is the same JSON.

`runstore`'s contract then publishes the nine record classes: `Attempt`, `CheckConfig`, `Dispatch`,
`HarnessAssignment`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`.

This is the second half of BU 5.1 (lines 265-270). Nothing but its test and the two re-export lists imports the new
file yet; the next card (`store-repoint`) points the adapters at it.

## 2. Inherited constraints

- **R-CYCLE** (BU line 44): no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports
  `unlit.modules.runs`. None of the four files of this card imports it, directly or through `runs`' contract.
- **R-TWINS** (BU line 45): the two record sets cannot drift unseen. The test that holds them together (BU 5.3, lines
  325-331) belongs to a later card, not this one. This card only makes the names it needs reachable from `runstore`'s
  contract (BU line 269-270).
- **D1** (BU lines 136-177): two record sets, by the owner's decision; the twin is deliberate. `runstore` gets its own
  records "with the same fields, constraints, defaults and class names as `runs/domain/models.py`" (line 141).
- **BU 5.1** (lines 265-270): `run_tree.py` holds the nine names above; `BoardStatus` is not brought, "the store does not
  use it" (line 266). The docstrings say what the store holds (line 268). `published.py` re-exports the nine record
  classes and `contract/__init__.py` lists them; "no name clashes with what the contract lists today" (lines 269-270;
  checked: none of the nine is in `runstore/contract/__init__.py` today).
- **BU 8** (lines 426-443): no observable contract changes. No command, result or adapter of `runstore` changes; the
  contract only gains nine listed names.
- **PLAN `store-tree`** (lines 111-121) and **PLAN "Rules that bind every task"** (lines 66-79) and `CLAUDE.md`: new
  tests written first; no `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract
  only (what a caller can rely on, never history, implementation or a comparison with `runs` or `am`); tests run real
  code, nothing added to `tests/fakes/`; `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`,
  `pyproject.toml`, `tests/recordings/` are not touched; temporary files only through `tempfile`/`tmp_path` (this card
  needs none); the three gates green on this card alone:
  - `uv run pytest -q -n 4`
  - `uv run ruff check`
  - `uv run xarch check --strict`
- **Size**: at most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). Estimate 245: about 120
  + 9 + 18 + 90.

## 3. Placement (checked with `uv run xarch where`)

| File | Part / tier | May import |
|---|---|---|
| `unlit/modules/runstore/domain/run_tree.py` (new) | `domain/` of `runstore`; library `pydantic` allowed; no clock, no I/O | its own `domain/`, `kernel/`, `kernel/logic/` |
| `unlit/modules/runstore/domain/published.py` (+9) | `domain/published` of `runstore`; never `typing.Any` or the `pure` list by use | its own `domain/` |
| `unlit/modules/runstore/contract/__init__.py` (+18) | `contract/`; package only | `module.domain/published`, `kernel/`, `kernel/logic/` |
| `tests/modules/runstore/domain/test_run_tree.py` (new) | unit tier, mirrors `domain/` of `runstore`; may not import fakes | the same as `run_tree.py`, plus `pytest`, `pydantic`; **not** `contract/` (checked: `xarch check --strict` refuses it) |
| `tests/modules/runstore/contract/test_run_records.py` (new, about 15 lines) | contract tier, mirrors `contract/`; the only test of this card that imports `unlit.modules.runstore.contract` | as `tests/modules/runstore/contract/test_lease_lost.py` does |

`contract/__init__.py` may import only from `domain/published`, so the nine classes reach the contract through
`published.py`, never by a direct import of `run_tree` or `run_config`.

## 4. Observable behavior

### 4.1 `unlit.modules.runstore.domain.run_tree`: names

| Name | Kind | Value |
|---|---|---|
| `Status` | type alias | `Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"], BeforeValidator(canonical_status)]`, `canonical_status` from `unlit/kernel/logic/canceled.py` |
| `PhaseKind` | type alias | `Literal["agent", "deterministic"]` |
| `AttemptStatus` | type alias | `Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]` |
| `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `Run` | pydantic models, `extra="forbid"`, not frozen | see 4.2 |

A private base class `_Model` with `ConfigDict(extra="forbid")` is declared in `run_tree.py` itself; it is not imported
from `run_config.py` and is not part of the module's names. `HarnessSeconds`, `DEFAULT_HARNESS_TIMEOUT` and `RunConfig`
are imported from `unlit.modules.runstore.domain.run_config`, never restated. `Launcher`, `BoardStatus`,
`HarnessAssignment`, `CheckConfig` and `RunConfig` are **not** declared in `run_tree.py`.

### 4.2 Fields

`Dispatch`:

| Field | Type | Default | Constraint |
|---|---|---|---|
| `harness`, `model`, `role` | `str` | required | min length 1 |
| `cwd`, `prompt_path`, `result_path` | `Path` | required | |
| `timeout` | `HarnessSeconds` | `DEFAULT_HARNESS_TIMEOUT` (1800.0) | finite, `> 0` |

`Attempt`:

| Field | Type | Default | Constraint |
|---|---|---|---|
| `n` | `int` | required | `> 0`, `strict=True` |
| `dispatch` | `Dispatch` | required | |
| `status` | `AttemptStatus` | `"started"` | |
| `exit_code` | `int \| None` | `None` | |
| `duration` | `float \| None` | `None` | `>= 0`, finite |
| `prompt_path`, `result_path`, `stdout_path` | `Path \| None` | `None` | |

`PhaseRun`: `name: str` (min length 1, required); `kind: PhaseKind` (required); `status: Status = "pending"`;
`started_at`, `ended_at: datetime | None = None`; `detail: str | None = None`; `attempts: list[Attempt] = []`.

`SubtaskRun`: `card_id`, `branch`, `base_branch: str` (each min length 1, required); `status: Status = "pending"`;
`worktree_path: Path | None = None`; `phases: list[PhaseRun] = []`.

`StoryRun`: `card_id: str` (min length 1, required); `title: str` (required); `level: int` (`>= 0`, required);
`status: Status = "pending"`; `tip_branch: str | None = None`; `subtasks: list[SubtaskRun] = []`.

`Run`, in this field order: `id`, `workflow: str` (min length 1, required); `repo_dir: Path` (required); `base_branch`,
`branch_prefix: str` (min length 1, required); `status: Status = "pending"`; `started_at: datetime | None = None`; `config: RunConfig = RunConfig()`
(default factory); `milestone_id: str | None = None`; `stories: list[StoryRun] = []`.

Field order in each class is the source's order, so `model_dump` keys come in the same order.

### 4.3 Behavior a caller relies on

1. **Unknown key refused at every level.** A payload with a key that is not a field raises `pydantic.ValidationError`
   at the top of `Run`, inside a story (`StoryRun`), a subtask (`SubtaskRun`), a phase (`PhaseRun`), an attempt
   (`Attempt`) and its dispatch (`Dispatch`), and inside `config` (`RunConfig`, already held by 1.2).
2. **The legacy status reads canonical.** `"cancelled"` loads as `"canceled"` wherever a `Status` is read: `Run`,
   `StoryRun`, `SubtaskRun`, `PhaseRun`. The dump then carries `"canceled"`.
3. **Only the seven statuses.** A status outside the seven (for example `"bogus"`, `"Canceled"`, `"cancel"`) raises
   `ValidationError` at each of the four levels. An `AttemptStatus` outside its five, and a `PhaseKind` outside its two,
   are refused too.
4. **An attempt in flight.** `Attempt` built with only `n` and `dispatch` has `status == "started"`,
   `exit_code is None`, `duration is None` and all three paths `None`.
5. **Optional keys load their default.** A `Run` payload without `milestone_id` loads with `milestone_id is None`; a
   `Run` payload without `config` loads with `config == RunConfig()`; a `Dispatch` payload without `timeout` loads
   with `1800.0`.
6. **Value bounds** match the source: `Attempt.n` of `0`, or of `"1"` (strict), a negative or non-finite `duration`, a
   non-positive `Dispatch.timeout`, an empty `Run.id`, a negative `StoryRun.level` are each refused with
   `ValidationError`.
7. **Round trip.** A `Run` with a story, a subtask, a phase and an attempt, every optional field set, gives back an equal
   `Run` through `Run.model_validate(r.model_dump(mode="json"))` and `Run.model_validate_json(r.model_dump_json())`.

### 4.4 The published names

- `from unlit.modules.runstore.domain.published import X` works for each of the nine names, and the object is the
  same (`is`) as the one in `run_tree.py` or `run_config.py`.
- `from unlit.modules.runstore.contract import X` works for each of the nine, and each is in
  `unlit.modules.runstore.contract.__all__`. They join the contract's existing `published` import (alphabetical, as
  today) and are appended to `__all__` as one group.
- `published.py` re-exports them in the form it already uses for `LeaseLostError` (`from … import X as X`), so ruff
  does not flag the imports as unused. Its module docstring names the run tree and its config among the values the
  module hands out as they are.
- Nothing else in the contract changes: no command, no result, no existing name.

### 4.5 Docstrings

Each public name carries a docstring that says what the store holds and what a caller can rely on, for example:
`Status`: "Where a stored run, story, subtask or phase is in its life: one of the seven; the legacy spelling `cancelled`
is read as `canceled`." `Run`: "The root of a stored run tree: one invocation of one workflow." `Attempt`: "One dispatch
of one phase as stored, numbered from 1 within its phase; an attempt in flight is `started`, with no exit code and no
duration." The field docstrings of `Dispatch.timeout`, `PhaseRun.detail` and `Run.milestone_id` state the same contract
as the source, worded for the store. No docstring mentions `runs`, `am`, a copy, a twin or history, and none speaks of
what resume does with the field beyond what the store promises.

## 5. Tests

All in `tests/modules/runstore/domain/test_run_tree.py`, **unit tier**: each builds a record or calls its
`model_validate`/`model_dump` and asks it, with no port, no I/O, no clock and no fake (BU 10, line 471; `xarch where`
tier litmus). Shape follows `tests/modules/runstore/domain/test_run_config.py`: plain pytest,
`pytest.mark.parametrize` with `pytest.param(..., id=...)`, module-level payload constants, imports only from
`unlit.modules.runstore.domain.run_tree`, `unlit.modules.runstore.domain.run_config`,
`unlit.modules.runstore.domain.published`, `pydantic`, `pytest`. Written first; they
fail with `ModuleNotFoundError` until the module exists.

| # | Test | Proves |
|---|---|---|
| T1 | `test_an_unknown_key_is_refused`, parametrized over six levels: `Run`, a story, a subtask, a phase, an attempt, a dispatch (each an otherwise valid full `Run` payload with one extra key at that level) | 4.3.1 |
| T2 | `test_the_legacy_cancel_status_reads_canonical`, parametrized over `Run`, story, subtask, phase: the loaded status is `"canceled"` and so is the JSON dump's | 4.3.2 |
| T3 | `test_a_status_outside_the_seven_is_refused`, parametrized over the four levels with `"bogus"`, plus `"Canceled"` at one level | 4.3.3 |
| T4 | `test_an_attempt_in_flight_has_no_exit_code`: `Attempt(n=1, dispatch=...)` has `status "started"`, `exit_code`, `duration` and the three paths `None` | 4.3.4 |
| T5 | `test_a_run_without_a_milestone_loads_none`: a minimal `Run` payload has `milestone_id is None`, `config == RunConfig()`, `stories == []`, `status == "pending"` | 4.3.5 |
| T6 | `test_a_value_out_of_bounds_is_refused`, parametrized over the cases of 4.3.6, plus an unknown `AttemptStatus` and `PhaseKind` | 4.3.3, 4.3.6 |
| T7 | `test_a_full_run_round_trips`, through `mode="json"` and through `model_dump_json` | 4.3.7 |
| T8a | in `test_run_tree.py`: `test_the_domain_publishes_the_nine_records`, parametrized over the nine names: `published.X is` the class in `run_tree` or `run_config` | 4.4 |
| T8b | in the new `tests/modules/runstore/contract/test_run_records.py` (shape of `test_lease_lost.py`): `test_the_contract_publishes_the_nine_records`, parametrized over the nine names: `contract.X is published.X` and the name is in `contract.__all__` | 4.4 |

T1-T5 are the five the card names; T6-T8 pin the rest in a few lines each. If the file nears the size limit, T6 and T7
are trimmed first, never T1-T5 or T8a/T8b (T8b is the only test that reaches the contract's re-exports, and `dead-code` may need it). The size estimate grows by about 15 lines (about 260 of 300).

The payloads must not repeat four or more statements of `tests/modules/runs/domain/test_models.py` verbatim (guard
`no-duplicates` may read tests): use this file's own ids, branch names and paths (for example `"r-7"`, `"s-7"`,
`"ub/7"`), built in its own shape.

## 6. Error paths

- Every refusal is a `pydantic.ValidationError`. No new error class. Nothing is caught or translated.
- `canonical_status` returns a non-string input unchanged, so `status: 3` is refused by the `Literal`, not by the
  validator.

## 7. Stop conditions

Stop and report, do not work around, when:

- `uv run xarch check --strict` reports `no-twins` or `no-duplicates` for `run_tree.py` against
  `runs/domain/models.py` (BU 5.1 says it was tried and accepted; a finding means the premise is wrong);
- `dead-code` reports a new name as unreached;
- the contract's `uses.never: published` check, or `imports.may`, refuses the new import in `contract/__init__.py`;
- an existing test turns red;
- the change passes 300 changed lines;
- a gate needs a file outside the five named here (the four of the card and `tests/modules/runstore/contract/test_run_records.py`).

## 8. Out of scope

- Pointing any `runstore` adapter at the new records, moving `run_replay.py`, editing any existing test: card
  `store-repoint` (PLAN lines 123-140). `runstore`'s adapters keep importing `runs`' records after this card.
- Typing the contract's commands or results with the new records.
- The schema test and round-trip test that hold the two sets together (BU 5.3, lines 325-331): a later card.
- `BoardStatus`, `Launcher` in `run_tree.py`: the store does not use the first, and the second lives in
  `run_config.py`.
- Any change to `unlit/modules/runs/`, `unlit/kernel/logic/`, or `run_config.py`.

---

# 1.3 runstore: its own run tree records, published: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runstore` declares the run tree it stores (`Status`, `PhaseKind`, `AttemptStatus`, `Dispatch`, `Attempt`,
`PhaseRun`, `SubtaskRun`, `StoryRun`, `Run`) in its own `domain/run_tree.py`, and its contract publishes the nine
record classes.

**Architecture:** One new pydantic module in `unlit/modules/runstore/domain/` with the same fields, types, constraints,
defaults, `extra` settings and class names as `unlit/modules/runs/domain/models.py`, importing `HarnessSeconds`,
`DEFAULT_HARNESS_TIMEOUT` and `RunConfig` from the sibling `run_config.py` (card 1.2). `domain/published.py`
re-exports the nine record classes with `import X as X`; `contract/__init__.py` imports them from `published` and lists
them in `__all__`. Nothing else uses them yet.

**Tech Stack:** Python 3.13, pydantic v2, pytest, ruff, `xarch`.

**Spec:** `docs/superpowers/specs/1-3-runstore-its-own-990a74c7.md` (prepended above, verbatim).

## Global Constraints

- R-CYCLE: no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports `unlit.modules.runs`, directly or through `runs`' contract.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on); none mentions `runs`, `am`, a copy, a twin or history, and none speaks of what resume does with a field beyond what the store promises.
- Tests run real code; nothing is added to `tests/fakes/`; tests are written first.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, anything in `unlit/modules/runs/`, `unlit/kernel/logic/`, or `unlit/modules/runstore/domain/run_config.py`.
- Only these five files change: `unlit/modules/runstore/domain/run_tree.py` (new), `unlit/modules/runstore/domain/published.py`, `unlit/modules/runstore/contract/__init__.py`, `tests/modules/runstore/domain/test_run_tree.py` (new), `tests/modules/runstore/contract/test_run_records.py` (new).
- At most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). The code below comes to 288 (106 + 132 + 13 + 18 + 19): do not add lines, docstrings or tests beyond it.
- `tests/modules/runstore/domain/test_run_tree.py` must not import `unlit.modules.runstore.contract` (`xarch check --strict` refuses it); only `test_run_records.py` imports the contract.
- `contract/__init__.py` imports the nine only from `unlit.modules.runstore.domain.published`, never from `run_tree` or `run_config`.
- No `getattr(module, name)` on a module in a test: `xarch check --strict` counts it as a dynamic import and fails. The re-export tests name every class as a plain attribute (`published.Attempt`), as written below.
- The three gates green at the end: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. In the steps below run only the named test files, never the whole suite or a whole folder: the run's verify step runs the pytest gate.
- Line length is 140 (`ruff.toml`).
- Stop and report, do not work around, if: `xarch check --strict` reports `no-twins` or `no-duplicates` for `run_tree.py` against `runs/domain/models.py`; `dead-code` reports a new name as unreached after Task 2; the contract's `uses.never: published` or `imports.may` refuses the new import; an existing test turns red; the change passes 300 lines; a gate needs a sixth file.

## Review Focus

1. **An unknown key inside the stored config.** A `Run` payload whose `config` carries a key `RunConfig` does not know is refused at `("config", "surplus")`, not dropped. Pinned by the `config` row of `test_an_unknown_key_is_refused` (the `"config"` entry of `_TRAIL`) in Task 1.
2. **A run's dump keys out of order.** A store that compares dumps expects `Run`'s keys in the spec's field order; a field moved inside the class turns a test red. Pinned by the last assert of `test_a_run_without_a_milestone_loads_none` in Task 1.
3. **A status or count of the wrong type.** A phase `status` of `3` is refused by the literal (the legacy-spelling validator passes it through unchanged), and an `Attempt.n` of `True` is refused by the strict int. Pinned by the `phase-not-a-string` row of `test_a_status_outside_the_seven_is_refused` and the `attempt-number-as-bool` row of `test_a_value_out_of_bounds_is_refused` in Task 1.
4. **An empty name deep in the tree.** An empty `PhaseRun.name` is refused at its own location (`(..., "phases", 0, "name")`), not stored. Pinned by the `empty-phase-name` row of `test_a_value_out_of_bounds_is_refused` in Task 1.
5. **A timestamp with a non-UTC offset.** A phase `ended_at` written with `+02:00` round-trips equal and keeps its offset. Pinned by `test_a_full_run_round_trips` in Task 1 (`_PHASE["ended_at"]`).

---

## File Structure

| File | Responsibility |
|---|---|
| `unlit/modules/runstore/domain/run_tree.py` (new, 106 lines) | The three status/kind aliases and the six run tree models, with the store's docstrings. |
| `tests/modules/runstore/domain/test_run_tree.py` (new, 132 lines after Task 2) | Unit tests of `run_tree.py` (T1-T7, Task 1), plus the `published` re-export test (T8a, Task 2). |
| `unlit/modules/runstore/domain/published.py` (+11 -2) | Re-exports the nine record classes; its docstring names the run tree and its config. |
| `unlit/modules/runstore/contract/__init__.py` (+18) | Imports the nine from `published`, lists them in `__all__`. |
| `tests/modules/runstore/contract/test_run_records.py` (new, 19 lines) | Contract test: the nine are the contract's names and the same objects as `published`'s (T8b). |

The code in every step below was run once before this plan was written: the 49 new tests pass, `uv run ruff check` and
`uv run xarch check --strict` are clean, and the diff is 288 lines.

---

### Task 1: The run tree records in `runstore/domain/run_tree.py`

**Files:**
- Create: `unlit/modules/runstore/domain/run_tree.py`
- Test: `tests/modules/runstore/domain/test_run_tree.py` (new)

**Interfaces:**
- Consumes (from card 1.2, already on this branch, `unlit/modules/runstore/domain/run_config.py`):
  `HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]`, `DEFAULT_HARNESS_TIMEOUT = 1800.0`,
  `class RunConfig(_Model)` (extra forbidden, every key defaulted, `RunConfig() == RunConfig.model_validate({})`).
  From `unlit/kernel/logic/canceled.py`: `canonical_status(status: Any) -> Any` (maps exactly `"cancelled"` to
  `"canceled"`, returns any other value unchanged).
- Produces (module `unlit.modules.runstore.domain.run_tree`): type aliases `Status`, `PhaseKind`, `AttemptStatus`;
  pydantic models `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`, `Run`, each `extra="forbid"`, not frozen,
  fields in the order of spec 4.2. Task 2 re-exports the six models.

How the tests read: `_RUN` is one full run payload (one story, subtask, phase and attempt, every optional key set).
`_TRAIL` maps a level name to where that level sits in a run, exactly as pydantic's error `loc` spells it.
`_run_payload(at, **changes)` deep-copies `_RUN` and sets `changes` at level `at`; `_node(tree, at)` walks to that level in
a payload dict, a dump dict or a `Run` model. `_refused_at(payload)` asserts `Run.model_validate(payload)` raises
`ValidationError` and returns the error locations, so each refusal is pinned to the field and level it is about.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runstore/domain/test_run_tree.py` with exactly this content:

```python
"""Unit: the run tree `runstore` stores, read from and dumped to its payloads."""

import json
from datetime import timedelta

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt, Dispatch, Run

_DISPATCH = {"harness": "claude", "model": "sonnet", "role": "planner", "cwd": "/w/ub-7", "prompt_path": "/s/r-7/plan.1/prompt.txt",
             "result_path": "/s/r-7/plan.1/result.json", "timeout": 600.0}
_ATTEMPT = {"n": 2, "dispatch": _DISPATCH, "status": "gate_failed", "exit_code": 1, "duration": 12.5, "stdout_path": "/s/r-7/out.log",
            "prompt_path": "/s/r-7/plan.2/prompt.txt", "result_path": "/s/r-7/plan.2/result.json"}
_PHASE = {"name": "plan", "kind": "agent", "status": "failed", "started_at": "2026-12-27T14:00:00Z",
          "ended_at": "2026-12-27T16:20:00+02:00", "detail": "the gate failed", "attempts": [_ATTEMPT]}
_SUBTASK = {"card_id": "s-7", "branch": "ub/7", "base_branch": "ub/6", "status": "started", "worktree_path": "/w/ub-7", "phases": [_PHASE]}
_STORY = {"card_id": "st-7", "title": "the store tree", "level": 1, "status": "started", "tip_branch": "ub/7", "subtasks": [_SUBTASK]}
_RUN = {"id": "r-7", "workflow": "milestone", "repo_dir": "/w/repo", "base_branch": "dev", "branch_prefix": "ub", "status": "started",
        "started_at": "2026-12-27T13:59:15Z", "config": {"max_concurrent_stories": 2, "verify": ["make check"]}, "milestone_id": "m-7",
        "stories": [_STORY]}
"""A run with one story, one subtask, one phase and one attempt, every optional key set."""

_MINIMAL_RUN = {key: _RUN[key] for key in ("id", "workflow", "repo_dir", "base_branch", "branch_prefix")}

_PHASE_AT = ("stories", 0, "subtasks", 0, "phases", 0)
_TRAIL = {
    "run": (), "config": ("config",), "story": _PHASE_AT[:2], "subtask": _PHASE_AT[:4], "phase": _PHASE_AT,
    "attempt": (*_PHASE_AT, "attempts", 0), "dispatch": (*_PHASE_AT, "attempts", 0, "dispatch"),
}
"""Where each level of the tree sits in a run, as a validation error locates it."""


def _node(tree, at):
    for step in _TRAIL[at]:
        tree = tree[step] if isinstance(step, int) or isinstance(tree, dict) else getattr(tree, step)
    return tree


def _run_payload(at="run", **changes):
    payload = json.loads(json.dumps(_RUN))
    _node(payload, at).update(changes)
    return payload


def _refused_at(payload):
    with pytest.raises(ValidationError) as refused:
        Run.model_validate(payload)
    return [error["loc"] for error in refused.value.errors()]


@pytest.mark.parametrize("at", list(_TRAIL))
def test_an_unknown_key_is_refused(at):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted") as refused:
        Run.model_validate(_run_payload(at, surplus=1))
    assert [error["loc"] for error in refused.value.errors()] == [(*_TRAIL[at], "surplus")]


@pytest.mark.parametrize("at", ["run", "story", "subtask", "phase"])
def test_the_legacy_cancel_status_reads_canonical(at):
    run = Run.model_validate(_run_payload(at, status="cancelled"))
    assert (_node(run, at).status, _node(json.loads(run.model_dump_json()), at)["status"]) == ("canceled", "canceled")


@pytest.mark.parametrize(
    "at, status",
    [
        pytest.param("run", "bogus", id="run"),
        pytest.param("story", "bogus", id="story"),
        pytest.param("subtask", "bogus", id="subtask"),
        pytest.param("phase", "bogus", id="phase"),
        pytest.param("story", "Canceled", id="story-capitalized"),
        pytest.param("phase", 3, id="phase-not-a-string"),
    ],
)
def test_a_status_outside_the_seven_is_refused(at, status):
    assert _refused_at(_run_payload(at, status=status)) == [(*_TRAIL[at], "status")]


def test_an_attempt_in_flight_has_no_exit_code():
    attempt = Attempt(n=1, dispatch=Dispatch.model_validate(_DISPATCH))
    terminal = (attempt.exit_code, attempt.duration, attempt.prompt_path, attempt.result_path, attempt.stdout_path)
    assert (attempt.status, terminal) == ("started", (None, None, None, None, None))


def test_a_run_without_a_milestone_loads_none():
    run = Run.model_validate(_MINIMAL_RUN)
    dispatch = Dispatch.model_validate({key: value for key, value in _DISPATCH.items() if key != "timeout"})
    assert (run.milestone_id, run.config, run.stories, run.status, run.started_at) == (None, RunConfig(), [], "pending", None)
    assert dispatch.timeout == DEFAULT_HARNESS_TIMEOUT == 1800.0
    assert " ".join(run.model_dump()) == "id workflow repo_dir base_branch branch_prefix status started_at config milestone_id stories"


@pytest.mark.parametrize(
    "at, key, value",
    [
        pytest.param("attempt", "n", 0, id="attempt-zero"),
        pytest.param("attempt", "n", "1", id="attempt-number-as-text"),
        pytest.param("attempt", "n", True, id="attempt-number-as-bool"),
        pytest.param("attempt", "duration", -1.0, id="negative-duration"),
        pytest.param("attempt", "duration", float("inf"), id="infinite-duration"),
        pytest.param("attempt", "status", "done", id="unknown-attempt-status"),
        pytest.param("dispatch", "timeout", 0, id="zero-timeout"),
        pytest.param("phase", "kind", "manual", id="unknown-phase-kind"),
        pytest.param("phase", "name", "", id="empty-phase-name"),
        pytest.param("story", "level", -1, id="negative-level"),
        pytest.param("run", "id", "", id="empty-run-id"),
    ],
)
def test_a_value_out_of_bounds_is_refused(at, key, value):
    assert _refused_at(_run_payload(at, **{key: value})) == [(*_TRAIL[at], key)]


def test_a_full_run_round_trips():
    run = Run.model_validate(_run_payload())
    assert (Run.model_validate(run.model_dump(mode="json")), Run.model_validate_json(run.model_dump_json())) == (run, run)
    assert (run.stories[0].subtasks[0].phases[0].ended_at.utcoffset(), run.config.verify) == (timedelta(hours=2), ["make check"])
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_run_tree.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.run_tree'`.

- [ ] **Step 3: Write the module**

Create `unlit/modules/runstore/domain/run_tree.py` with exactly this content:

```python
from datetime import datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field

from unlit.kernel.logic.canceled import canonical_status
from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, HarnessSeconds, RunConfig

Status = Annotated[Literal["pending", "started", "done", "failed", "escalated", "stopped", "canceled"], BeforeValidator(canonical_status)]
"""Where a stored run, story, subtask or phase is in its life: one of the seven; the legacy spelling `cancelled` is read as
`canceled`."""

PhaseKind = Literal["agent", "deterministic"]
"""A stored phase either dispatched a harness or ran a registered function."""

AttemptStatus = Literal["started", "ok", "schema_invalid", "gate_failed", "harness_error"]
"""A stored attempt is `started` until it ends, then one of the four recorded outcomes."""


class _Model(BaseModel):
    """Shared config of the stored run tree records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class Dispatch(_Model):
    """Everything a stored attempt launched its harness process with: three non-empty names, three paths and a timeout."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)
    role: str = Field(min_length=1)
    cwd: Path
    prompt_path: Path
    result_path: Path
    timeout: HarnessSeconds = DEFAULT_HARNESS_TIMEOUT
    """Wall-clock seconds the harness gets before it is killed, finite and positive. A payload without this key loads with
    `DEFAULT_HARNESS_TIMEOUT`."""


class Attempt(_Model):
    """One dispatch of one phase as stored, numbered from 1 within its phase; an attempt in flight is `started`, with no
    exit code and no duration."""

    n: int = Field(gt=0, strict=True)
    dispatch: Dispatch
    status: AttemptStatus = "started"
    exit_code: int | None = None
    duration: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    prompt_path: Path | None = None
    result_path: Path | None = None
    stdout_path: Path | None = None


class PhaseRun(_Model):
    """One phase of one stored subtask, with every attempt made at it, in order."""

    name: str = Field(min_length=1)
    kind: PhaseKind
    status: Status = "pending"
    started_at: datetime | None = None
    ended_at: datetime | None = None
    detail: str | None = None
    """Why a `failed` phase failed. Empty for every other status."""

    attempts: list[Attempt] = Field(default_factory=list)


class SubtaskRun(_Model):
    """One stored subtask card: its branch, the branch it is based on, its worktree once there is one, and its phases."""

    card_id: str = Field(min_length=1)
    branch: str = Field(min_length=1)
    base_branch: str = Field(min_length=1)
    status: Status = "pending"
    worktree_path: Path | None = None
    phases: list[PhaseRun] = Field(default_factory=list)


class StoryRun(_Model):
    """One stored story card, at a level of 0 or more, with its subtasks in the order they run, stacked on each other."""

    card_id: str = Field(min_length=1)
    title: str
    level: int = Field(ge=0)
    status: Status = "pending"
    tip_branch: str | None = None
    subtasks: list[SubtaskRun] = Field(default_factory=list)


class Run(_Model):
    """The root of a stored run tree: one invocation of one workflow."""

    id: str = Field(min_length=1)
    workflow: str = Field(min_length=1)
    repo_dir: Path
    base_branch: str = Field(min_length=1)
    branch_prefix: str = Field(min_length=1)
    status: Status = "pending"
    started_at: datetime | None = None
    config: RunConfig = Field(default_factory=RunConfig)
    milestone_id: str | None = None
    """The full id of the milestone card a stored `milestone` run drives; `None` for a task run. A payload without this key
    loads with `None`."""

    stories: list[StoryRun] = Field(default_factory=list)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_run_tree.py`
Expected: `31 passed` (7 + 4 + 6 + 1 + 1 + 11 + 1).

- [ ] **Step 5: Lint and check R-CYCLE**

Run: `uv run ruff check unlit/modules/runstore/domain/run_tree.py tests/modules/runstore/domain/test_run_tree.py`
Expected: `All checks passed!`

Run: `grep -n "unlit.modules.runs\b\|unlit\.modules\.runs\." unlit/modules/runstore/domain/run_tree.py tests/modules/runstore/domain/test_run_tree.py`
Expected: no output.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/domain/run_tree.py tests/modules/runstore/domain/test_run_tree.py
git commit -m "feat(runstore): the stored run tree records"
```

---

### Task 2: `published.py` and the contract publish the nine records

**Files:**
- Modify: `unlit/modules/runstore/domain/published.py:1-2` (module docstring) and `:12-13` (imports)
- Modify: `unlit/modules/runstore/contract/__init__.py:116-128` (the `published` import) and `:252-253` (end of `__all__`)
- Modify: `tests/modules/runstore/domain/test_run_tree.py` (one import line, one test appended)
- Create: `tests/modules/runstore/contract/test_run_records.py`

**Interfaces:**
- Consumes: from Task 1, `unlit.modules.runstore.domain.run_tree.{Attempt, Dispatch, PhaseRun, Run, StoryRun, SubtaskRun}`;
  from card 1.2, `unlit.modules.runstore.domain.run_config.{CheckConfig, HarnessAssignment, RunConfig}`.
- Produces: `unlit.modules.runstore.domain.published.X` and `unlit.modules.runstore.contract.X` for each X of `Attempt`,
  `CheckConfig`, `Dispatch`, `HarnessAssignment`, `PhaseRun`, `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`, the same
  objects as in `run_tree`/`run_config`; each name in `unlit.modules.runstore.contract.__all__`. The next card
  (`store-repoint`) imports them from the contract.

- [ ] **Step 1: Write the failing domain test (T8a)**

In `tests/modules/runstore/domain/test_run_tree.py`, replace the line

```python
from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, RunConfig
```

with

```python
from unlit.modules.runstore.domain import published, run_config, run_tree
from unlit.modules.runstore.domain.run_config import DEFAULT_HARNESS_TIMEOUT, RunConfig
```

and append at the end of the file (two blank lines before it):

```python
@pytest.mark.parametrize(
    "ours, source",
    [
        (published.Attempt, run_tree.Attempt), (published.CheckConfig, run_config.CheckConfig), (published.Dispatch, run_tree.Dispatch),
        (published.HarnessAssignment, run_config.HarnessAssignment), (published.PhaseRun, run_tree.PhaseRun), (published.Run, run_tree.Run),
        (published.RunConfig, run_config.RunConfig), (published.StoryRun, run_tree.StoryRun), (published.SubtaskRun, run_tree.SubtaskRun),
    ],
    ids=lambda record: record.__name__,
)
def test_the_domain_publishes_the_nine_records(ours, source):
    assert ours is source
```

- [ ] **Step 2: Write the failing contract test (T8b)**

Create `tests/modules/runstore/contract/test_run_records.py` with exactly this content:

```python
"""Contract: the run tree and its config, as `runstore` hands them out."""

import pytest

from unlit.modules.runstore import contract
from unlit.modules.runstore.domain import published


@pytest.mark.parametrize(
    "listed, own",
    [
        (contract.Attempt, published.Attempt), (contract.CheckConfig, published.CheckConfig), (contract.Dispatch, published.Dispatch),
        (contract.HarnessAssignment, published.HarnessAssignment), (contract.PhaseRun, published.PhaseRun), (contract.Run, published.Run),
        (contract.RunConfig, published.RunConfig), (contract.StoryRun, published.StoryRun), (contract.SubtaskRun, published.SubtaskRun),
    ],
    ids=lambda record: record.__name__,
)
def test_the_contract_publishes_the_nine_records(listed, own):
    assert (listed is own, listed.__name__ in contract.__all__) == (True, True)
```

- [ ] **Step 3: Run both tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_run_tree.py tests/modules/runstore/contract/test_run_records.py`
Expected: two collection errors, `AttributeError: module 'unlit.modules.runstore.domain.published' has no attribute 'Attempt'`
and `AttributeError: module 'unlit.modules.runstore.contract' has no attribute 'Attempt'` (the parametrize lists read the
attributes when the module is collected).

- [ ] **Step 4: Re-export the nine from `published.py`**

In `unlit/modules/runstore/domain/published.py`, replace the module docstring (lines 1-2)

```python
"""The values the module hands out as they are: the records a run's journal writes, the answer to a control request,
the cost of a step, and the error a bound store raises when its lease is lost."""
```

with

```python
"""The values the module hands out as they are: the records a run's journal writes, the stored run tree and its config,
the answer to a control request, the cost of a step, and the error a bound store raises when its lease is lost."""
```

and replace the two lines

```python
from unlit.modules.runstore.domain.errors import LeaseLostError as LeaseLostError
from unlit.modules.runstore.domain.lease_row import ControlRow
```

with

```python
from unlit.modules.runstore.domain.errors import LeaseLostError as LeaseLostError
from unlit.modules.runstore.domain.lease_row import ControlRow
from unlit.modules.runstore.domain.run_config import CheckConfig as CheckConfig
from unlit.modules.runstore.domain.run_config import HarnessAssignment as HarnessAssignment
from unlit.modules.runstore.domain.run_config import RunConfig as RunConfig
from unlit.modules.runstore.domain.run_tree import Attempt as Attempt
from unlit.modules.runstore.domain.run_tree import Dispatch as Dispatch
from unlit.modules.runstore.domain.run_tree import PhaseRun as PhaseRun
from unlit.modules.runstore.domain.run_tree import Run as Run
from unlit.modules.runstore.domain.run_tree import StoryRun as StoryRun
from unlit.modules.runstore.domain.run_tree import SubtaskRun as SubtaskRun
```

- [ ] **Step 5: List the nine in the contract**

In `unlit/modules/runstore/contract/__init__.py`, replace the `published` import block

```python
from unlit.modules.runstore.domain.published import (
    CheckpointEntry,
    ClaimEntry,
    ControlRecord,
    FloorEntry,
    HolderEntry,
    LeaseLostError,
    PhaseEntry,
    QueuedEntry,
    SavedEntry,
    StepCostEntry,
    SubtaskEntry,
)
```

with

```python
from unlit.modules.runstore.domain.published import (
    Attempt,
    CheckConfig,
    CheckpointEntry,
    ClaimEntry,
    ControlRecord,
    Dispatch,
    FloorEntry,
    HarnessAssignment,
    HolderEntry,
    LeaseLostError,
    PhaseEntry,
    PhaseRun,
    QueuedEntry,
    Run,
    RunConfig,
    SavedEntry,
    StepCostEntry,
    StoryRun,
    SubtaskEntry,
    SubtaskRun,
)
```

and replace the end of `__all__`

```python
    "ShowStepCostsResult",
    "StepCostEntry",
]
```

with

```python
    "ShowStepCostsResult",
    "StepCostEntry",
    "Attempt",
    "CheckConfig",
    "Dispatch",
    "HarnessAssignment",
    "PhaseRun",
    "Run",
    "RunConfig",
    "StoryRun",
    "SubtaskRun",
]
```

- [ ] **Step 6: Run the card's tests and the existing tests of the edited modules**

Run: `timeout 300 uv run pytest -q tests/modules/runstore/domain/test_run_tree.py tests/modules/runstore/contract/test_run_records.py tests/modules/runstore/contract/test_lease_lost.py tests/modules/runstore/domain/test_published.py tests/modules/runstore/domain/test_run_config.py`
Expected: all pass, none failed (40 + 9 new, plus the existing tests of those three files).

- [ ] **Step 7: Lint, architecture check, size**

Run: `uv run ruff check unlit/modules/runstore tests/modules/runstore`
Expected: `All checks passed!`

Run: `timeout 600 uv run xarch check --strict`
Expected: `OK: no violations` and no `strict:` section. If it reports `no-twins`, `no-duplicates`, `dead-code` for a new
name, a `dynamic:` finding, or refuses the new import in `contract/__init__.py`, stop and report it (see Global
Constraints); do not edit the profile or move code to escape it.

Run: `git diff -M --numstat HEAD~1 -- unlit tests; git diff -M --numstat -- unlit tests; git status --short`
Expected: Task 1's commit shows `106 0` for `run_tree.py` and `118 0` for `test_run_tree.py`; the working tree shows
`14 0` for `test_run_tree.py`, `11 2` for `published.py`, `18 0` for `contract/__init__.py`, and `git status` lists the
new `test_run_records.py` (19 lines, untracked until added). Total 288, at most 300; no other file appears.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runstore/domain/published.py unlit/modules/runstore/contract/__init__.py tests/modules/runstore/domain/test_run_tree.py tests/modules/runstore/contract/test_run_records.py
git commit -m "feat(runstore): the contract publishes the run tree and its config records"
```

---

## Self-review against the spec

- 1 Goal, 4.1, 4.2: Task 1 Step 3 declares the three aliases and six models, fields in the spec's order, `_Model`
  private and local, `HarnessSeconds`/`DEFAULT_HARNESS_TIMEOUT`/`RunConfig` imported from `run_config`; no `Launcher`,
  `BoardStatus`, `HarnessAssignment` or `CheckConfig` declared. `Status` is written on one line (same type as the spec's
  table) to stay within the size limit.
- 4.3.1 → T1 `test_an_unknown_key_is_refused` (the six levels and `config`). 4.3.2 → T2. 4.3.3 → T3 and the
  `unknown-attempt-status`/`unknown-phase-kind` rows of T6. 4.3.4 → T4. 4.3.5 → T5 (milestone, config, Dispatch
  timeout). 4.3.6 → T6. 4.3.7 → T7.
- 4.4 → Task 2 Steps 4-5; T8a in `test_run_tree.py`, T8b in `test_run_records.py`, each parametrized over the nine
  (ids are the class names). `as` re-export form and the docstring change in Step 4; alphabetical `published` import and
  one appended `__all__` group in Step 5.
- 4.5 → docstrings in Step 3 say what the store holds; none names `runs`, `am`, a copy, a twin or history, and
  `Run.milestone_id` no longer speaks of resume.
- 5 payload rule → own ids (`r-7`, `s-7`, `st-7`, `ub/7`), own shape (one `_RUN` tree edited by `_run_payload`); no
  four statements of `tests/modules/runs/domain/test_models.py` repeated. To stay under 300 lines only
  parametrize rows were left out (a `subtask` `"cancel"` row of T3; empty-role, empty-branch and nan-timeout rows of
  T6); every behavior of 4.3 still has a row, and T1-T5, T8a and T8b are whole.
- 6 error paths → every refusal asserted as `ValidationError` at its exact location; `status: 3` row in T3.
- 7 stop conditions → Global Constraints and Task 2 Step 7.
- Size: 106 + 132 + 13 + 18 + 19 = 288 changed lines, under 300.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 76d2822a -->
