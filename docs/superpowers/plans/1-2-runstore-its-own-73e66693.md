# 1.2 runstore: its own run config records — design spec

Card `73e66693` (story `0b17941c`, plan key `bootstrap-untangle/store-config`), blocked by `8119f6fc` (1.1, the
step-order rules in `unlit/kernel/logic/step_order.py`, on this branch as `11cef5a8`).

Parent spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below. Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>` (commit `c9aa55b4`). Line numbers below are of that commit.
Where the card and PLAN differ, the card is right.

## 1. Goal

`runstore` states, in its own `domain/`, the run config records it validates and dumps: `Launcher`, `HarnessSeconds`,
`DEFAULT_HARNESS_TIMEOUT`, `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `DEFAULT_MAX_CONCURRENT`, `HarnessAssignment`, `CheckConfig`
and `RunConfig`. They behave exactly as the classes of the same names in `unlit/modules/runs/domain/models.py` (lines
45-205 there): same fields, types, constraints, defaults, `extra`/`frozen` settings and class names, so a
`ValidationError` reads the same and a dump is the same JSON.

This is the first half of BU 5.1 (`git show …design.md`, lines 263-268). Nothing imports the new file yet but its
test; the next cards build on it.

## 2. Inherited constraints

- **R-CYCLE** (BU line 44): no file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports
  `unlit.modules.runs`. Neither new file imports it, directly or through `runs`' contract.
- **R-TWINS** (BU line 45): the two rules both record sets need exist once. `RunConfig`'s before-validator and wrap
  serializer each call, in one line, `step_order_restored` and `config_dump` of `unlit/kernel/logic/step_order.py`. A
  copy of their bodies is refused by the guard `no-duplicates` (`architecture/unlit/unlit.yaml:376`,
  `min_statements: 4`).
- **D1** (BU lines 136-177): two record sets, by the owner's decision. The twin is deliberate. The test that holds the
  two sets together (BU 5.3, D1 "Consequences", line 170) belongs to a later card, not this one.
- **BU 5.1** (lines 263-268): fields, constraints, defaults and class names are those of `runs/domain/models.py`;
  docstrings say what the store holds.
- **BU 8** (lines 426-443): no observable contract changes. This card adds code nothing calls, so nothing a user sees
  can change.
- **PLAN "Rules that bind every task"** (lines 66-78) and `CLAUDE.md`: new tests written first; no `#` comments in
  `unlit/` or `tests/` (tool directives stay); docstrings state the contract only (what a caller can rely on, never
  history, implementation or a comparison with `runs` or `am`); tests run real code, nothing added to `tests/fakes/`;
  `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` are not
  touched; temporary files only through `tempfile`/`tmp_path` (this card needs none); the three gates green on this
  card alone:
  - `uv run pytest -q -n 4`
  - `uv run ruff check`
  - `uv run xarch check --strict`
- **Size**: at most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). Estimate: about 110 + 90.

## 3. Placement (checked with `uv run xarch where`)

| File | Part / tier | May import |
|---|---|---|
| `unlit/modules/runstore/domain/run_config.py` (new) | `domain/` of `runstore`; library `pydantic` allowed; no clock, no I/O | its own `domain/`, `kernel/`, `kernel/logic/` |
| `tests/modules/runstore/domain/test_run_config.py` (new) | unit tier, mirrors `domain/` of `runstore`; may not import fakes | the same, plus test code from `tests/modules/runstore/` only |

No existing file changes. `tests/modules/runstore/domain/__init__.py` already exists.

## 4. Observable behavior of `unlit.modules.runstore.domain.run_config`

### 4.1 Names and values

| Name | Kind | Value |
|---|---|---|
| `Launcher` | type alias | `Literal["direct", "bwrap", "unshare", "container"]` |
| `HarnessSeconds` | type alias | `Annotated[float, Field(gt=0, allow_inf_nan=False)]` |
| `DEFAULT_HARNESS_TIMEOUT` | constant | `1800.0` |
| `DEFAULT_MAX_LIMIT_WAIT_HOURS` | constant | `5.0` |
| `DEFAULT_MAX_CONCURRENT` | constant | `4` |
| `HarnessAssignment` | pydantic model, `extra="forbid"`, not frozen | `harness: str` (min length 1), `model: str` (min length 1), both required |
| `CheckConfig` | pydantic model, `extra="forbid"`, `frozen=True` | `commands: list[non-empty str]` (at least one, required); `max_fixes: int = 2` (1 to 5); `protected: list[str] = []` |
| `RunConfig` | pydantic model, `extra="forbid"`, not frozen | see 4.2 |

A private base class `_Model` with `ConfigDict(extra="forbid")` may be declared in the file for `HarnessAssignment` and
`RunConfig`, as the source does; it is not part of the module's names. `BoardStatus`, `Status`, `Dispatch` and the run
tree are **not** declared here.

### 4.2 `RunConfig` fields

| Field | Type | Default | Constraint |
|---|---|---|---|
| `max_concurrent_stories` | `int` | `DEFAULT_MAX_CONCURRENT` (4) | `> 0` |
| `dry_run` | `bool` | `False` | |
| `launcher` | `Launcher` | `"direct"` | one of the four |
| `harness_map` | `dict[str, HarnessAssignment]` | `{}` | |
| `story_id` | `str \| None` | `None` | |
| `verify` | `list[str]` | `[]` | kept verbatim, in order |
| `allow_no_verification` | `bool` | `False` | |
| `isolation_warning` | `str \| None` | `None` | |
| `harness_timeout` | `HarnessSeconds \| None` | `None` | finite, `> 0` |
| `harness_timeouts` | `dict[non-empty str, HarnessSeconds]` | `{}` | keys min length 1 |
| `max_limit_wait_hours` | `float` | `DEFAULT_MAX_LIMIT_WAIT_HOURS` (5.0) | finite, `>= 0` |
| `check` | `CheckConfig \| None` | `None` | |
| `task_edits` | `dict[str, Any] \| None` | `None` | any JSON object; a non-object is refused |

### 4.3 Behavior a caller relies on

1. **Unknown key refused.** A payload with a key that is not a field raises `pydantic.ValidationError`, at the top of
   `RunConfig`, inside a `harness_map` entry (`HarnessAssignment`) and inside `check` (`CheckConfig`).
2. **Missing key loads its default.** `RunConfig.model_validate({})` succeeds; every field equals its default in 4.2.
   A payload that holds every key but one loads that one with its default.
3. **Absent `check` and `task_edits` are absent from the dump.** When `check is None`, no dump has a `check` key; when
   `task_edits is None`, no dump has a `task_edits` key. This holds for `model_dump()`, `model_dump(mode="json")` and
   `model_dump_json()`. A payload with `"check": null` or `"task_edits": null` loads as `None`. `RunConfig().model_dump(mode="json")`
   is exactly the eleven other fields with their defaults.
4. **The step order survives a store that sorts keys.** When `task_edits["step"]` is a dict of two tables or more,
   every dump also carries `task_step_order`, the table names in their order. A dump passed through
   `json.dumps(..., sort_keys=True)` and loaded with `RunConfig.model_validate_json` gives a config equal to the
   original, whose `task_edits["step"]` iterates in the original order. With fewer than two step tables, no
   `task_step_order` key is dumped.
5. **A wrong `task_step_order` is refused.** `RunConfig.model_validate` raises `ValidationError` whose message contains
   `task_step_order must name exactly the tables of task_edits.step` when `task_step_order` misses a table name, names
   one too many, comes with no `task_edits`, or is not a list.
6. **Value bounds** match the source: `max_concurrent_stories=0`, an unknown `launcher`, a non-finite or non-positive
   `harness_timeout`, an empty `harness_timeouts` key, a negative `max_limit_wait_hours`, `CheckConfig` with
   `commands=[]` or `max_fixes` outside 1..5 are each refused with `ValidationError`. Assigning a field of a
   `CheckConfig` raises `ValidationError` (frozen).
7. **Round trip.** For a config built with every field set, `RunConfig.model_validate(c.model_dump(mode="json")) == c`
   and `RunConfig.model_validate_json(c.model_dump_json()) == c`.

### 4.4 Docstrings

Each public name carries a docstring that says what the store holds and what a caller can rely on (for example: "The
knobs a run was started with, as the store keeps them; a payload without any one key loads with that key's default").
The field docstrings of `story_id`, `verify`, `allow_no_verification`, `isolation_warning`, `harness_timeout`,
`harness_timeouts`, `max_limit_wait_hours`, `check` and `task_edits` state the same contract as the source, worded for
the store. No docstring mentions `runs`, `am`, a copy, a twin or history.

## 5. Tests

All in `tests/modules/runstore/domain/test_run_config.py`, **unit tier**: each builds a record or calls its
`model_validate`/`model_dump` and asks it, with no port, no I/O, no clock and no fake (BU 10, line 471; `xarch where`
tier litmus). Shape follows `tests/modules/runstore/domain/test_run_summary.py`: plain pytest, `pytest.mark.parametrize`
with `pytest.param(..., id=...)`, module-level payload constants, imports only from
`unlit.modules.runstore.domain.run_config`, `pydantic`, `json`, `pytest`. Written first; they fail with
`ModuleNotFoundError` until the module exists.

| # | Test | Proves (4.3) |
|---|---|---|
| T1 | `test_an_unknown_key_is_refused`, parametrized: top-level `RunConfig`, inside a `harness_map` entry, inside `check` | 1 |
| T2 | `test_an_empty_payload_loads_every_default`: `RunConfig.model_validate({})` equals a constant of every default, and the three `DEFAULT_*` constants have their values | 2 |
| T3 | `test_a_payload_without_a_key_loads_its_default`, parametrized over each `RunConfig` field: a full payload minus that key loads the default | 2 |
| T4 | `test_a_config_without_a_checker_or_a_flow_dumps_without_those_keys`: neither key in `model_dump()`, `model_dump(mode="json")`, `json.loads(model_dump_json())`; `{"check": None, "task_edits": None}` loads both as `None` | 3 |
| T5 | `test_the_step_order_survives_a_dump_whose_keys_were_sorted`: a flow with four step tables out of name order; dump, `json.dumps(sort_keys=True)`, `model_validate_json`; equal config, step order kept, `task_step_order` in the dump | 4 |
| T6 | `test_a_flow_with_fewer_than_two_step_tables_dumps_no_order`, parametrized: no `step`, one step table | 4 |
| T7 | `test_a_wrong_step_order_is_refused`, parametrized: missing name, extra name, no `task_edits`, not a list; `match=` the refusal message | 5 |
| T8 | `test_a_value_out_of_bounds_is_refused`, parametrized over the cases of 4.3.6 | 6 |
| T9 | `test_a_check_config_is_frozen` | 6 |
| T10 | `test_a_full_config_round_trips`, through `mode="json"` and through `model_dump_json` | 7 |

T1, T2/T3, T4, T5 and T7 are the five the card names; T6, T8-T10 pin the remaining behavior of 4.3 in a few lines each.
If the file nears the size limit, T8-T10 are trimmed first, never T1-T7.

The fixture data of T5-T7 must not repeat four or more statements of `tests/modules/runs/domain/test_models.py`
verbatim (guard `no-duplicates` may read tests): use other table names (for example `"omega"`, `"beta"`, `"fmt"`,
`"pack"`) and build the payloads in this file's own shape.

## 6. Error paths

- Every refusal is a `pydantic.ValidationError`; `step_order_restored` raises `ValueError`, which pydantic wraps.
- No new error class. No error is caught or translated in this module.

## 7. Stop conditions

Stop and report, do not work around, when:

- `uv run xarch check --strict` reports `no-twins` or `no-duplicates` for the new file against
  `runs/domain/models.py` (the card says it was tried and accepted; a finding means the card's premise is wrong);
- `dead-code` reports the new file as unreached (it is reached by its unit test);
- the change passes 300 changed lines;
- a gate needs a file outside the two named here.

## 8. Out of scope

- The run tree (`Status`, `PhaseKind`, `AttemptStatus`, `Dispatch`, `Attempt`, `PhaseRun`, `SubtaskRun`, `StoryRun`,
  `Run`): card `store-tree` (PLAN lines 113-122).
- Re-exporting the records from `runstore/domain/published.py` and `runstore/contract/__init__.py`: `store-tree`.
- Repointing any `runstore` adapter, moving `run_replay.py`, editing any existing test: `store-repoint` (PLAN lines
  124-140).
- The schema test and round-trip test holding the two sets together (BU 5.3): a later card.
- `BoardStatus`: the store does not use it.
- Any change to `unlit/modules/runs/` or `unlit/kernel/logic/step_order.py`.

---

# 1.2 runstore: its own run config records — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `runstore` declares, in `unlit/modules/runstore/domain/run_config.py`, the run config records it stores (`Launcher`, `HarnessSeconds`, the three `DEFAULT_*` constants, `HarnessAssignment`, `CheckConfig`, `RunConfig`), behaving exactly as the records of the same names in `unlit/modules/runs/domain/models.py`.

**Architecture:** One new pydantic file in `runstore`'s `domain/` part, which may import only its own `domain/`, `kernel/` and `kernel/logic/`. `RunConfig`'s before-validator and wrap serializer each call one function of `unlit/kernel/logic/step_order.py` (`step_order_restored`, `config_dump`), so the step-order rules are not copied. One new unit-tier test file. No existing file changes.

**Tech Stack:** Python 3.13, pydantic v2, pytest (with `pytest-xdist` in the gate), ruff, `xarch`.

**Spec:** `docs/superpowers/specs/1-2-runstore-its-own-73e66693.md` (copied in full above this plan).

## Global Constraints

- No file of `unlit/modules/runstore/` or `tests/modules/runstore/` imports `unlit.modules.runs` (R-CYCLE).
- `RunConfig`'s before-validator and wrap serializer each call, in one line, `step_order_restored` and `config_dump` of `unlit/kernel/logic/step_order.py`; never copy their bodies (R-TWINS).
- Fields, types, constraints, defaults, `extra`/`frozen` settings and class names are those of `unlit/modules/runs/domain/models.py` lines 45-205.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay).
- Docstrings state the contract only; no docstring mentions `runs`, `am`, a copy, a twin or history.
- Tests are written first; they run real code; nothing is added to `tests/fakes/`.
- Do not touch `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `unlit/modules/runs/` or `unlit/kernel/logic/step_order.py`.
- Temporary files only through `tempfile`/`tmp_path` (this card needs none).
- At most 300 changed lines (`git diff -M --numstat`, plans and specs not counted). The final files of this plan are 105 + 181 = 286 lines.
- Gates, green on this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Repository step limit: in a step, never run the whole suite or whole folders and never start a long command in the background; run only the one test file. The workflow's verify step runs the full gate.
- Stop and report (do not work around) when `xarch check --strict` reports `no-twins`, `no-duplicates` or `dead-code` for the new files, when the change passes 300 lines, or when a gate needs a file outside the two named here. (The drafts below were run once while planning: `xarch check --strict` printed `OK: no violations`.)

## Review Focus

1. **A value exactly on a bound** (`max_fixes` 1 and 5, `max_limit_wait_hours` 0, `max_concurrent_stories` 1) must load, not be refused by an off-by-one `gt`/`ge`. Pinned by `test_a_value_on_a_bound_is_accepted` (Task 2).
2. **Reloading a Python-mode dump** (`model_dump()`, not JSON) of a config whose flow has two step tables or more carries `task_step_order`; with `extra="forbid"` it must still load back equal, not be refused as an unknown key. Pinned by the third element of `test_a_full_config_round_trips` (Task 2).
3. **Exactly two step tables** is the smallest flow that needs a stored order (`len > 1`); it must dump `task_step_order` and survive a key sort. Pinned by the `two-step-tables` row of `test_the_step_order_survives_a_dump_whose_keys_were_sorted` (Task 2).
4. **A `task_step_order` with a repeated name and the right length** (`["omega", "omega", "fmt", "pack"]`) must be refused, not silently drop `beta`. Pinned by the `duplicate-name` row of `test_a_wrong_step_order_is_refused` (Task 2).
5. **`verify` with a repeated command** must be kept verbatim and in order, duplicates included, through a round trip. Pinned by the `verify` value of `_EVERY_KEY_SET` and the last assertion of `test_a_full_config_round_trips` (Task 2).

## File Structure

| File | Responsibility |
|---|---|
| `unlit/modules/runstore/domain/run_config.py` (new) | The stored run config records and their constants. Task 1 creates it with `_Model`, `HarnessAssignment`, `CheckConfig`; Task 2 adds the aliases, constants and `RunConfig`. |
| `tests/modules/runstore/domain/test_run_config.py` (new) | Unit tier: builds records, calls `model_validate`/`model_dump`, asks them. Task 1 tests the two sub-records; Task 2 replaces the file with the full table. |

`tests/modules/runstore/domain/__init__.py` already exists. `uv run xarch where unlit/modules/runstore/domain/run_config.py` confirms: part `domain/` of `runstore`, library `pydantic` allowed, tested by `tests/modules/runstore/domain/test_run_config.py` (unit tier).

---

### Task 1: The checker and the harness assignment records

**Files:**
- Create: `unlit/modules/runstore/domain/run_config.py`
- Test: `tests/modules/runstore/domain/test_run_config.py` (create)

**Interfaces:**
- Consumes: nothing from earlier tasks; `pydantic` only.
- Produces (used by Task 2):
  - `class _Model(pydantic.BaseModel)` with `model_config = ConfigDict(extra="forbid")` (private).
  - `class HarnessAssignment(_Model)`: `harness: str` (min length 1), `model: str` (min length 1), both required.
  - `class CheckConfig(pydantic.BaseModel)`: `model_config = ConfigDict(extra="forbid", frozen=True)`; `commands: list[non-empty str]` (min length 1, required); `max_fixes: int = 2` (1..5); `protected: list[str] = []`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runstore/domain/test_run_config.py` with exactly:

```python
import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.run_config import CheckConfig, HarnessAssignment

_ASSIGNMENT = {"harness": "claude", "model": "opus"}

_CHECK = {"commands": ["make check"], "max_fixes": 3, "protected": ["tests/"]}


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(HarnessAssignment, {**_ASSIGNMENT, "effort": "high"}, id="harness-map-entry"),
        pytest.param(CheckConfig, {**_CHECK, "retries": 1}, id="check"),
    ],
)
def test_an_unknown_key_is_refused(model, payload):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        model.model_validate(payload)


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(HarnessAssignment, {"harness": "", "model": "opus"}, id="empty-harness"),
        pytest.param(CheckConfig, {"commands": []}, id="no-commands"),
        pytest.param(CheckConfig, {"commands": [""]}, id="empty-command"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 0}, id="no-fixes"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 6}, id="too-many-fixes"),
    ],
)
def test_a_value_out_of_bounds_is_refused(model, payload):
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_a_check_config_is_frozen():
    check = CheckConfig(commands=["make check"])
    with pytest.raises(ValidationError, match="Instance is frozen"):
        check.max_fixes = 4
    assert (check.max_fixes, check.protected) == (2, [])


def test_a_check_config_round_trips():
    check = CheckConfig.model_validate(_CHECK)
    assert (CheckConfig.model_validate(check.model_dump(mode="json")), CheckConfig.model_validate_json(check.model_dump_json())) == (
        check,
        check,
    )
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/runstore/domain/test_run_config.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runstore.domain.run_config'`.

- [ ] **Step 3: Write the minimal implementation**

Create `unlit/modules/runstore/domain/run_config.py` with exactly:

```python
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field


class _Model(BaseModel):
    """Shared config of the stored run config records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class HarnessAssignment(_Model):
    """One entry of a stored `RunConfig.harness_map`: the harness and the model a role gets, each a non-empty string and
    both required."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class CheckConfig(BaseModel):
    """The checker of a stored run: the commands that check a subtask's work, how many times the fixer may run for one
    subtask, and the paths, relative to the repository, the fixer may not change.

    `commands` holds at least one command, each a non-empty string, kept in order. `max_fixes` is 1 to 5, 2 when not
    given. `protected` is `[]` when not given. An unknown key or a value out of bounds is a validation error, and so is
    assigning a field. What `model_dump(mode="json")` or `model_dump_json()` gives loads back equal.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    commands: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    max_fixes: int = Field(default=2, ge=1, le=5)
    protected: list[str] = Field(default_factory=list)
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/runstore/domain/test_run_config.py`
Expected: `9 passed`.

- [ ] **Step 5: Run the linters**

Run: `uv run ruff check unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: `OK: no violations`. A `no-twins`, `no-duplicates` or `dead-code` finding on the new file is a stop condition: stop and report it, do not reshape the code to dodge it.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py
git commit -m "feat(runstore): the stored checker and harness assignment records"
```

---

### Task 2: The stored `RunConfig`, its aliases and its defaults

**Files:**
- Modify: `unlit/modules/runstore/domain/run_config.py` (replace the whole file)
- Test: `tests/modules/runstore/domain/test_run_config.py` (replace the whole file)

**Interfaces:**
- Consumes: `_Model`, `HarnessAssignment`, `CheckConfig` from Task 1 (unchanged); from `unlit/kernel/logic/step_order.py`: `step_order_restored(data: Any) -> Any` (raises `ValueError` with `task_step_order must name exactly the tables of task_edits.step`) and `config_dump(dumped: dict[str, object], check: object | None, task_edits: dict[str, Any] | None) -> dict[str, object]`.
- Produces (for the later cards `store-tree` and `store-repoint`):
  - `Launcher = Literal["direct", "bwrap", "unshare", "container"]`
  - `HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]`
  - `DEFAULT_HARNESS_TIMEOUT = 1800.0`, `DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0`, `DEFAULT_MAX_CONCURRENT = 4`
  - `class RunConfig(_Model)` with the thirteen fields of spec 4.2, in that order: `max_concurrent_stories`, `dry_run`, `launcher`, `harness_map`, `story_id`, `verify`, `allow_no_verification`, `isolation_warning`, `harness_timeout`, `harness_timeouts`, `max_limit_wait_hours`, `check`, `task_edits`.

- [ ] **Step 1: Write the failing tests**

Replace the whole content of `tests/modules/runstore/domain/test_run_config.py` with exactly the following. The Task 1 tests are kept in substance: the unknown-key rows now go through `RunConfig` (top level, inside a `harness_map` entry, inside `check`), the bound rows of the two sub-records stay in `test_a_value_out_of_bounds_is_refused`, the frozen test is unchanged, and the checker's round trip is covered by `test_a_full_config_round_trips`. The step tables use names (`omega`, `beta`, `fmt`, `pack`) and shapes of this file's own, so no four statements repeat `tests/modules/runs/domain/test_models.py`.

```python
import json

import pytest
from pydantic import ValidationError

from unlit.modules.runstore.domain.run_config import (
    DEFAULT_HARNESS_TIMEOUT,
    DEFAULT_MAX_CONCURRENT,
    DEFAULT_MAX_LIMIT_WAIT_HOURS,
    CheckConfig,
    HarnessAssignment,
    RunConfig,
)

_ASSIGNMENT = {"harness": "claude", "model": "opus"}

_CHECK = {"commands": ["make check"], "max_fixes": 3, "protected": ["tests/"]}

_FLOW = {
    "name": "task",
    "step": {
        "omega": {"after": "plan", "run": ["make", "docs"]},
        "beta": {"after": "plan", "run": ["make", "lint"]},
        "fmt": {"after": "review", "run": ["ruff", "format"]},
        "pack": {"after": "fmt", "run": ["uv", "build"]},
    },
}
"""A flow of four step tables written out of their names' order."""

_TWO_STEPS = {"name": "task", "step": {"pack": {"after": "review", "run": ["uv", "build"]}, "fmt": {"after": "plan", "run": ["true"]}}}

_EVERY_DEFAULT = {
    "max_concurrent_stories": 4, "dry_run": False, "launcher": "direct", "harness_map": {}, "story_id": None, "verify": [],
    "allow_no_verification": False, "isolation_warning": None, "harness_timeout": None, "harness_timeouts": {},
    "max_limit_wait_hours": 5.0, "check": None, "task_edits": None,
}

_EVERY_KEY_SET = {
    "max_concurrent_stories": 2, "dry_run": True, "launcher": "bwrap", "harness_map": {"implement": _ASSIGNMENT}, "story_id": "s-1",
    "verify": ["uv run pytest", "uv run ruff check", "uv run pytest"], "allow_no_verification": True,
    "isolation_warning": "bwrap is missing: running direct", "harness_timeout": 600.0, "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 0.5, "check": _CHECK, "task_edits": _FLOW,
}
"""A payload that sets every key to a value other than its default."""


def _dumps(config):
    return [config.model_dump(), config.model_dump(mode="json"), json.loads(config.model_dump_json())]


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"max_concurrent": 2}, id="top-level"),
        pytest.param({"harness_map": {"implement": {**_ASSIGNMENT, "effort": "high"}}}, id="harness-map-entry"),
        pytest.param({"check": {**_CHECK, "retries": 1}}, id="check"),
    ],
)
def test_an_unknown_key_is_refused(payload):
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        RunConfig.model_validate(payload)


def test_an_empty_payload_loads_every_default():
    config = RunConfig.model_validate({})
    assert {name: getattr(config, name) for name in RunConfig.model_fields} == _EVERY_DEFAULT
    assert list(RunConfig.model_fields) == list(_EVERY_DEFAULT)
    assert (DEFAULT_HARNESS_TIMEOUT, DEFAULT_MAX_LIMIT_WAIT_HOURS, DEFAULT_MAX_CONCURRENT) == (1800.0, 5.0, 4)


@pytest.mark.parametrize("field", list(_EVERY_DEFAULT))
def test_a_payload_without_a_key_loads_its_default(field):
    others = [name for name in _EVERY_DEFAULT if name != field]
    full = RunConfig.model_validate(_EVERY_KEY_SET)
    config = RunConfig.model_validate({name: _EVERY_KEY_SET[name] for name in others})
    assert getattr(config, field) == _EVERY_DEFAULT[field] != getattr(full, field)
    assert [getattr(config, name) for name in others] == [getattr(full, name) for name in others]


def test_a_config_without_a_checker_or_a_flow_dumps_without_those_keys():
    config = RunConfig()
    assert [{"check", "task_edits"} & set(dump) for dump in _dumps(config)] == [set(), set(), set()]
    assert config.model_dump(mode="json") == {key: value for key, value in _EVERY_DEFAULT.items() if key not in ("check", "task_edits")}
    loaded = RunConfig.model_validate({"check": None, "task_edits": None})
    assert (loaded.check, loaded.task_edits, loaded) == (None, None, config)


@pytest.mark.parametrize(
    "edits, order",
    [
        pytest.param(_FLOW, ["omega", "beta", "fmt", "pack"], id="four-step-tables"),
        pytest.param(_TWO_STEPS, ["pack", "fmt"], id="two-step-tables"),
    ],
)
def test_the_step_order_survives_a_dump_whose_keys_were_sorted(edits, order):
    config = RunConfig(task_edits=edits)
    stored = json.dumps(config.model_dump(mode="json"), sort_keys=True)

    loaded = RunConfig.model_validate_json(stored)

    assert list(json.loads(stored)["task_edits"]["step"]) == sorted(order) != order
    assert (loaded, list(loaded.task_edits["step"])) == (config, order)
    assert [dump["task_step_order"] for dump in _dumps(config)] == [order, order, order]


@pytest.mark.parametrize(
    "edits",
    [
        pytest.param({"name": "task", "remove": ["validate_plan"]}, id="no-step-table"),
        pytest.param({"name": "task", "step": {"pack": {"after": "review", "run": ["uv", "build"]}}}, id="one-step-table"),
    ],
)
def test_a_flow_with_fewer_than_two_step_tables_dumps_no_order(edits):
    dumps = _dumps(RunConfig(task_edits=edits))
    assert [("task_step_order" in dump, dump["task_edits"]) for dump in dumps] == [(False, edits)] * 3


@pytest.mark.parametrize(
    "payload",
    [
        pytest.param({"task_step_order": ["omega", "beta", "fmt"], "task_edits": _FLOW}, id="missing-a-name"),
        pytest.param({"task_step_order": ["omega", "beta", "fmt", "pack", "zip"], "task_edits": _FLOW}, id="extra-name"),
        pytest.param({"task_step_order": ["omega", "omega", "fmt", "pack"], "task_edits": _FLOW}, id="duplicate-name"),
        pytest.param({"task_step_order": ["omega"]}, id="no-edits"),
        pytest.param({"task_step_order": "omega", "task_edits": _FLOW}, id="not-a-list"),
    ],
)
def test_a_wrong_step_order_is_refused(payload):
    with pytest.raises(ValidationError, match="task_step_order must name exactly the tables of task_edits.step"):
        RunConfig.model_validate(payload)


@pytest.mark.parametrize(
    "model, payload",
    [
        pytest.param(RunConfig, {"max_concurrent_stories": 0}, id="no-stories"),
        pytest.param(RunConfig, {"launcher": "docker"}, id="unknown-launcher"),
        pytest.param(RunConfig, {"harness_timeout": 0}, id="zero-timeout"),
        pytest.param(RunConfig, {"harness_timeout": float("inf")}, id="infinite-timeout"),
        pytest.param(RunConfig, {"harness_timeouts": {"": 60.0}}, id="empty-phase-name"),
        pytest.param(RunConfig, {"harness_timeouts": {"review": -1.0}}, id="negative-phase-timeout"),
        pytest.param(RunConfig, {"max_limit_wait_hours": -0.5}, id="negative-wait"),
        pytest.param(RunConfig, {"max_limit_wait_hours": float("nan")}, id="nan-wait"),
        pytest.param(RunConfig, {"task_edits": ["not", "an", "object"]}, id="flow-not-an-object"),
        pytest.param(HarnessAssignment, {"harness": "", "model": "opus"}, id="empty-harness"),
        pytest.param(CheckConfig, {"commands": []}, id="no-commands"),
        pytest.param(CheckConfig, {"commands": [""]}, id="empty-command"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 0}, id="no-fixes"),
        pytest.param(CheckConfig, {"commands": ["make check"], "max_fixes": 6}, id="too-many-fixes"),
    ],
)
def test_a_value_out_of_bounds_is_refused(model, payload):
    with pytest.raises(ValidationError):
        model.model_validate(payload)


def test_a_value_on_a_bound_is_accepted():
    config = RunConfig(max_concurrent_stories=1, max_limit_wait_hours=0.0, check={"commands": ["make check"], "max_fixes": 5})
    lowest = CheckConfig(commands=["make check"], max_fixes=1)
    assert (config.max_concurrent_stories, config.max_limit_wait_hours, config.check.max_fixes, lowest.max_fixes) == (1, 0.0, 5, 1)


def test_a_check_config_is_frozen():
    check = CheckConfig(commands=["make check"])
    with pytest.raises(ValidationError, match="Instance is frozen"):
        check.max_fixes = 4
    assert (check.max_fixes, check.protected) == (2, [])


def test_a_full_config_round_trips():
    config = RunConfig.model_validate(_EVERY_KEY_SET)
    assert (
        RunConfig.model_validate(config.model_dump(mode="json")),
        RunConfig.model_validate_json(config.model_dump_json()),
        RunConfig.model_validate(config.model_dump()),
    ) == (config, config, config)
    assert (config.harness_map["implement"], config.check, config.verify) == (
        HarnessAssignment(**_ASSIGNMENT),
        CheckConfig(**_CHECK),
        ["uv run pytest", "uv run ruff check", "uv run pytest"],
    )
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/runstore/domain/test_run_config.py`
Expected: collection error, `ImportError: cannot import name 'DEFAULT_HARNESS_TIMEOUT' from 'unlit.modules.runstore.domain.run_config'`.

- [ ] **Step 3: Write the implementation**

Replace the whole content of `unlit/modules/runstore/domain/run_config.py` with exactly the following. The two methods of `RunConfig` are one line each and call the kernel functions; do not inline their bodies.

```python
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, SerializerFunctionWrapHandler, model_serializer, model_validator

from unlit.kernel.logic.step_order import config_dump, step_order_restored

Launcher = Literal["direct", "bwrap", "unshare", "container"]
"""How a stored run contains a harness process when it runs."""

HarnessSeconds = Annotated[float, Field(gt=0, allow_inf_nan=False)]
"""A stored harness timeout in seconds: finite and positive, nothing more."""

DEFAULT_HARNESS_TIMEOUT = 1800.0
"""The harness timeout in seconds when a stored run sets none."""

DEFAULT_MAX_LIMIT_WAIT_HOURS = 5.0
"""The longest wait for a usage-limit reset, in hours, a stored run config without the key loads with: five hours."""

DEFAULT_MAX_CONCURRENT = 4
"""How many stories run at once, a stored run config without the key loads with."""


class _Model(BaseModel):
    """Shared config of the stored run config records: an unknown key is a validation error, never a silent drop."""

    model_config = ConfigDict(extra="forbid")


class HarnessAssignment(_Model):
    """One entry of a stored `RunConfig.harness_map`: the harness and the model a role gets, each a non-empty string and
    both required."""

    harness: str = Field(min_length=1)
    model: str = Field(min_length=1)


class CheckConfig(BaseModel):
    """The checker of a stored run: the commands that check a subtask's work, how many times the fixer may run for one
    subtask, and the paths, relative to the repository, the fixer may not change.

    `commands` holds at least one command, each a non-empty string, kept in order. `max_fixes` is 1 to 5, 2 when not
    given. `protected` is `[]` when not given. An unknown key or a value out of bounds is a validation error, and so is
    assigning a field. What `model_dump(mode="json")` or `model_dump_json()` gives loads back equal.
    """

    model_config = ConfigDict(extra="forbid", frozen=True)

    commands: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    max_fixes: int = Field(default=2, ge=1, le=5)
    protected: list[str] = Field(default_factory=list)


class RunConfig(_Model):
    """The knobs a run was started with, as the store keeps them so resume reuses them. A payload without any one key
    loads with that key's default; an unknown key is a validation error."""

    max_concurrent_stories: int = Field(default=DEFAULT_MAX_CONCURRENT, gt=0)
    dry_run: bool = False
    launcher: Launcher = "direct"
    harness_map: dict[str, HarnessAssignment] = Field(default_factory=dict)
    story_id: str | None = None
    """The story card the stored run is restricted to; `None` when it is not a story run."""
    verify: list[str] = Field(default_factory=list)
    """The verification suite the run was started with, kept verbatim and in order; `[]` when none. Resume reads it when
    `--verify` is omitted."""
    allow_no_verification: bool = False
    """Whether the run was started opted out of verification. Resume reads it, and a resume's flag can only add it."""
    isolation_warning: str | None = None
    """The warning `--isolation auto` gave when it fell back to `direct`; else `None`. `unlit status` and `unlit resume`
    show it, so a detached run whose envelope is gone still says it is un-isolated."""

    harness_timeout: HarnessSeconds | None = None
    """The run's default harness timeout in seconds, as `--harness-timeout` gave it. `None` means `DEFAULT_HARNESS_TIMEOUT`;
    the store keeps `None` as it is and never resolves it."""

    harness_timeouts: dict[Annotated[str, Field(min_length=1)], HarnessSeconds] = Field(default_factory=dict)
    """Per-agent-phase overrides of `harness_timeout`, keyed by a non-empty phase name. The keys are not checked against
    any workflow."""

    max_limit_wait_hours: float = Field(default=DEFAULT_MAX_LIMIT_WAIT_HOURS, ge=0, allow_inf_nan=False)
    """The longest wait for a usage-limit reset before the phase escalates, finite and not negative; 0 never waits."""

    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker. A config without a checker dumps without the
    `check` key in every dump mode, nested or not; a payload without the key, or with `null`, loads as `None`."""

    task_edits: dict[str, Any] | None = None
    """The document of the flow the run walks, as the profile handed it; `None` means the run has no declaration. Any
    JSON object is accepted and dumped as given; a value that is not an object is a validation error. A config without
    it dumps without the `task_edits` key in every dump mode, nested or not; a payload without the key, or with `null`,
    loads as `None`.

    The order of the tables of its `step` table is the flow's order, and it survives a store that sorts the keys of what
    it keeps: when that table holds two tables or more, every dump also carries `task_step_order`, their names in order,
    and a payload with `task_step_order` loads with the `step` table in that order. A `task_step_order` that does not
    name exactly the tables of the `step` table, or that comes without one, is a validation error."""

    @model_validator(mode="before")
    @classmethod
    def _step_order_restored(cls, data: Any) -> Any:
        return step_order_restored(data)

    @model_serializer(mode="wrap")
    def _without_absent_values(self, handler: SerializerFunctionWrapHandler) -> dict[str, object]:
        return config_dump(handler(self), self.check, self.task_edits)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q -p no:xdist tests/modules/runstore/domain/test_run_config.py`
Expected: `44 passed`.

- [ ] **Step 5: Run the linters and check the size and the imports**

Run: `uv run ruff check unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py`
Expected: `All checks passed!`

Run: `timeout 300 uv run xarch check --strict`
Expected: `OK: no violations`. A `no-twins`, `no-duplicates` or `dead-code` finding is a stop condition (see Global Constraints).

Run: `grep -rn "modules.runs" unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py`
Expected: no output (R-CYCLE).

Run: `grep -n "#" unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py`
Expected: no output (no comments).

Run: `wc -l unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py`
Expected: `105`, `181`, `286 total`. Both files are new, so this is the card's changed-line count; above 300 is a stop condition.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runstore/domain/run_config.py tests/modules/runstore/domain/test_run_config.py
git commit -m "feat(runstore): the stored run config, its launcher, timeout type and defaults"
```

---

## Self-review against the spec

**Spec coverage.**

| Spec item | Where |
|---|---|
| 4.1 `Launcher`, `HarnessSeconds`, three `DEFAULT_*` | Task 2 Step 3; values pinned by `test_an_empty_payload_loads_every_default` |
| 4.1 `HarnessAssignment` (forbid, not frozen, two required non-empty strings) | Task 1 Step 3; `harness-map-entry` unknown key row, `empty-harness` bound row |
| 4.1 `CheckConfig` (forbid, frozen, bounds, defaults) | Task 1 Step 3; `check` unknown key row, four `CheckConfig` bound rows, `test_a_check_config_is_frozen` (defaults 2 and `[]`) |
| 4.1 private `_Model`; no `BoardStatus`/`Status`/`Dispatch`/run tree | Task 1 Step 3; the files declare nothing else |
| 4.2 thirteen fields, order, types, defaults | Task 2 Step 3; `test_an_empty_payload_loads_every_default` checks names in order and defaults |
| 4.3.1 unknown key refused at three levels | T1 `test_an_unknown_key_is_refused` |
| 4.3.2 empty payload / one key missing loads default | T2, T3 (T3 also checks the other twelve keep their values) |
| 4.3.3 no `check`/`task_edits` key in any dump; `null` loads `None`; exact eleven-key dump | T4 |
| 4.3.4 step order survives a sorted store; `task_step_order` in every dump; none below two tables | T5 (four and two tables, asserts the store really sorted), T6 |
| 4.3.5 wrong `task_step_order` refused with the message | T7 (missing, extra, duplicate, no edits, not a list) |
| 4.3.6 value bounds; frozen `CheckConfig` | T8, `test_a_value_on_a_bound_is_accepted`, T9 |
| 4.3.7 round trip via `mode="json"` and `model_dump_json` | T10 (plus Python-mode dump) |
| 4.4 docstrings: store wording, no `runs`/`am`/copy/twin/history | Task 2 Step 3 text; every public name and the nine named fields carry one |
| 5 shape: plain pytest, `pytest.param(..., id=...)`, module constants, imports only from the module, `pydantic`, `json`, `pytest` | Task 2 Step 1 |
| 5 fixture data distinct from `tests/modules/runs/domain/test_models.py` | names `omega`/`beta`/`fmt`/`pack`, own payload shapes |
| 6 every refusal a `ValidationError`, no new error class, nothing caught | Task 2 Step 3 has no `try`; T7/T8 assert `ValidationError` |
| 7 stop conditions | Global Constraints and Step 5 of each task |
| 8 out of scope | no other file changes; no re-export from `published.py` or `contract/` |
| 2 size at most 300 | 286 lines, measured on the drafts |

**Placeholder scan.** No "TBD", "TODO", "similar to", or step without its code. Every code step gives the whole file.

**Type consistency.** `HarnessAssignment`, `CheckConfig`, `_Model` have the same definitions in Task 1 and in Task 2's full file. Test names in Task 2 match spec section 5 (T1-T10) plus `test_a_value_on_a_bound_is_accepted` from the Review Focus. The kernel function signatures match `unlit/kernel/logic/step_order.py` on this branch (`11cef5a8`).

**Review Focus.** Each of its five lines is pinned by a named test or row in Task 2.

**Verification while planning.** Both tasks' files were written into the worktree once, run (`9 passed`, then `44 passed`), checked with `ruff check` (`All checks passed!`) and `xarch check --strict` (`OK: no violations`), and removed again; the plan's code blocks are those exact files.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 3299f7fa -->
