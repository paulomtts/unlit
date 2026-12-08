# 06.2.2 runs: the checker settings a run starts with

Card `a7379603-6d35-458a-8671-48aeca3a30b1`, subtask of story S2 (`ed6f3b7a`), blocked by 06.2.1 (present in this
checkout: `Profile.check_commands`, `check_max_fixes`, `check_protected` in
`unlit/modules/profile/domain/published.py`).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (called "M06"
below). Parent plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, part "06.2.2"
(lines 192-206).

## 1. What this card delivers

The `runs` module learns the checker settings a run starts with, and nothing more:

- a record `CheckConfig` in `runs/domain`;
- `ProfileValues.check` and `RecordedSettings.check`, each `CheckConfig | None`, default `None`;
- a new run takes the profile's checker; a resumed run keeps the recorded one;
- the profile adapter turns the profile's three `check_*` values into a `CheckConfig`, or `None` when the profile names
  no command.

Nothing reads `RecordedSettings.check` after this card. The run command, `StartRun` and `RunConfig` are untouched.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `CheckConfig` (`commands`, at least one; `max_fixes`, 1 to 5, default 2; `protected`), a frozen record that loads from and dumps to JSON | M06 §7.2, first point (line 272-273) |
| `ProfileValues.check` and `RecordedSettings.check`: a `CheckConfig`, or `None` when the profile names no command. A new run takes the profile's; a resume keeps the run's recorded one and reads no profile | M06 §7.2, second point (lines 274-275) |
| There is no flag of `run` or `resume` for the checker | M06 §7.1 (line 268); §12 question 5 |
| `check.max_fixes` and `check.protected` are read only when `check.commands` is not empty | M06 §7.1 (line 265) |
| `check.commands` items are non-empty strings; `max_fixes` 1 to 5, default 2; `protected` defaults to `[]` | M06 §7.1 table (lines 259-263) |
| A run with no checker configured behaves exactly as today | M06 §1 (line 31); §9 first point (line 320) |
| The engine names no checker: no `xarch` under `unlit/` | M06 §1 (line 28) |
| The tests this milestone turns are the exact pins of a table that grows; any other red test means something is wrong | M06 §9 (lines 325-330) |
| `runs` tests: "the settings' resolution" | M06 §10, `tests/modules/runs/` row (line 347) |
| Out of scope: a `--check` flag, patterns in `check.protected`, phases 07-09 | M06 §13 (lines 398-404) |

## 3. Observable behavior

### 3.1 `CheckConfig` (`unlit/modules/runs/domain/models.py`)

A frozen pydantic record with exactly three fields:

| Field | Type | Rule | Default |
|---|---|---|---|
| `commands` | `list[str]` | at least one item; each item non-empty | none (required) |
| `max_fixes` | `int` | `1 <= max_fixes <= 5` | `2` |
| `protected` | `list[str]` | items are strings | `[]` |

- An empty `commands` list, an empty string in `commands`, a missing `commands`, `max_fixes` 0 or 6, or an unknown key
  raises `pydantic.ValidationError`.
- Assigning any field of a built record raises `pydantic.ValidationError` (frozen).
- `CheckConfig.model_validate(c.model_dump(mode="json")) == c` and `CheckConfig.model_validate_json(c.model_dump_json())
  == c` for every valid `c`.
- `protected` is not validated beyond being strings: the profile already refused absolute paths and `..` parts
  (06.2.1); `runs` takes what the profile accepted. (M06 §13: no patterns.)
- `CheckConfig` is exported from `unlit/modules/runs/domain/published.py` and `unlit/modules/runs/contract/__init__.py`,
  each next to `RunConfig`, and is the same object in both (`contract.CheckConfig is models.CheckConfig`).

Its docstring states the contract: the checker commands of a run, how many times the fixer may run for one subtask,
and the paths the fixer may not change; the bounds; frozen; JSON round trip.

### 3.2 `ProfileValues.check` and `RecordedSettings.check` (`unlit/modules/runs/domain/settings.py`)

- `ProfileValues` gains `check: CheckConfig | None = None`, the last field. The class docstring says `check` is the
  profile's checker, `None` when the profile names no checker command.
- `RecordedSettings` gains `check: CheckConfig | None = None`, the last field, with a field docstring: the checker the
  run runs with; `None` means the run has no checker.
- `RecordedSettings.model_validate({})` gives `check is None`; a stored payload without the `check` key loads as
  `None`; a payload with a `check` object loads it as a `CheckConfig`; a `check` that breaks a `CheckConfig` rule
  raises `ValidationError`.
- `SettingFlags` is unchanged: it has no `check` field.

### 3.3 `new_run_settings` (`application/logic/new_run_settings.py`)

- The result's `check` is `profile.check`, whatever the flags say (there is no flag).
- `ProfileValues()` gives `check is None`.
- Every other value of the result is what it is today.
- The docstring's sentence on what has no flag covers the checker ("The docs folders and the checker have no flag").

### 3.4 `resumed_run_settings` (`application/logic/resumed_run_settings.py`)

- The result's `check` is `recorded.check`, whatever the flags say; `None` stays `None`.
- No profile is read (as today). `recorded` is not changed.

### 3.5 The profile adapter (`adapters/profile_run_settings.py`)

- A found profile whose `check_commands` is empty gives `ProfileValues.check is None`, whatever its `check_max_fixes`
  and `check_protected` are (M06 §7.1: they are read only when `commands` is not empty).
- A found profile whose `check_commands` is not empty gives
  `CheckConfig(commands=list(check_commands), max_fixes=check_max_fixes, protected=list(check_protected))`, order kept.
- A missing `unlit.toml` gives `ProfileValues()` (as today), so `check is None`.
- The `ProfileRunSettings` docstring says an empty `check.commands` is reported as no checker (`None`).

### 3.6 No checker, no difference

With no checker, every value this card touches is what it is today, plus the new `None` fields: no event, envelope,
stored run row, digest or binding changes, because nothing outside the four functions above reads `check` yet, and no
code dumps `RecordedSettings` into the run row or the envelope (checked: `unlit/cli/commands/run.py` passes the settled
settings to `StartRun` field by field).

## 4. Where the card and the code differ

- **Spec §9 is incomplete for this card.** Three existing tests are exact pins of a table that grows, turn red with the
  card's required fields, and are not in M06 §9's list. Each is extended by the new entry, nothing removed:
  - `tests/modules/runs/domain/test_settings.py::test_an_empty_payload_loads_as_the_built_in_defaults`: the dict gains
    `"check": None`.
  - `tests/modules/runs/domain/test_settings.py::test_no_flag_and_a_silent_profile_are_all_none`: the `ProfileValues`
    key tuple gains `"check"` (the `SettingFlags` tuple does not).
  - `tests/modules/runs/domain/test_published.py`: `PUBLISHED_NAMES` gains `"CheckConfig"`, and
    `test_published_hands_out_the_run_records_themselves` gains a row `published.CheckConfig is models.CheckConfig`.
  Any other red test is unexpected and stops the work.
- **`resumed_run_settings` has no production caller** today (`unlit resume` goes through `resumed_run.py` on
  `RunConfig`). "A resume keeps the recorded one" is therefore proved on the pure rule only; carrying it to a real
  resume is 06.2.3's `RunConfig.check`.
- **The card says 06.2.4 passes `RecordedSettings.check` from the run command; the plan puts it in 06.2.3.** Neither
  is this card; it does not matter here.
- **"Frozen like its neighbours"**: the neighbours in `models.py` subclass `_Model`, which is not frozen. `CheckConfig`
  is frozen on its own (`ConfigDict(extra="forbid", frozen=True)`), as M06 §7.2 asks.

## 5. Tests (written first; each fails for the right reason, then passes)

All placements were checked with `uv run xarch where`.

| # | File | Tier | Why that tier | Test |
|---|---|---|---|---|
| 1 | `tests/modules/runs/domain/test_models.py` | unit | mirrors `domain/models.py`; pure record | `test_a_check_config_takes_the_defaults`: `CheckConfig(commands=["c"])` has `max_fixes == 2`, `protected == []` |
| 2 | same | unit | same | `test_a_check_config_out_of_bounds_is_refused`, rows: `commands=[]`, `commands=[""]`, no `commands`, `max_fixes=0`, `max_fixes=6`, an unknown key → `ValidationError` |
| 3 | same | unit | same | `test_a_check_config_takes_its_bounds`: `max_fixes` 1 and 5 accepted |
| 4 | same | unit | same | `test_a_check_config_is_frozen`: assigning `max_fixes` raises `ValidationError` |
| 5 | same | unit | same | `test_a_check_config_round_trips_through_json`: `model_dump(mode="json")` and `model_dump_json()` load back equal |
| 6 | `tests/modules/runs/domain/test_settings.py` | unit | mirrors `domain/settings.py` | `EVERY_FIELD` gains a `check`, so the existing round-trip test covers it; `test_a_recorded_check_out_of_bounds_is_refused` (`{"check": {"commands": []}}` → `ValidationError`); pins of §4 extended |
| 7 | `tests/modules/runs/domain/test_published.py` | unit | mirrors `domain/published.py` | `PUBLISHED_NAMES` and the identity row (§4) |
| 8 | `tests/modules/runs/contract/test_check_config.py` (new) | integration | `xarch where` gives the contract folder the integration tier | `test_the_contract_hands_out_the_check_config`: `contract.CheckConfig is published.CheckConfig` and `"CheckConfig" in contract.__all__` |
| 9 | `tests/modules/runs/application/logic/test_new_run_settings.py` | unit | pure rule in `application/logic/` | `test_a_new_run_takes_the_profile_checker` (any flags, incl. every flag set); `test_a_silent_profile_gives_no_checker` |
| 10 | `tests/modules/runs/application/logic/test_resumed_run_settings.py` | unit | pure rule | `RECORDED` gains a `check`, so `test_no_flag_keeps_every_recorded_value` and the per-flag rows cover it; `test_a_resume_keeps_the_recorded_checker_whatever_the_flags`; `test_a_run_recorded_without_a_checker_resumes_without_one` |
| 11 | `tests/modules/runs/adapters/test_profile_run_settings.py` | unit | `xarch where` gives the adapters folder the unit tier: an adapter's translation, handed a stub (the file's `StubProfile`), no fakes | `test_empty_check_commands_read_as_no_checker` (non-default `max_fixes` and `protected` still give `None`); `test_check_commands_become_a_check_config` (three values carried, as lists, order kept) |

Tests reach no private name (`_values`, `_Model` are not imported), assert nothing on the wall clock, and skip
nothing.

## 6. Out of scope

- `RunConfig.check`, `StartRun.checks`, `_arguments`, the preflights, `unlit/cli/commands/run.py` (06.2.3; the card
  says 06.2.4 for the command).
- Any read of `RecordedSettings.check` outside the two settings rules.
- The profile's `check` table and its refusals (06.2.1, done).
- A `--check` flag; patterns in `check.protected`; any `[check]` table in this repository's `unlit.toml`.
- Anything under `unlit/bootstrap/`, `tests/scenario/`, the workflow module, digests, events.
- `docs/project/engine-deviations.md`: this card adds no deviation (M06 §9 names the single one, owned by another card).

## 7. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. No `#` comments; docstrings state
the contract only; `xarch` written nowhere under `unlit/`.

---

# 06.2.2 runs: the checker settings a run starts with — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The `runs` module learns the checker settings a run starts with: a frozen `CheckConfig` record, a `check` field on `ProfileValues` and `RecordedSettings`, the two settings rules carrying it, and the profile adapter building it.

**Architecture:** `CheckConfig` is a frozen pydantic record in `unlit/modules/runs/domain/models.py`, published through `domain/published.py` and `contract/__init__.py`. `ProfileValues` and `RecordedSettings` (`domain/settings.py`) gain `check: CheckConfig | None = None` as their last field. `new_run_settings` takes the profile's checker, `resumed_run_settings` keeps the recorded one, and `ProfileRunSettings._values` turns the profile's three `check_*` values into a `CheckConfig`, or `None` when `check_commands` is empty. Nothing else reads `check`.

**Tech Stack:** Python 3, pydantic v2, pytest, ruff, xarch; run everything with `uv run`.

**Spec:** `docs/superpowers/specs/06-2-2-runs-the-checker-a7379603.md` (copied in full above this plan).

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: what a caller can rely on; no history, implementation, or comparison with `am`.
- `CheckConfig`: `commands` `list[str]`, at least one item, each item non-empty, required; `max_fixes` `int`, `1 <= max_fixes <= 5`, default `2`; `protected` `list[str]`, default `[]`; unknown key refused; frozen; JSON round trip.
- `ProfileValues.check` and `RecordedSettings.check`: `CheckConfig | None = None`, the last field of each. `SettingFlags` gains nothing.
- There is no flag of `run` or `resume` for the checker.
- `check.max_fixes` and `check.protected` are read only when `check.commands` is not empty.
- A run with no checker configured behaves exactly as today.
- The engine names no checker: the word `xarch` appears nowhere under `unlit/`.
- The only existing tests that may turn red are the three pins named in spec §4; each is extended, nothing removed. Any other red test stops the work.
- Tests reach no private name (`_values`, `_Model` are never imported), assert nothing on the wall clock, skip nothing.
- Never edit `tests/scenario/`, `tests/architecture/test_rules.py`, the profile, or a guard. Never loosen an existing test.
- Do not touch `RunConfig`, `StartRun`, `unlit/cli/`, `unlit/bootstrap/`, the workflow module, digests or events.
- Commit subject prefix in this repository: `runs: `.

## Review Focus

1. **A profile with no checker command but non-default, even out-of-bounds, `check_max_fixes` (e.g. 9) and non-empty `check_protected`.** `Profile` is a plain dataclass that does not validate; the adapter must give `check is None` and must not raise, since those values are read only when commands are given. Pinned in Task 4 (`test_empty_check_commands_read_as_no_checker`, row `max-fixes-out-of-bounds`).
2. **A run stored before this card (its settings payload has no `check` key) resumed after it.** It must load with `check is None` and resume with no checker, not fail validation. Pinned in Task 2 (`test_a_payload_without_a_check_loads_with_no_checker`) and Task 3 (`test_a_run_recorded_without_a_checker_resumes_without_one`).
3. **A resume that sets every flag.** The checker has no flag, so even a resume that gives every flag keeps the recorded checker. Pinned in Task 3 (`test_a_resume_keeps_the_recorded_checker_whatever_the_flags`, row `every-flag`).
4. **The caller's list mutated after a `CheckConfig` is built.** The record must hold its own copy, so a later `append` to the list the caller passed does not change the record. Pinned in Task 1 (`test_a_check_config_keeps_its_own_lists`).
5. **The profile's tuples handed straight through.** The profile holds tuples; `CheckConfig` must hold lists in the same order, so the stored and compared form is stable. Pinned in Task 4 (`test_check_commands_become_a_check_config`, asserting `type(...) is list` and the order).

---

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/models.py` | Modify: add `CheckConfig` after `HarnessAssignment` | The checker record |
| `unlit/modules/runs/domain/published.py` | Modify: import and export `CheckConfig` | Domain's published names |
| `unlit/modules/runs/contract/__init__.py` | Modify: import and export `CheckConfig` | The module's contract |
| `unlit/modules/runs/domain/settings.py` | Modify: `ProfileValues.check`, `RecordedSettings.check` | Settings records |
| `unlit/modules/runs/application/logic/new_run_settings.py` | Modify: `check=profile.check` | New run's settings rule |
| `unlit/modules/runs/application/logic/resumed_run_settings.py` | Modify: `check=recorded.check` | Resumed run's settings rule |
| `unlit/modules/runs/adapters/profile_run_settings.py` | Modify: `_values` builds `check` | Profile → `ProfileValues` |
| `tests/modules/runs/domain/test_models.py` | Modify: CheckConfig tests | unit |
| `tests/modules/runs/domain/test_published.py` | Modify: pins of §4 | unit |
| `tests/modules/runs/contract/test_check_config.py` | Create | integration (contract folder) |
| `tests/modules/runs/domain/test_settings.py` | Modify | unit |
| `tests/modules/runs/application/logic/test_new_run_settings.py` | Modify | unit |
| `tests/modules/runs/application/logic/test_resumed_run_settings.py` | Modify | unit |
| `tests/modules/runs/adapters/test_profile_run_settings.py` | Modify | unit |

---

### Task 1: `CheckConfig`, published and in the contract

**Files:**
- Modify: `unlit/modules/runs/domain/models.py` (insert after class `HarnessAssignment`, before class `RunConfig`)
- Modify: `unlit/modules/runs/domain/published.py` (import block and `__all__`)
- Modify: `unlit/modules/runs/contract/__init__.py` (the `domain.published` import block and `__all__`)
- Test: `tests/modules/runs/domain/test_models.py` (append at the end; extend the import block)
- Test: `tests/modules/runs/domain/test_published.py` (`PUBLISHED_NAMES` and the identity parametrize)
- Create: `tests/modules/runs/contract/test_check_config.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces: `unlit.modules.runs.domain.models.CheckConfig` — pydantic `BaseModel`, `model_config = ConfigDict(extra="forbid", frozen=True)`, fields `commands: list[str]` (min 1 item, each min length 1, required), `max_fixes: int = 2` (`ge=1, le=5`), `protected: list[str] = []`. The same object is `unlit.modules.runs.domain.published.CheckConfig` and `unlit.modules.runs.contract.CheckConfig`.

- [ ] **Step 1: Write the failing tests in `tests/modules/runs/domain/test_models.py`**

In the import block `from unlit.modules.runs.domain.models import (...)`, add `CheckConfig,` after `AttemptStatus,` so it reads:

```python
from unlit.modules.runs.domain.models import (
    Attempt,
    AttemptStatus,
    CheckConfig,
    Dispatch,
    HarnessAssignment,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)
```

Append at the end of the file:

```python
def test_a_check_config_takes_the_defaults():
    config = CheckConfig(commands=["c"])

    assert (config.commands, config.max_fixes, config.protected) == (["c"], 2, [])


@pytest.mark.parametrize("payload", [
    pytest.param({"commands": []}, id="no-command"),
    pytest.param({"commands": [""]}, id="an-empty-command"),
    pytest.param({"commands": ["c", ""]}, id="an-empty-command-after-a-good-one"),
    pytest.param({}, id="commands-missing"),
    pytest.param({"commands": ["c"], "max_fixes": 0}, id="max-fixes-zero"),
    pytest.param({"commands": ["c"], "max_fixes": 6}, id="max-fixes-six"),
    pytest.param({"commands": ["c"], "patterns": ["*.py"]}, id="an-unknown-key"),
])
def test_a_check_config_out_of_bounds_is_refused(payload):
    with pytest.raises(ValidationError):
        CheckConfig.model_validate(payload)


@pytest.mark.parametrize("max_fixes", [
    pytest.param(1, id="one"),
    pytest.param(5, id="five"),
])
def test_a_check_config_takes_its_bounds(max_fixes):
    assert CheckConfig(commands=["c"], max_fixes=max_fixes).max_fixes == max_fixes


def test_a_check_config_is_frozen():
    config = CheckConfig(commands=["c"])

    with pytest.raises(ValidationError):
        config.max_fixes = 3


def test_a_check_config_round_trips_through_json():
    config = CheckConfig(commands=["uv run pytest -q", "uv run ruff check"], max_fixes=4, protected=["tests/x.py"])

    assert (
        CheckConfig.model_validate(config.model_dump(mode="json")),
        CheckConfig.model_validate_json(config.model_dump_json()),
    ) == (config, config)


def test_a_check_config_keeps_its_own_lists():
    commands = ["c"]
    protected = ["p.py"]
    config = CheckConfig(commands=commands, protected=protected)

    commands.append("d")
    protected.append("q.py")

    assert (config.commands, config.protected) == (["c"], ["p.py"])
```

- [ ] **Step 2: Write the failing pins in `tests/modules/runs/domain/test_published.py`**

Replace the `PUBLISHED_NAMES` set with (adds `"CheckConfig"` after `"CardNode"`):

```python
PUBLISHED_NAMES = {
    "Attempt",
    "Card",
    "CardNode",
    "CheckConfig",
    "Dispatch",
    "HarnessAssignment",
    "IsolationRequest",
    "Launcher",
    "PhaseRun",
    "RecordedSettings",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
}
```

In the parametrize list of `test_published_hands_out_the_run_records_themselves`, add this row after the `Attempt` row:

```python
    pytest.param(published.CheckConfig, models.CheckConfig, id="CheckConfig is the run record itself, not a copy"),
```

- [ ] **Step 3: Create `tests/modules/runs/contract/test_check_config.py`**

```python
"""Contract: the checker settings of a run, as `runs` hands them out."""

from unlit.modules.runs import contract
from unlit.modules.runs.domain import published


def test_the_contract_hands_out_the_check_config():
    assert (contract.CheckConfig is published.CheckConfig, "CheckConfig" in contract.__all__) == (True, True)
```

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_published.py tests/modules/runs/contract/test_check_config.py`
Expected: collection errors — `ImportError: cannot import name 'CheckConfig' from 'unlit.modules.runs.domain.models'` for `test_models.py`; `AttributeError: module 'unlit.modules.runs.domain.published' has no attribute 'CheckConfig'` at collection for `test_published.py`; `AttributeError: ... has no attribute 'CheckConfig'` in `test_check_config.py`.

- [ ] **Step 5: Add `CheckConfig` to `unlit/modules/runs/domain/models.py`**

Insert between class `HarnessAssignment` and class `RunConfig`:

```python
class CheckConfig(BaseModel):
    """The checker of a run: the commands that check a subtask's work, how many times the fixer may run for one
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

(`Annotated`, `BaseModel`, `ConfigDict` and `Field` are already imported at the top of the file.)

- [ ] **Step 6: Export it from `unlit/modules/runs/domain/published.py`**

Change the models import block and `__all__` to:

```python
from unlit.modules.runs.domain.models import (
    Attempt,
    CheckConfig,
    Dispatch,
    HarnessAssignment,
    Launcher,
    PhaseRun,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)
from unlit.modules.runs.domain.settings import IsolationRequest, RecordedSettings

__all__ = [
    "Attempt",
    "Card",
    "CardNode",
    "CheckConfig",
    "Dispatch",
    "HarnessAssignment",
    "IsolationRequest",
    "Launcher",
    "PhaseRun",
    "RecordedSettings",
    "Run",
    "RunConfig",
    "Status",
    "StoryRun",
    "SubtaskRun",
]
```

- [ ] **Step 7: Export it from `unlit/modules/runs/contract/__init__.py`**

Change the `from unlit.modules.runs.domain.published import (...)` block to:

```python
from unlit.modules.runs.domain.published import (
    Attempt,
    Card,
    CardNode,
    CheckConfig,
    Dispatch,
    HarnessAssignment,
    IsolationRequest,
    Launcher,
    PhaseRun,
    RecordedSettings,
    Run,
    RunConfig,
    Status,
    StoryRun,
    SubtaskRun,
)
```

and in `__all__` add `"CheckConfig",` right after `"CheckpointMismatched",` (before `"Claimed",`), so that part reads:

```python
    "CardNode",
    "CheckpointMismatched",
    "CheckConfig",
    "Claimed",
```

- [ ] **Step 8: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_published.py tests/modules/runs/contract/test_check_config.py`
Expected: all pass.

- [ ] **Step 9: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff` reports import sorting (`I001`) in `contract/__init__.py`'s `__all__` or imports, apply `uv run ruff check --fix` on that file only and re-run.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/domain/models.py unlit/modules/runs/domain/published.py unlit/modules/runs/contract/__init__.py tests/modules/runs/domain/test_models.py tests/modules/runs/domain/test_published.py tests/modules/runs/contract/test_check_config.py
git commit -m "runs: CheckConfig, the checker of a run, published and in the contract"
```

---

### Task 2: `ProfileValues.check` and `RecordedSettings.check`

**Files:**
- Modify: `unlit/modules/runs/domain/settings.py` (models import line; `ProfileValues`; `RecordedSettings`)
- Test: `tests/modules/runs/domain/test_settings.py`

**Interfaces:**
- Consumes: `CheckConfig` from `unlit.modules.runs.domain.models` (Task 1).
- Produces: `ProfileValues.check: CheckConfig | None = None` (last dataclass field); `RecordedSettings.check: CheckConfig | None = None` (last model field). `SettingFlags` is unchanged.

- [ ] **Step 1: Write the failing tests in `tests/modules/runs/domain/test_settings.py`**

Add an import after `from pydantic import ValidationError`:

```python
from unlit.modules.runs.domain.models import CheckConfig
```

Replace `EVERY_FIELD` with (adds the `check` line last):

```python
EVERY_FIELD = RecordedSettings(
    base_branch="develop",
    max_concurrent=2,
    isolation="bwrap",
    verify=("uv run pytest -q", "uv run ruff check"),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0, "plan": 120.5},
    specs_dir="specs",
    plans_dir="plans",
    max_limit_wait_hours=2.5,
    check=CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/architecture/test_rules.py"]),
)
```

Replace `test_an_empty_payload_loads_as_the_built_in_defaults` with (adds `"check": None`):

```python
def test_an_empty_payload_loads_as_the_built_in_defaults():
    assert RecordedSettings.model_validate({}).model_dump() == {
        "base_branch": None,
        "max_concurrent": 4,
        "isolation": "auto",
        "verify": (),
        "harness_timeout": None,
        "harness_timeouts": {},
        "specs_dir": "docs/superpowers/specs",
        "plans_dir": "docs/superpowers/plans",
        "max_limit_wait_hours": 0.0,
        "check": None,
    }
```

Replace `test_no_flag_and_a_silent_profile_are_all_none` with (adds `"check"` to the `ProfileValues` tuple only):

```python
def test_no_flag_and_a_silent_profile_are_all_none():
    assert (asdict(SettingFlags()), asdict(ProfileValues())) == (
        dict.fromkeys((
            "base_branch", "max_concurrent", "isolation", "verify", "harness_timeout", "harness_timeouts",
            "max_limit_wait_hours",
        )),
        dict.fromkeys((
            "base_branch", "max_concurrent", "isolation", "verify", "harness_timeout", "harness_timeouts",
            "specs_dir", "plans_dir", "check",
        )),
    )
```

Add after `test_an_unknown_key_is_refused`:

```python
def test_a_payload_without_a_check_loads_with_no_checker():
    stored = EVERY_FIELD.model_dump(mode="json")
    del stored["check"]

    assert RecordedSettings.model_validate(stored).check is None


def test_a_stored_check_loads_as_a_check_config():
    loaded = RecordedSettings.model_validate({"check": {"commands": ["make check"], "protected": ["a.py"]}})

    assert loaded.check == CheckConfig(commands=["make check"], max_fixes=2, protected=["a.py"])


@pytest.mark.parametrize("check", [
    pytest.param({"commands": []}, id="no-command"),
    pytest.param({"commands": ["c"], "max_fixes": 6}, id="max-fixes-six"),
    pytest.param({"commands": ["c"], "patterns": []}, id="an-unknown-key"),
])
def test_a_recorded_check_out_of_bounds_is_refused(check):
    with pytest.raises(ValidationError):
        RecordedSettings.model_validate({"check": check})
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/domain/test_settings.py`
Expected: collection error — `pydantic ValidationError ... check  Extra inputs are not permitted` raised while building `EVERY_FIELD` at import.

- [ ] **Step 3: Add the fields in `unlit/modules/runs/domain/settings.py`**

Change the models import line to:

```python
from unlit.modules.runs.domain.models import DEFAULT_MAX_CONCURRENT, DEFAULT_MAX_LIMIT_WAIT_HOURS, CheckConfig, HarnessSeconds
```

Replace `ProfileValues` with:

```python
@dataclass(frozen=True)
class ProfileValues:
    """What a repository's profile sets for a run; a field is `None` when the profile is silent about it.

    `harness_timeout` and `harness_timeouts` are in seconds; `harness_timeouts` is keyed by phase name. `check` is the
    profile's checker, `None` when the profile names no checker command.
    """

    base_branch: str | None = None
    max_concurrent: int | None = None
    isolation: IsolationRequest | None = None
    verify: tuple[str, ...] | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] | None = None
    specs_dir: str | None = None
    plans_dir: str | None = None
    check: CheckConfig | None = None
```

In `RecordedSettings`, after the `max_limit_wait_hours` field and its docstring, add as the last field:

```python
    check: CheckConfig | None = None
    """The checker the run runs with; `None` means the run has no checker."""
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/domain/test_settings.py`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `ruff` reports import sorting (`I001`), run `uv run ruff check --fix unlit/modules/runs/domain/settings.py` and re-run.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/settings.py tests/modules/runs/domain/test_settings.py
git commit -m "runs: ProfileValues and RecordedSettings carry the checker"
```

---

### Task 3: the settings rules carry the checker

**Files:**
- Modify: `unlit/modules/runs/application/logic/new_run_settings.py` (`new_run_settings` docstring and body)
- Modify: `unlit/modules/runs/application/logic/resumed_run_settings.py` (`resumed_run_settings` docstring and body)
- Test: `tests/modules/runs/application/logic/test_new_run_settings.py`
- Test: `tests/modules/runs/application/logic/test_resumed_run_settings.py`

**Interfaces:**
- Consumes: `CheckConfig` (Task 1); `ProfileValues.check`, `RecordedSettings.check` (Task 2).
- Produces: `new_run_settings(flags, profile).check == profile.check`; `resumed_run_settings(recorded, flags).check == recorded.check`. Signatures unchanged.

- [ ] **Step 1: Write the failing tests in `tests/modules/runs/application/logic/test_new_run_settings.py`**

Add an import after the `new_run_settings` import:

```python
from unlit.modules.runs.domain.models import CheckConfig
```

Replace `PROFILE` with (adds the `check` line last):

```python
PROFILE = ProfileValues(
    base_branch="develop",
    max_concurrent=8,
    isolation="bwrap",
    verify=("make check",),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0},
    specs_dir="p/specs",
    plans_dir="p/plans",
    check=CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]),
)
"""A profile that sets every value it can, each differently from the flags and the built-in defaults."""

EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="unshare",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=1.5,
)
"""Every flag given."""
```

In the parametrize list of `test_each_value_comes_from_the_profile_when_no_flag_is_given`, add as the last row:

```python
    pytest.param("check", CheckConfig(commands=["make lint"], max_fixes=3, protected=["tests/a.py"]), id="check"),
```

Append at the end of the file:

```python
@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_new_run_takes_the_profile_checker(flags):
    assert new_run_settings(flags, PROFILE).check == CheckConfig(
        commands=["make lint"], max_fixes=3, protected=["tests/a.py"],
    )


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_silent_profile_gives_no_checker(flags):
    assert new_run_settings(flags, ProfileValues()).check is None
```

- [ ] **Step 2: Write the failing tests in `tests/modules/runs/application/logic/test_resumed_run_settings.py`**

Add an import after the `resumed_run_settings` import:

```python
from unlit.modules.runs.domain.models import CheckConfig
```

Replace `RECORDED` with (adds the `check` line last):

```python
RECORDED = RecordedSettings(
    base_branch="develop",
    max_concurrent=8,
    isolation="bwrap",
    verify=("make check",),
    harness_timeout=900.0,
    harness_timeouts={"implement": 3600.0},
    specs_dir="p/specs",
    plans_dir="p/plans",
    max_limit_wait_hours=2.0,
    check=CheckConfig(commands=["make lint"], max_fixes=4, protected=["tests/a.py"]),
)
"""A recorded run whose every value differs from the built-in defaults."""

EVERY_FLAG = SettingFlags(
    base_branch="main",
    max_concurrent=2,
    isolation="none",
    verify=("uv run pytest -q",),
    harness_timeout=600.0,
    harness_timeouts={"plan": 120.0},
    max_limit_wait_hours=0.0,
)
"""Every flag given."""
```

Append at the end of the file:

```python
@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(SettingFlags(verify=("x",)), id="a-verify-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_resume_keeps_the_recorded_checker_whatever_the_flags(flags):
    assert resumed_run_settings(RECORDED, flags).check == CheckConfig(
        commands=["make lint"], max_fixes=4, protected=["tests/a.py"],
    )


@pytest.mark.parametrize("flags", [
    pytest.param(SettingFlags(), id="no-flag"),
    pytest.param(EVERY_FLAG, id="every-flag"),
])
def test_a_run_recorded_without_a_checker_resumes_without_one(flags):
    recorded = RECORDED.model_copy(update={"check": None})

    assert resumed_run_settings(recorded, flags).check is None
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/logic/test_resumed_run_settings.py`
Expected: FAIL — `test_each_value_comes_from_the_profile_when_no_flag_is_given[check]`, `test_a_new_run_takes_the_profile_checker[*]` (got `None`), `test_no_flag_keeps_every_recorded_value`, every row of `test_each_given_flag_replaces_its_recorded_value` and `test_a_resume_keeps_the_recorded_checker_whatever_the_flags[*]` (recorded check dropped to `None`). `test_a_silent_profile_gives_no_checker` and `test_a_run_recorded_without_a_checker_resumes_without_one` already pass; that is expected.

- [ ] **Step 4: Carry the checker in `new_run_settings`**

In `unlit/modules/runs/application/logic/new_run_settings.py`, replace the `new_run_settings` docstring sentence `The docs folders have no flag; the limit wait has no profile key.` with `The docs folders and the checker have no flag; the limit wait has no profile key.` and add `check=profile.check,` as the last argument of the `RecordedSettings(...)` call. The function becomes:

```python
def new_run_settings(flags: SettingFlags, profile: ProfileValues) -> RecordedSettings:
    """The settings a new run starts with: for each value the flag when given, else the profile's when it sets it,
    else the built-in default.

    `None` is not given, an empty `verify` is not given, and the two harness timeouts are one pair, given when either
    half is and taken whole from one source, never merged. The docs folders and the checker have no flag; the limit
    wait has no profile key. The per-phase map is copied. Raises `ValueError` when a chosen value breaks a
    `RecordedSettings` rule.
    """
    seconds, per_phase = first_given(
        given_timeouts(flags.harness_timeout, flags.harness_timeouts),
        given_timeouts(profile.harness_timeout, profile.harness_timeouts),
    ) or (None, {})
    return RecordedSettings(
        base_branch=first_given(flags.base_branch, profile.base_branch),
        max_concurrent=first_given(flags.max_concurrent, profile.max_concurrent, DEFAULT_MAX_CONCURRENT),
        isolation=first_given(flags.isolation, profile.isolation, DEFAULT_ISOLATION),
        verify=first_given(given_suite(flags.verify), given_suite(profile.verify), ()),
        harness_timeout=seconds,
        harness_timeouts=dict(per_phase),
        specs_dir=first_given(profile.specs_dir, DEFAULT_SPECS_DIR),
        plans_dir=first_given(profile.plans_dir, DEFAULT_PLANS_DIR),
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, DEFAULT_MAX_LIMIT_WAIT_HOURS),
        check=profile.check,
    )
```

- [ ] **Step 5: Carry the checker in `resumed_run_settings`**

In `unlit/modules/runs/application/logic/resumed_run_settings.py`, the function becomes:

```python
def resumed_run_settings(recorded: RecordedSettings, flags: SettingFlags) -> RecordedSettings:
    """The settings a resumed run runs with: for each value the flag when given, else the recorded one.

    `None` is not given, an empty `verify` is not given, and the two harness timeouts are one pair, given when either
    half is and then replacing both recorded ones, never merged; the per-phase map is copied. The docs folders and the
    checker have no flag and are always the recorded ones. No profile is read. `recorded` is not changed. Raises
    `ValueError` when a flag breaks a `RecordedSettings` rule.
    """
    seconds, per_phase = given_timeouts(flags.harness_timeout, flags.harness_timeouts) or (
        recorded.harness_timeout,
        recorded.harness_timeouts,
    )
    return RecordedSettings(
        base_branch=first_given(flags.base_branch, recorded.base_branch),
        max_concurrent=first_given(flags.max_concurrent, recorded.max_concurrent),
        isolation=first_given(flags.isolation, recorded.isolation),
        verify=first_given(given_suite(flags.verify), recorded.verify),
        harness_timeout=seconds,
        harness_timeouts=dict(per_phase),
        specs_dir=recorded.specs_dir,
        plans_dir=recorded.plans_dir,
        max_limit_wait_hours=first_given(flags.max_limit_wait_hours, recorded.max_limit_wait_hours),
        check=recorded.check,
    )
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/logic/test_resumed_run_settings.py`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/logic/new_run_settings.py unlit/modules/runs/application/logic/resumed_run_settings.py tests/modules/runs/application/logic/test_new_run_settings.py tests/modules/runs/application/logic/test_resumed_run_settings.py
git commit -m "runs: a new run takes the profile's checker, a resume keeps the recorded one"
```

---

### Task 4: the profile adapter builds the checker

**Files:**
- Modify: `unlit/modules/runs/adapters/profile_run_settings.py` (`_values`, the `ProfileRunSettings` docstring, imports)
- Test: `tests/modules/runs/adapters/test_profile_run_settings.py`

**Interfaces:**
- Consumes: `CheckConfig` (Task 1); `ProfileValues.check` (Task 2); `Profile.check_commands: tuple[str, ...] = ()`, `Profile.check_max_fixes: int = 2`, `Profile.check_protected: tuple[str, ...] = ()` from `unlit.modules.profile.contract` (06.2.1, present).
- Produces: `ProfileRunSettings(...).profile_values(repo_dir).check` is `None` when the found profile's `check_commands` is empty, else `CheckConfig(commands=list(check_commands), max_fixes=check_max_fixes, protected=list(check_protected))`; `ProfileValues()` for a missing file.

- [ ] **Step 1: Write the failing tests in `tests/modules/runs/adapters/test_profile_run_settings.py`**

Add an import after the `ProfileRunSettings` import:

```python
from unlit.modules.runs.domain.models import CheckConfig
```

Append at the end of the file:

```python
@pytest.mark.parametrize("max_fixes, protected", [
    pytest.param(2, (), id="the-defaults"),
    pytest.param(4, ("tests/architecture/test_rules.py",), id="max-fixes-and-protected-set"),
    pytest.param(9, ("a.py",), id="max-fixes-out-of-bounds"),
])
def test_empty_check_commands_read_as_no_checker(max_fixes, protected):
    profile = replace(FULL, check_commands=(), check_max_fixes=max_fixes, check_protected=protected)

    values = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO)

    assert values.check is None


def test_check_commands_become_a_check_config():
    profile = replace(
        FULL,
        check_commands=("uv run xlint", "uv run pytest -q"),
        check_max_fixes=3,
        check_protected=("tests/b.py", "tests/a.py"),
    )

    check = ProfileRunSettings(StubProfile(Checked(profile, found=True))).profile_values(REPO).check

    assert (check, type(check.commands), type(check.protected)) == (
        CheckConfig(commands=["uv run xlint", "uv run pytest -q"], max_fixes=3, protected=["tests/b.py", "tests/a.py"]),
        list,
        list,
    )


def test_a_missing_profile_has_no_checker():
    profile = replace(FULL, check_commands=("make check",))

    values = ProfileRunSettings(StubProfile(Checked(profile, found=False))).profile_values(REPO)

    assert (values, values.check) == (ProfileValues(), None)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py`
Expected: FAIL — `test_check_commands_become_a_check_config` (`check` is `None`, then `AttributeError: 'NoneType' object has no attribute 'commands'`). The `None` tests already pass; that is expected.

- [ ] **Step 3: Build the checker in `unlit/modules/runs/adapters/profile_run_settings.py`**

Add an import after the `RunSettings` import:

```python
from unlit.modules.runs.domain.models import CheckConfig
```

Replace `_values` with (a new helper `_check` before it):

```python
def _check(profile: Profile) -> CheckConfig | None:
    if not profile.check_commands:
        return None
    return CheckConfig(
        commands=list(profile.check_commands),
        max_fixes=profile.check_max_fixes,
        protected=list(profile.check_protected),
    )


def _values(profile: Profile) -> ProfileValues:
    return ProfileValues(
        base_branch=profile.base_branch,
        max_concurrent=profile.max_concurrent,
        isolation=cast(IsolationRequest, profile.isolation),
        verify=profile.verify_commands or None,
        harness_timeout=None if profile.harness_timeout is None else float(profile.harness_timeout),
        harness_timeouts={phase: float(seconds) for phase, seconds in profile.harness_timeouts} or None,
        specs_dir=profile.specs_dir,
        plans_dir=profile.plans_dir,
        check=_check(profile),
    )
```

Replace the `ProfileRunSettings` class docstring with:

```python
    """A repository's profile, read by the `profile` module from `unlit.toml` at the repository's root.

    A found profile reports every value the `profile` module answers for it, its own defaults included; an empty
    `verify.commands` and an empty `harness.timeouts` are reported as silent (`None`), and an empty `check.commands`
    as no checker (`None`), whatever `check.max_fixes` and `check.protected` say. Timeouts are reported as float
    seconds. A repository with no `unlit.toml` reports nothing (`ProfileValues()`).
    """
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/runs/adapters/test_profile_run_settings.py`
Expected: all pass (the existing `every-key` row still passes: `FULL` has `check_commands=()`, so `check is None`).

- [ ] **Step 5: Run the gates and the "no xarch" check**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict && ! grep -rn xarch unlit/`
Expected: all green; the `grep` prints nothing. If `xarch check --strict` flags `_check` (e.g. as a weak finding), follow its `fix:` line; do not loosen the profile.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/adapters/profile_run_settings.py tests/modules/runs/adapters/test_profile_run_settings.py
git commit -m "runs: the profile adapter turns the check table into a CheckConfig"
```

---

## Self-review against the spec

| Spec point | Task |
|---|---|
| §3.1 `CheckConfig` fields, bounds, refusals, frozen, JSON round trip, exports, identity | Task 1 (tests 1-5, 7, 8; plus own-lists) |
| §3.2 `ProfileValues.check`, `RecordedSettings.check`, empty payload, missing key, stored object, refused check, `SettingFlags` unchanged | Task 2 |
| §3.3 `new_run_settings` takes `profile.check`, docstring sentence | Task 3 |
| §3.4 `resumed_run_settings` keeps `recorded.check`, `None` stays `None`, `recorded` unchanged (existing `test_the_recorded_settings_are_not_changed` now covers `check` via `RECORDED`) | Task 3 |
| §3.5 adapter `None` for empty commands whatever the other two, `CheckConfig` with lists in order, missing file `ProfileValues()`, docstring | Task 4 |
| §3.6 no checker, no difference | No code outside the four functions reads `check`; full `pytest -q` at every task |
| §4 the three extended pins | Task 1 Step 2 (`test_published.py`), Task 2 Step 1 (`test_settings.py`) |
| §5 test table rows 1-11 | Tasks 1-4 |
| §7 gates, no comments, no `xarch` under `unlit/` | every task's gates step; Task 4 Step 5 grep |

Placeholders: none. Names used across tasks: `CheckConfig`, `ProfileValues.check`, `RecordedSettings.check`, `_check`, `EVERY_FLAG` (defined separately in each of the two test files that use it).
<!-- task-pipeline: validated -->
