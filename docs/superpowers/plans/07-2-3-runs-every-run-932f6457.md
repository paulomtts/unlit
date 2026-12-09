# 07.2.3 runs: every run service hands the task edits to its preflight — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thread an opaque `task_edits` mapping from `StartRun` through `_arguments`, every run service, both detached services and the three preflights into the run row's `RunConfig.task_edits`, exactly where `checks` already travels.

**Architecture:** Bottom up, mirroring phase 06's `checks` threading: (1) the three preflights accept `task_edits` and write `dict(task_edits)` (or `None`) into a fresh run's `RunConfig`; (2) every run service, the detached services and the board accept the keyword and pass it on beside `checks`; (3) `StartRun.task_edits`, `_arguments` and the CLI carry it from the settled settings. The milestone resume keeps the recorded value and never reads the argument.

**Tech Stack:** Python 3, pydantic models (`RunConfig`), frozen dataclasses (`StartRun`), pytest with the fakes in `tests/fakes/`, typer CLI.

**Spec:** `docs/superpowers/specs/07-2-3-runs-every-run-932f6457.md` (prepended below, verbatim in substance; read it beside this plan).

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green at the end.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` against the real board.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- No new file; nothing in `unlit/bootstrap/` changes; no file under `unlit/modules/workflow/adapters/bundles/` changes.
- Only the three pins below turn; never weaken or delete an assertion:
  - `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order`
  - `tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone`
  - `tests/modules/runs/application/services/test_detach_board_service.py::test_the_board_child_forwards_every_run_argument_to_each_milestone`
- The edits are opaque: no service reads a key of them, checks them or changes them. No validation is added.
- Ruff line length is 140.
- Every test file that uses the edits defines `EDITS = {"name": "task", "remove": ["validate_plan"]}` as a module constant.
- Commit message for every task: `runs: every run service hands the task edits to its preflight` (the body names the pins that turned in that task).

## Review Focus

1. **A resume never takes new edits.** A milestone resume given other edits, or none, keeps the recorded ones; a resume of a run without edits given `EDITS` stays `None` with no key in the dump. Pinned in Task 1 (`test_milestone_preflight_service.py`).
2. **No declaration, no key.** A run with no edits stores no `task_edits` key, through every target, foreground and detached. Pinned in Task 1 (each preflight), Task 2 (`test_a_run_without_task_edits_records_no_task_edits_key` in the milestone run service, `test_a_detached_run_without_task_edits_records_no_task_edits_key` in the detach tests) and Task 3 (controller, all four targets).
3. **The board's child forwards them.** The detached board child hands the edits to each milestone it runs. Pinned in Task 2 (`EVERY_ARGUMENT` of `test_detach_board_service.py`).
4. **A dry run ignores them.** `RUN_ONLY` with the edits previews as without. Pinned in Task 3 (`test_a_dry_run_reads_no_run_only_value`).
5. **The row holds its own copy.** A preflight given a non-`dict` mapping (`types.MappingProxyType(EDITS)`) stores a `dict` equal to it. Pinned in Task 1 (`test_a_card_run_records_a_plain_dict_of_a_read_only_mapping`).

---

## The spec

The spec `docs/superpowers/specs/07-2-3-runs-every-run-932f6457.md`, prepended verbatim (headings demoted one level):

## 07.2.3 runs: every run service hands the task edits to its preflight

Card `932f6457-ec4e-4dbf-97f9-ccc2c06b0394`, a subtask of story S2 (`faa91e53`) of milestone M07. Blocked by 07.2.2
(`5fc544de`, landed as `d9033235`).

### Sources

- **First design** (`git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`):
  section 8, point 1 (line 292: `RunConfig.task_edits` holds the document or `None`, and a `None` is not dumped);
  section 9.2, second bullet (line 340: *"`StartRun.task_edits`, carried by `_arguments` to every run service and
  written by the three preflights into `RunConfig.task_edits`, as 06 carries `checks`"*); section 11, the `runs` row
  (line 408: *"each run service hands the edits to its preflight"*); section 12, row f (line 424: *"`task_edits`
  travels the way `check` landed"*).
- **First plan** (`git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`): Task 8
  (line 569), the threading part: line 592-594 (`_arguments` carries `"task_edits": cmd.task_edits`; every run
  service passes it to its preflight, which writes it into the run's `RunConfig`) and line 610-612 (*"for each of the
  card, story, milestone and board run services, the run row its preflight writes holds the edits given, and holds
  none when none is given (one row added to each service's existing table)"*).
- **Revised design** (`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`): line 172 and
  section 9 line 352 (cards 07.2.2 and 07.2.3 stand and carry a flow as an **opaque mapping**); section 8 line 307 (a
  run has one flow, recorded with the run; a resume keeps it); section 11 line 374 (no declaration, no difference: the
  stored run row is unchanged when there is no `[workflow]` table).
- **Revised plan** (`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`): card 07.2.3 (line
  519) *stands*; "Global Constraints" (line 40), in particular line 52 (a `None` value is left out of `RunConfig`'s
  dump).
- **The path to mirror** (first design section 12 row f): phase 06's commits that threaded `checks`: `bbde19f3`
  (`StartRun.checks`), `54939cff`, `92b1b996`, `48736117`, `93b04947`, `39843171` (`_arguments`, the run services, the
  detached services, the three preflights, the CLI).

### What exists (read in the code, base `d9033235`)

- `RunConfig.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/models.py:178`), dropped from every
  dump when `None` (the serializer at line 187 pops `check` and `task_edits`).
- `RecordedSettings.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/settings.py:99`), filled by
  `new_run_settings` from the profile and by `resumed_run_settings` from the recorded run. So `RunSettled.settings`
  already holds the edits a new run should start with.
- Nothing below the settings carries them: `StartRun` (`unlit/modules/runs/contract/commands.py:46-73`) ends with
  `checks`; `_arguments` (`unlit/modules/runs/application/controller.py:362-374`) ends with `"checks"`; every run
  service, both detached services and the three preflights take `checks: CheckConfig | None = None` and nothing for
  the edits; `unlit/cli/commands/run.py:218` builds `StartRun(..., checks=settled.settings.check)`.
- `BoardPreflightService` takes no `checks`; the board's run rows are written by the milestone preflight it hands each
  milestone to.
- `MilestonePreflightService`'s resume branch (`milestone_preflight_service.py:140-150`) `model_copy`s the loaded
  config, so a resume already keeps the recorded `task_edits`.

### Behavior

The edits are an opaque mapping here: no service reads a key of it, checks it or changes it. Every step below is the
one 06 took for `checks`, put beside it.

#### 1. `StartRun.task_edits` (first design 9.2, line 340)

- A new last field, `task_edits: Mapping[str, object] | None = None`, after `checks`.
- The docstring says what it is (the task edits the run records, or `None` for none) and adds `task_edits` to the list
  of run-only values a dry run does not read.
- A dry run reads it no more than it reads `checks`: a preview with edits equals the preview without.

#### 2. `_arguments` (first plan line 593)

- `_arguments(cmd)` carries `"task_edits": cmd.task_edits`, after `"checks"`. It therefore reaches the card, story,
  milestone and board run services and the three detached starts and the detached board, as `checks` does.

#### 3. The run services and the detached services

Each of these gains a keyword `task_edits: Mapping[str, object] | None = None` beside `checks`, and passes it on
exactly where it passes `checks`:

| Service | Method(s) | Passes it to |
|---|---|---|
| `CardRunService` | `run` | `CardPreflightService.preflight` |
| `StoryRunService` | `run` | `StoryPreflightService.preflight` |
| `MilestoneRunService` | `run`, `run_async` | `MilestonePreflightService.preflight` (fresh branch) |
| `BoardRunService` | `run`, `engine` | each milestone's `run_async`, through the `given` dict |
| `DetachRunService` | `card`, `story`, `milestone` | the matching preflight, as the foreground service does |
| `DetachBoardService` | `run` | `BoardRunService.engine` in the child's body |

A docstring that lists the inputs a service hands on names `task_edits` beside the checker.

#### 4. The three preflights write it into the run row (first design 9.2, line 340)

- `CardPreflightService.preflight`, `StoryPreflightService.preflight` and `MilestonePreflightService.preflight` gain
  `task_edits: Mapping[str, object] | None = None`.
- A fresh run's `RunConfig` is built with `task_edits=None if task_edits is None else dict(task_edits)`: the row holds
  a plain dict equal to the mapping given, not the caller's object.
- With none given, the row's `config.task_edits` is `None` and its JSON dump has no `task_edits` key (already true of
  `RunConfig`; this card proves it end to end through each service).
- `MilestonePreflightService`'s resume does not read `task_edits` and keeps the recorded value, whatever is given, as
  it does for `checks` (first design 8, point 2, line 296; revised design line 307). The docstring says so beside the
  checker.

#### 5. The command line (first plan line 580)

- `unlit/cli/commands/run.py` builds `StartRun(..., task_edits=settled.settings.task_edits)` beside
  `checks=settled.settings.check`, so a new run records the profile's edits. No flag is added; no help text changes.

#### Error paths

None new. The edits are not validated here (validation is `settle`'s, card 07.3.1). Every existing refusal of every
service is unchanged and is raised before anything that touches the edits.

### Contracts that hold (revised design section 11, line 374)

- **No declaration, no difference.** With no `[workflow]` table `settled.settings.task_edits` is `None`, every service
  passes `None`, and the stored run row is byte for byte today's (no `task_edits` key). Nothing under
  `unlit/modules/workflow/adapters/bundles/` changes; no digest, brief, event or help text changes.
- Nothing under `unlit/bootstrap/` changes. Nothing under `tests/scenario/` is touched.
- No new file. No `#` comments; docstrings state the contract only.

### Tests

Written first. Each new row fails on the untouched code (an unexpected keyword `task_edits`, or a row without it) and
passes after. `EDITS = {"name": "task", "remove": ["validate_plan"]}`.

**Integration tier** (`tests/modules/runs/application/services/`, through the fakes in `tests/fakes/`): each is a
service wired to fakes, which is where this repository tests a service (`AGENTS.md`, `docs/project/testing.md`).

| File | Test | Adds |
|---|---|---|
| `test_card_preflight_service.py` | new `test_a_card_run_records_its_task_edits` beside `test_a_card_run_records_its_checker` (line 229) | given `EDITS` → `config.task_edits == EDITS`; none given → `None` and no `task_edits` key in the JSON dump |
| `test_story_preflight_service.py` | new `test_a_story_run_records_its_task_edits` beside line 233 | the same two |
| `test_milestone_preflight_service.py` | new `test_a_fresh_run_records_its_task_edits`, `test_a_resume_keeps_the_recorded_task_edits`, `test_a_resume_of_a_run_without_task_edits_stays_without_them`, beside lines 210-237 | fresh records; a resume given other edits, or none, keeps the recorded ones; a resume of a run without edits given `EDITS` stays `None` with no key in the dump |
| `test_card_run_service.py` | one row `{"task_edits": EDITS} → RunConfig(task_edits=EDITS)` in `test_the_driver_is_built_once_from_the_recorded_started_run` (line 259-271) | the `no-timeout` row (`{} → RunConfig()`) is the "none given" row |
| `test_story_run_service.py` | one row in `test_the_supervisor_is_built_once_from_the_recorded_started_run_row` (line 141-154) | its `defaults` row is the "none given" row |
| `test_milestone_run_service.py` | one row `({"task_edits": EDITS}, {"task_edits": EDITS}, ((), False))` in `test_every_run_input_reaches_the_recorded_run` (line 155-175) | a separate assertion for none given, since `model_dump(include=...)` of a dropped key is `{}`: a new `test_a_run_without_task_edits_records_no_task_edits_key` |
| `test_board_run_service.py` | `test_every_run_argument_reaches_each_milestone` (line 125-150) passes `task_edits=EDITS`; `common` gains `"task_edits": EDITS`; a line `[run.config.task_edits for run in rig.runs()] == [EDITS] * 4` | the forwarding of the board |
| `test_detach_run_service.py` | `EVERY_ARGUMENT` (line 49) gains `"task_edits": EDITS`; `test_every_run_argument_reaches_the_card_preflight` also compares `recorded.config.task_edits`; new `test_a_detached_run_records_its_task_edits_in_the_parent` (card, story, milestone) beside line 224 | the detached starts |
| `test_detach_board_service.py` | `EVERY_ARGUMENT` (line 34) gains `"task_edits": EDITS` | the board child forwards it |

**Integration tier, through the controller** (`tests/modules/runs/application/test_run.py`): the path from `StartRun`
through `_arguments` to the row; the controller is a service, tested the same way.

- `test_the_task_edits_reach_the_recorded_run` (card, story, milestone, board), beside
  `test_the_checker_reaches_the_recorded_run` (line 650).
- `test_the_task_edits_reach_a_detached_run_s_record` (card, story, milestone), beside line 662.
- `test_a_run_without_task_edits_records_no_task_edits_key` (card, story, milestone, board), beside line 674.
- `RUN_ONLY` (line 685) gains `"task_edits": EDITS`, so `test_a_dry_run_reads_no_run_only_value` proves a dry run
  ignores it.

**Unit tier** (`tests/modules/runs/contract/test_commands.py`): the contract's shape is a pure record.

- `FIELDS` gains `"task_edits"` last; the defaults assertion gains `first.task_edits` → `None`.

**Rendering tier** (`tests/cli/commands/test_run.py`): the CLI builds the command from the settled values.

- A new row in `test_the_settled_values_reach_run`: `CARD_ARGS` with
  `RunSettled(ROOT, RecordedSettings(task_edits=EDITS), "main")` sends
  `StartRun(RunCard("c1", "m9"), ROOT, "main", task_edits=EDITS)`, id `task-edits`. The existing rows stay as they
  are: their `RecordedSettings` has no edits and `StartRun`'s default is `None`.

#### Pins that turn

These existing assertions list every field or every argument, so adding one turns them. Each is extended (a key or a
field added), never loosened. Neither card nor plan names them; the commit message names them, as `d9033235` did:

- `tests/modules/runs/contract/test_commands.py::test_start_run_defaults_and_field_order` (`FIELDS`, the defaults).
- `tests/modules/runs/application/services/test_board_run_service.py::test_every_run_argument_reaches_each_milestone`
  (the board's `given` now has a `task_edits` key; `common` gains it).

- `tests/modules/runs/application/services/test_detach_board_service.py::test_the_board_child_forwards_every_run_argument_to_each_milestone`
  (it compares each milestone's whole call with `EVERY_ARGUMENT`, so `EVERY_ARGUMENT` gains `"task_edits": EDITS`).

`EVERY_ARGUMENT` in `test_detach_run_service.py` and `RUN_ONLY` do not turn on their own (the extra key is defaulted);
they are extended so the tests cover the new argument. Any other red test means something is wrong: stop and say so.

### Plan handoff

The planner writes one plan in the writing-plans format, with these constraints copied into its Global Constraints:

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; all three green at the end.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; never `unlit run` or `unlit resume` against the real
  board.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- No new file; nothing in `unlit/bootstrap/` changes; no file under `unlit/modules/workflow/adapters/bundles/` changes.
- Only the three pins above turn; never weaken or delete an assertion.

Suggested tasks (a reviewer could reject one and approve the next):

The order is bottom up: `_arguments` splats its keys into every run service, so it cannot carry `task_edits` before
the services accept it. Each task leaves the suite green.

1. The three preflights record the edits (preflight tests first).
2. Every run service, detached service and the board pass them on (service-table rows, board forwarding, detach tests;
   the two board pins turn here).
3. `StartRun.task_edits`, `_arguments` and the CLI, with the contract test (its pin turns here), the CLI row and the
   controller tests in `test_run.py`.

Commit message (one commit, or one per task with the same prefix):
`runs: every run service hands the task edits to its preflight`.

#### Review Focus seeds

1. **A resume never takes new edits.** A milestone resume given other edits, or none, keeps the recorded ones (the
   milestone preflight tests above).
2. **No declaration, no key.** A run with no edits stores no `task_edits` key, through every target, foreground and
   detached.
3. **The board's child forwards them.** The detached board child hands the edits to each milestone it runs.
4. **A dry run ignores them.** `RUN_ONLY` with the edits previews as without.
5. **The row holds its own copy.** A preflight given a non-`dict` mapping (for example `types.MappingProxyType(EDITS)`)
   stores a `dict` equal to it; a test in `test_card_preflight_service.py` pins it.

### Out of scope

- The digests (`WorkflowSteps.workflow_digests`, first design 9.2 line 345) and `RunFlagsService.settle`'s refusal of
  malformed edits (line 352): card 07.3.1.
- The walker handing the edits to the walk (line 360): card 07.3.2.
- `--workflow NAME` and choosing a flow (revised design section 8): card 07.3.6.
- The settings and `RunConfig.task_edits` themselves: card 07.2.2, landed.
- `IntegrationService` and `MilestoneEngineService`: Integrate is not a flow (revised design section 15); they read no
  edits.
- Resume commands and relaunch lines: no resume caller passes `checks` and none passes `task_edits`.
- Anything in `unlit/bootstrap/`, `tests/scenario/`, `docs/roadmap.html`, or a `[workflow]` table in this
  repository's `unlit.toml`.

---

## File map

Modified, never created:

| File | Responsibility of the change |
|---|---|
| `unlit/modules/runs/application/services/card_preflight_service.py` | accept and record `task_edits` |
| `unlit/modules/runs/application/services/story_preflight_service.py` | accept and record `task_edits` |
| `unlit/modules/runs/application/services/milestone_preflight_service.py` | accept and record `task_edits` on a fresh run; resume keeps the recorded |
| `unlit/modules/runs/application/services/card_run_service.py` | pass it to the card preflight |
| `unlit/modules/runs/application/services/story_run_service.py` | pass it to the story preflight |
| `unlit/modules/runs/application/services/milestone_run_service.py` | `run` → `run_async` → preflight |
| `unlit/modules/runs/application/services/board_run_service.py` | `run` → `engine` → `given` |
| `unlit/modules/runs/application/services/detach_run_service.py` | `card`/`story`/`milestone` → preflights |
| `unlit/modules/runs/application/services/detach_board_service.py` | child body → `BoardRunService.engine` |
| `unlit/modules/runs/contract/commands.py` | `StartRun.task_edits` |
| `unlit/modules/runs/application/controller.py` | `_arguments` carries it |
| `unlit/cli/commands/run.py` | `StartRun(..., task_edits=settled.settings.task_edits)` |
| tests: the matching test files named in each task | |

---

### Task 1: The three preflights record the edits

**Files:**
- Modify: `unlit/modules/runs/application/services/card_preflight_service.py:30-66,119-128`
- Modify: `unlit/modules/runs/application/services/story_preflight_service.py:37-72,95-106`
- Modify: `unlit/modules/runs/application/services/milestone_preflight_service.py:50-92,127-137`
- Test: `tests/modules/runs/application/services/test_card_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_story_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_milestone_preflight_service.py`

**Interfaces:**
- Consumes: `RunConfig.task_edits: dict[str, Any] | None = None` (`unlit/modules/runs/domain/models.py:178`), already dropped from every dump when `None`.
- Produces: a keyword `task_edits: Mapping[str, object] | None = None` on `CardPreflightService.preflight`, `StoryPreflightService.preflight` and `MilestonePreflightService.preflight`, placed right after `checks` (in the milestone preflight: after `checks`, before `harness_override`). Task 2 passes it by keyword.

- [ ] **Step 1: Write the failing card preflight tests**

In `tests/modules/runs/application/services/test_card_preflight_service.py`, add `from types import MappingProxyType` to the stdlib imports (after `from pathlib import Path`):

```python
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from types import MappingProxyType
```

Add the constant after `CHECK = ...` (line 46):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

Add right after `test_a_card_run_records_its_checker` (ends line 235):

```python
def test_a_card_run_records_its_task_edits():
    rig = a_rig()

    pre = rig.run(task_edits=EDITS)
    default = rig.run()

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json")["config"]


def test_a_card_run_records_a_plain_dict_of_a_read_only_mapping():
    pre = a_rig().run(task_edits=MappingProxyType(EDITS))

    edits = pre.run_record.config.task_edits
    assert (type(edits), edits) == (dict, EDITS)
```

- [ ] **Step 2: Write the failing story preflight test**

In `tests/modules/runs/application/services/test_story_preflight_service.py`, add after `CHECK = ...` (line 54):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

Add right after `test_a_story_run_records_its_checker`:

```python
def test_a_story_run_records_its_task_edits():
    rig = a_seeded_rig()

    pre = rig.run(task_edits=EDITS)
    default = rig.run()

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]
```

- [ ] **Step 3: Write the failing milestone preflight tests**

In `tests/modules/runs/application/services/test_milestone_preflight_service.py`, add after `OTHER = ...` (line 53):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
OTHER_EDITS = {"name": "task", "remove": ["review"]}
```

Add right after `test_a_resume_of_a_run_without_a_checker_stays_without_one` (ends line 236):

```python
def test_a_fresh_run_records_its_task_edits():
    rig = a_seeded_rig()

    pre = rig.fresh(task_edits=EDITS)
    default = rig.fresh()

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_keeps_the_recorded_task_edits():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(task_edits=EDITS))

    given = rig.resume(task_edits=OTHER_EDITS)
    omitted = rig.resume()

    assert (given.run_record.config.task_edits, omitted.run_record.config.task_edits) == (EDITS, EDITS)


def test_a_resume_of_a_run_without_task_edits_stays_without_them():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())

    pre = rig.resume(task_edits=EDITS)

    assert pre.run_record.config.task_edits is None
    assert "task_edits" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]
```

- [ ] **Step 4: Run the new tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/services/test_story_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py -k "task_edits or read_only_mapping"
```
Expected: 6 FAIL with `TypeError: ...preflight() got an unexpected keyword argument 'task_edits'`. (`test_a_resume_keeps_the_recorded_task_edits` fails on the `given` call, before `omitted`.)

- [ ] **Step 5: Implement the card preflight**

In `unlit/modules/runs/application/services/card_preflight_service.py`, the signature (lines 43-45) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> CardPreflight:
```

The docstring paragraph at lines 59-66 becomes:

```python
        A run it does not refuse reads the board three times, each in `root`: the card, its parent and its parent's
        parent. It then reads the clock once for the run's id, minted from the card's id, and answers the card's task branch
        `<branch_prefix>/task-<stem>`, its worktree under `root`, the claim `card:<card_id>`, and three `started`
        records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning, harness timeouts, limit wait, checker (`None` when `checks` is not given) and task edits
        (a `dict` equal to `task_edits`, `None` when it is not given), every other knob its default), the parent's story
        row at level 0 whose tip is the card's branch, and the card's subtask row on that branch, from `base_branch`, in
        that worktree.
        """
```

The `RunConfig(...)` (lines 119-128) becomes:

```python
                config=RunConfig(
                    verify=list(commands),
                    allow_no_verification=allow_no_verification,
                    launcher="direct" if launcher is None else launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=dict(harness_timeouts or {}),
                    max_limit_wait_hours=max_limit_wait_hours,
                    check=checks,
                    task_edits=None if task_edits is None else dict(task_edits),
                ),
```

`Mapping` is already imported (`from collections.abc import Mapping, Sequence`).

- [ ] **Step 6: Implement the story preflight**

In `unlit/modules/runs/application/services/story_preflight_service.py`, the signature (lines 50-52) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> MilestonePreflight:
```

The docstring lines 67-72 (from `its record: a \`started\` milestone run ...` to the closing `"""`) become:

```python
        its record: a `started` milestone run of the story's milestone, one story at a time, its `story_id` the story,
        with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit wait, checker
        (`None` when `checks` is not given) and task edits (a `dict` equal to `task_edits`, `None` when it is not
        given). The plan holds the story last, after the done direct blockers whose tip is a local branch; a story out
        of play plans nothing and one with nothing left to run plans no wave, and neither is refused. `resumed` is `None`.
        """
```

The `RunConfig(...)` (lines 95-106) becomes:

```python
            config=RunConfig(
                max_concurrent_stories=1,
                story_id=match.story.id,
                verify=list(commands),
                allow_no_verification=allow_no_verification,
                launcher="direct" if launcher is None else launcher,
                isolation_warning=isolation_warning,
                harness_timeout=harness_timeout,
                harness_timeouts=dict(harness_timeouts or {}),
                max_limit_wait_hours=max_limit_wait_hours,
                check=checks,
                task_edits=None if task_edits is None else dict(task_edits),
            ),
```

- [ ] **Step 7: Implement the milestone preflight**

In `unlit/modules/runs/application/services/milestone_preflight_service.py`, the signature (lines 65-68) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
    ) -> MilestonePreflight:
```

The docstring paragraph at lines 84-92 becomes:

```python
        A fresh run then refreshes git once, its only side effect, letting `RepositoryBusyError` and
        `WorkflowStepError` propagate with the clock unread, then reads the clock once for its id and its record:
        `started`, with the given suite, opt-out, launcher (`direct` when `None`), warning, harness timeouts, limit
        wait, checker (`None` when `checks` is not given) and task edits (a `dict` equal to `task_edits`, `None` when
        it is not given); `harness_override` is not read. A resume runs no git and reads no clock: its record is the
        loaded run with `harness_override` applied, `started`, stamped with its milestone's id, the given suite and
        opt-out, and the given launcher and warning only when `launcher` is not `None`; `max_limit_wait_hours`,
        `checks` and `task_edits` are not read on a resume, the loaded run's limit wait, checker and task edits are
        kept. `resumed` is the loaded run, unchanged.
        """
```

The fresh branch's `RunConfig(...)` (lines 127-137) becomes:

```python
                config=RunConfig(
                    max_concurrent_stories=max_concurrent,
                    verify=list(commands),
                    allow_no_verification=allow_no_verification,
                    launcher="direct" if launcher is None else launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=dict(harness_timeouts or {}),
                    max_limit_wait_hours=max_limit_wait_hours,
                    check=checks,
                    task_edits=None if task_edits is None else dict(task_edits),
                ),
```

The resume branch (lines 140-150) is not touched: its `model_copy` keeps the recorded `task_edits`.

- [ ] **Step 8: Run the preflight test files to verify they pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_preflight_service.py tests/modules/runs/application/services/test_story_preflight_service.py tests/modules/runs/application/services/test_milestone_preflight_service.py
```
Expected: all PASS.

- [ ] **Step 9: Run the full suite and lint**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all green; no existing test turned.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/application/services/card_preflight_service.py \
        unlit/modules/runs/application/services/story_preflight_service.py \
        unlit/modules/runs/application/services/milestone_preflight_service.py \
        tests/modules/runs/application/services/test_card_preflight_service.py \
        tests/modules/runs/application/services/test_story_preflight_service.py \
        tests/modules/runs/application/services/test_milestone_preflight_service.py
git commit -m "runs: every run service hands the task edits to its preflight

The three preflights record the task edits in a fresh run's config; a milestone resume keeps the recorded ones.
No existing test turned."
```

---

### Task 2: Every run service, detached service and the board pass the edits on

**Files:**
- Modify: `unlit/modules/runs/application/services/card_run_service.py:41-86`
- Modify: `unlit/modules/runs/application/services/story_run_service.py:18-56`
- Modify: `unlit/modules/runs/application/services/milestone_run_service.py:24-124`
- Modify: `unlit/modules/runs/application/services/board_run_service.py:28-109`
- Modify: `unlit/modules/runs/application/services/detach_run_service.py:44-179`
- Modify: `unlit/modules/runs/application/services/detach_board_service.py:29-77`
- Test: `tests/modules/runs/application/services/test_card_run_service.py`
- Test: `tests/modules/runs/application/services/test_story_run_service.py`
- Test: `tests/modules/runs/application/services/test_milestone_run_service.py`
- Test: `tests/modules/runs/application/services/test_board_run_service.py`
- Test: `tests/modules/runs/application/services/test_detach_run_service.py`
- Test: `tests/modules/runs/application/services/test_detach_board_service.py`

**Interfaces:**
- Consumes (Task 1): `CardPreflightService.preflight(..., task_edits=...)`, `StoryPreflightService.preflight(..., task_edits=...)`, `MilestonePreflightService.preflight(..., task_edits=...)`.
- Produces: a keyword `task_edits: Mapping[str, object] | None = None` right after `checks` on `CardRunService.run`, `StoryRunService.run`, `MilestoneRunService.run` and `run_async` (before `harness_override`), `BoardRunService.run` and `engine`, `DetachRunService.card`/`story`/`milestone`, `DetachBoardService.run`. Task 3's `_arguments` splats a `"task_edits"` key into every one of them.

- [ ] **Step 1: Write the failing card run service row**

In `tests/modules/runs/application/services/test_card_run_service.py`, add after `CHECK = ...` (line 56):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

In the parametrize of `test_the_driver_is_built_once_from_the_recorded_started_run`, after the `checker` row, add:

```python
    pytest.param({"task_edits": EDITS}, RunConfig(task_edits=EDITS), id="task-edits"),
```

(The existing `no-timeout` row, `{} → RunConfig()`, is the "none given" row.)

- [ ] **Step 2: Write the failing story run service row**

In `tests/modules/runs/application/services/test_story_run_service.py`, add after `CHECK = ...` (line 29):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

In the parametrize of `test_the_supervisor_is_built_once_from_the_recorded_started_run_row`, after the `checker` row, add:

```python
    pytest.param({"task_edits": EDITS}, RunConfig(max_concurrent_stories=1, story_id=A, task_edits=EDITS),
                 id="task-edits"),
```

- [ ] **Step 3: Write the failing milestone run service tests**

In `tests/modules/runs/application/services/test_milestone_run_service.py`, add after `CHECK = ...` (line 44):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

In the parametrize of `test_every_run_input_reaches_the_recorded_run`, after the `checker` row, add:

```python
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, ((), False), id="task-edits"),
```

Right after `test_every_run_input_reaches_the_recorded_run`, add:

```python
def test_a_run_without_task_edits_records_no_task_edits_key():
    rig = a_milestone_rig()

    rig.run_milestone()

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)
```

(`a_milestone_rig` is already imported from `story_rig` in this file; confirm with `grep -n a_milestone_rig tests/modules/runs/application/services/test_milestone_run_service.py` and add it to the `story_rig` import list if it is missing.)

- [ ] **Step 4: Turn the board pin**

In `tests/modules/runs/application/services/test_board_run_service.py`, add after `CHECK = ...` (line 24):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

Replace `test_every_run_argument_reaches_each_milestone` (lines 125-150) with:

```python
def test_every_run_argument_reaches_each_milestone():
    rig = a_board((901, ()), (902, (901,)))
    milestones = RecordingMilestones(rig.milestone_runs().run_async)

    payload = run_board(
        rig, milestones, max_concurrent=3, commands=["uv run pytest"], allow_no_verification=True, launcher="bwrap",
        isolation_warning="bwrap is old", harness_timeout=600.0, harness_timeouts={"review": 900.0},
        max_limit_wait_hours=6.0, checks=CHECK, task_edits=EDITS,
    )

    common = {
        "root": ROOT, "commands": ["uv run pytest"], "allow_no_verification": True, "launcher": "bwrap",
        "isolation_warning": "bwrap is old", "max_concurrent": 3, "harness_timeout": 600.0,
        "harness_timeouts": {"review": 900.0}, "max_limit_wait_hours": 6.0, "checks": CHECK, "task_edits": EDITS,
    }
    called = {milestone: {key: value for key, value in given.items() if key != "slots"}
              for milestone, given in milestones.calls.items()}
    assert (statuses(payload), called) == (
        [(M1, "done"), (M2, "done")],
        {
            M1: {**common, "base_branch": "main", "branch_prefix": board_prefix(901)},
            M2: {**common, "base_branch": f"{board_prefix(901)}-integrate", "branch_prefix": board_prefix(902)},
        },
    )
    assert [(run.config.launcher, run.config.isolation_warning) for run in rig.runs()] == [("bwrap", "bwrap is old")] * 4
    assert [run.config.check for run in rig.runs()] == [CHECK] * 4
    assert [run.config.task_edits for run in rig.runs()] == [EDITS] * 4
```

(Only `task_edits=EDITS` in the call, `"task_edits": EDITS` in `common` and the last assertion are new.)

- [ ] **Step 5: Extend the detach run service tests**

In `tests/modules/runs/application/services/test_detach_run_service.py`, add after `CHECK = ...` (line 48):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

`EVERY_ARGUMENT` (line 49) becomes:

```python
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "isolation unavailable: bwrap not found; running direct",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}
```

The assertion of `test_every_run_argument_reaches_the_card_preflight` becomes:

```python
    recorded = rig.runs()[0]
    assert (
        recorded, recorded.config.launcher, recorded.config.verify, recorded.config.harness_timeouts,
        recorded.config.max_limit_wait_hours, recorded.config.check, recorded.config.task_edits,
    ) == (foreground.runs()[0], "bwrap", ["uv run pytest"], {"review": 900.0}, 6.0, CHECK, EDITS)
```

Right after `test_a_detached_run_records_its_checker_in_the_parent`, add:

```python
@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig, task_edits=EDITS), id="card"),
    pytest.param(lambda rig: detach_story(rig, task_edits=EDITS), id="story"),
    pytest.param(lambda rig: detach_milestone(rig, task_edits=EDITS), id="milestone"),
])
def test_a_detached_run_records_its_task_edits_in_the_parent(detach):
    rig = a_milestone_rig()

    detach(rig)

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("detach", [
    pytest.param(lambda rig: detach_card(rig), id="card"),
    pytest.param(lambda rig: detach_story(rig), id="story"),
    pytest.param(lambda rig: detach_milestone(rig), id="milestone"),
])
def test_a_detached_run_without_task_edits_records_no_task_edits_key(detach):
    rig = a_milestone_rig()

    detach(rig)

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)
```

- [ ] **Step 6: Turn the detached board pin**

In `tests/modules/runs/application/services/test_detach_board_service.py`, add after `CHECK = ...` (line 33):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

`EVERY_ARGUMENT` (line 34) becomes:

```python
EVERY_ARGUMENT: dict[str, Any] = {
    "commands": ["uv run pytest"],
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "bwrap is old",
    "harness_timeout": 600.0,
    "harness_timeouts": {"review": 900.0},
    "max_limit_wait_hours": 6.0,
    "checks": CHECK,
    "task_edits": EDITS,
}
```

`test_the_board_child_forwards_every_run_argument_to_each_milestone` is unchanged: its `common` spreads `EVERY_ARGUMENT`, so it now also proves the child forwards the edits.

- [ ] **Step 7: Run the service tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/test_card_run_service.py tests/modules/runs/application/services/test_story_run_service.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/test_board_run_service.py tests/modules/runs/application/services/test_detach_run_service.py tests/modules/runs/application/services/test_detach_board_service.py
```
Expected: FAIL with `TypeError: ... got an unexpected keyword argument 'task_edits'` in the new rows, in `test_every_run_argument_reaches_each_milestone`, `test_every_run_argument_reaches_the_card_preflight`, every test that passes `EVERY_ARGUMENT` in the two detach files, and the detached `task_edits` test. The two "no key" tests (`test_a_run_without_task_edits_records_no_task_edits_key`, `test_a_detached_run_without_task_edits_records_no_task_edits_key`) already pass; they are guards, not RED rows.

- [ ] **Step 8: Implement `CardRunService.run`**

In `unlit/modules/runs/application/services/card_run_service.py`, the signature tail (lines 54-56) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

The preflight call (lines 73-86) becomes:

```python
        pre = self._preflight.preflight(
            card_id,
            root=root,
            branch_prefix=branch_prefix,
            base_branch=base_branch,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

- [ ] **Step 9: Implement `StoryRunService.run`**

In `unlit/modules/runs/application/services/story_run_service.py`, the signature tail (lines 31-33) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

In the docstring, line 38 `suite, opt-out, launcher, warning, harness timeouts, limit wait and checker; the engine's refusals and` and its paragraph become:

```python
        The story preflight's refusals propagate unchanged, nothing held, recorded, built or driven. The run is a
        `milestone` run of the story's milestone, one lane at a time, its `story_id` the story, recorded with the given
        suite, opt-out, launcher, warning, harness timeouts, limit wait, checker and task edits; the engine's refusals
        and exceptions propagate unchanged. A clean run is recorded `done` and reports `done_payload`'s shape with no
        `integrated` key; a story with nothing left to run reports the same with no level and nothing driven. A pause,
        a cancel and an escalation report as a milestone run's do.
        """
```

The preflight call (lines 43-56) becomes:

```python
        pre = self._preflight.preflight(
            story,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

- [ ] **Step 10: Implement `MilestoneRunService.run` and `run_async`**

In `unlit/modules/runs/application/services/milestone_run_service.py`, in `run`, lines 39-42 become:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
    ) -> dict[str, Any]:
```

and the `asyncio.run(self.run_async(...))` call (lines 56-72) becomes:

```python
        return asyncio.run(self.run_async(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            max_concurrent=max_concurrent,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
            harness_override=harness_override,
        ))
```

In `run_async`, lines 89-93 become:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
        harness_override: HarnessOverride | None = None,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
```

and the `partial(...)` (lines 107-124) becomes:

```python
        preflight = partial(
            self._preflight.preflight,
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            resume_run_id=resume_run_id,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
            harness_override=harness_override,
        )
```

The docstrings already say "Every argument but `slots` reaches the milestone preflight unchanged"; no change.

- [ ] **Step 11: Implement `BoardRunService.run` and `engine`**

In `unlit/modules/runs/application/services/board_run_service.py`, `run`'s signature tail (lines 41-43) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

its `self.engine(...)` call (lines 53-63) becomes:

```python
        return self.engine(
            pre,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

`engine`'s signature tail (lines 75-77) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

and `given` (lines 99-109) becomes:

```python
        given: dict[str, Any] = {
            "commands": commands,
            "allow_no_verification": allow_no_verification,
            "launcher": launcher,
            "isolation_warning": isolation_warning,
            "max_concurrent": pre.max_concurrent,
            "harness_timeout": harness_timeout,
            "harness_timeouts": harness_timeouts,
            "max_limit_wait_hours": max_limit_wait_hours,
            "checks": checks,
            "task_edits": task_edits,
        }
```

- [ ] **Step 12: Implement `DetachRunService`**

In `unlit/modules/runs/application/services/detach_run_service.py`, in each of `card` (lines 57-59), `story` (lines 109-111) and `milestone` (lines 148-150), the signature tail becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

In `card`, the preflight call (lines 70-83) becomes:

```python
        pre = self._card_preflight.preflight(
            card_id,
            root=root,
            branch_prefix=branch_prefix,
            base_branch=base_branch,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

In `story`, the preflight call (lines 118-131) becomes:

```python
        pre = self._story_preflight.preflight(
            story,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

In `milestone`, the preflight call (lines 165-179) becomes:

```python
        pre = self._milestone_preflight.preflight(
            milestone,
            root=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=max_concurrent,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
```

The docstrings say "runs with every argument"; no change.

- [ ] **Step 13: Implement `DetachBoardService.run`**

In `unlit/modules/runs/application/services/detach_board_service.py`, the signature tail (lines 42-44) becomes:

```python
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
```

and the engine call in `body` (lines 67-77) becomes:

```python
                payload = self._boards.engine(
                    pre,
                    commands=commands,
                    allow_no_verification=allow_no_verification,
                    launcher=launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=harness_timeouts,
                    max_limit_wait_hours=max_limit_wait_hours,
                    checks=checks,
                    task_edits=task_edits,
                )
```

- [ ] **Step 14: Run the service tests to verify they pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/application/services/
```
Expected: all PASS.

- [ ] **Step 15: Run the full suite and lint**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all green. If any test other than the two board pins turned red before Step 8, stop and report it.

- [ ] **Step 16: Commit**

```bash
git add unlit/modules/runs/application/services/card_run_service.py \
        unlit/modules/runs/application/services/story_run_service.py \
        unlit/modules/runs/application/services/milestone_run_service.py \
        unlit/modules/runs/application/services/board_run_service.py \
        unlit/modules/runs/application/services/detach_run_service.py \
        unlit/modules/runs/application/services/detach_board_service.py \
        tests/modules/runs/application/services/test_card_run_service.py \
        tests/modules/runs/application/services/test_story_run_service.py \
        tests/modules/runs/application/services/test_milestone_run_service.py \
        tests/modules/runs/application/services/test_board_run_service.py \
        tests/modules/runs/application/services/test_detach_run_service.py \
        tests/modules/runs/application/services/test_detach_board_service.py
git commit -m "runs: every run service hands the task edits to its preflight

Every run service, the detached services and the board pass the task edits on beside the checker.

Two pins turned, each only by adding the new key:
test_board_run_service.py::test_every_run_argument_reaches_each_milestone gains task_edits in the call and in common;
test_detach_board_service.py::test_the_board_child_forwards_every_run_argument_to_each_milestone turns through
EVERY_ARGUMENT, which gains task_edits. Each lists every run argument, so the new one turns it."
```

---

### Task 3: `StartRun.task_edits`, `_arguments` and the CLI

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py:46-73`
- Modify: `unlit/modules/runs/application/controller.py:362-374`
- Modify: `unlit/cli/commands/run.py:207-221`
- Test: `tests/modules/runs/contract/test_commands.py:21-32`
- Test: `tests/modules/runs/application/test_run.py` (beside lines 650-695)
- Test: `tests/cli/commands/test_run.py:169-189`

**Interfaces:**
- Consumes (Task 2): every run service and detached service accepts `task_edits=` by keyword.
- Consumes (landed 07.2.2): `RecordedSettings.task_edits: dict[str, Any] | None` (`unlit/modules/runs/domain/settings.py:99`), exported from `unlit.modules.runs.contract` as `RecordedSettings`.
- Produces: `StartRun.task_edits: Mapping[str, object] | None = None`, the last field; `_arguments(cmd)["task_edits"]`.

- [ ] **Step 1: Turn the contract pin**

In `tests/modules/runs/contract/test_commands.py`, lines 21-32 become:

```python
FIELDS = ["target", "root", "base_branch", "commands", "allow_no_verification", "launcher", "isolation_warning",
          "harness_timeout", "harness_timeouts", "detach", "dry_run", "max_limit_wait_hours", "checks", "task_edits"]


def test_start_run_defaults_and_field_order():
    first, second = StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main"), StartRun(RunCard("c1", "m1"), Path("/abs/repo"), "main")

    assert [each.name for each in dataclasses.fields(StartRun)] == FIELDS
    assert (first.commands, first.allow_no_verification, first.launcher, first.isolation_warning, first.harness_timeout,
            first.harness_timeouts, first.detach, first.dry_run, first.max_limit_wait_hours, first.checks,
            first.task_edits) == (
        (), False, None, None, None, {}, False, False, 0.0, None, None,
    )
    assert first.harness_timeouts is not second.harness_timeouts
```

- [ ] **Step 2: Write the failing controller tests**

In `tests/modules/runs/application/test_run.py`, add after `CHECK = ...` (line 349):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

Right after `test_a_run_without_a_checker_records_no_check_key` (ends line 682), add:

```python
@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_the_task_edits_reach_the_recorded_run(given, target):
    rig = given()

    controller(rig).run(start(target, task_edits=EDITS))

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
])
def test_the_task_edits_reach_a_detached_run_s_record(given, target):
    rig = given()

    controller(rig).run(start(target, task_edits=EDITS, detach=True))

    assert rig.runs()[0].config.task_edits == EDITS


@pytest.mark.parametrize("given, target", [
    pytest.param(a_rig, RunCard(A1, PREFIX), id="card"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_one_milestone_board, RunBoard(), id="board"),
])
def test_a_run_without_task_edits_records_no_task_edits_key(given, target):
    rig = given()

    controller(rig).run(start(target))

    config = rig.runs()[0].config
    assert (config.task_edits, "task_edits" in config.model_dump(mode="json")) == (None, False)
```

`RUN_ONLY` (line 685) becomes:

```python
RUN_ONLY = {
    "commands": ("pytest",),
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "weak",
    "harness_timeout": 60.0,
    "harness_timeouts": {"review": 90.0},
    "checks": CHECK,
    "task_edits": EDITS,
}
```

- [ ] **Step 3: Write the failing CLI row**

In `tests/cli/commands/test_run.py`, add after `CHECK = ...` (line 46):

```python
EDITS = {"name": "task", "remove": ["validate_plan"]}
```

In the parametrize of `test_the_settled_values_reach_run`, after the `checker-with-detach` row (line 188), add:

```python
    pytest.param(CARD_ARGS, RunSettled(ROOT, RecordedSettings(task_edits=EDITS), "main"),
                 StartRun(RunCard("c1", "m9"), ROOT, "main", task_edits=EDITS), id="task-edits"),
```

- [ ] **Step 4: Run the new tests to verify they fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/contract/test_commands.py tests/modules/runs/application/test_run.py tests/cli/commands/test_run.py -k "start_run_defaults or task_edits or run_only_value or settled_values_reach_run"
```
Expected: `test_start_run_defaults_and_field_order` FAILs on the field list; `test_the_task_edits_reach_*`, `test_a_dry_run_reads_no_run_only_value` and the CLI `task-edits` row FAIL with `TypeError: StartRun.__init__() got an unexpected keyword argument 'task_edits'`. `test_a_run_without_task_edits_records_no_task_edits_key` passes already (a guard).

- [ ] **Step 5: Add `StartRun.task_edits`**

In `unlit/modules/runs/contract/commands.py`, the `StartRun` docstring and fields (lines 46-73) become:

```python
@dataclass(frozen=True)
class StartRun:
    """Start one fresh run of the target's kind in the repository at `root`, an absolute path, from `base_branch`.

    Every value is already resolved: nothing is read from a profile and no default is derived. `commands` is the
    verification suite and `allow_no_verification` lets an empty suite pass; `launcher` contains each agent (`direct`
    when `None`), `isolation_warning` says why it is weaker than asked, or is `None`; `harness_timeout` is the default
    attempt timeout in seconds, or `None`, and `harness_timeouts` its overrides per phase name;
    `max_limit_wait_hours` is the longest wait for a usage-limit reset, in hours, that the run records, and 0 never
    waits; `checks` is the checker the run records, or `None` for none; `task_edits` is the task edits the run
    records, or `None` for none. With `detach`, a fresh run's engine runs in a detached child and the start answers
    at once. With `dry_run`, nothing runs and nothing is written: the answer is a preview of the target's run, and
    every run-only value (`commands`, `allow_no_verification`, `launcher`, `isolation_warning`, `harness_timeout`,
    `harness_timeouts`, `max_limit_wait_hours`, `checks`, `task_edits`) is not read.
    """

    target: RunCard | RunStory | RunMilestone | RunBoard
    root: Path
    base_branch: str
    commands: tuple[str, ...] = ()
    allow_no_verification: bool = False
    launcher: Launcher | None = None
    isolation_warning: str | None = None
    harness_timeout: float | None = None
    harness_timeouts: Mapping[str, float] = field(default_factory=dict)
    detach: bool = False
    dry_run: bool = False
    max_limit_wait_hours: float = 0.0
    checks: CheckConfig | None = None
    task_edits: Mapping[str, object] | None = None
```

`Mapping` is already imported in this file (it types `harness_timeouts`).

- [ ] **Step 6: Carry it in `_arguments`**

In `unlit/modules/runs/application/controller.py`, `_arguments` (lines 362-374) becomes:

```python
def _arguments(cmd: StartRun) -> dict[str, Any]:
    return {
        "root": cmd.root,
        "base_branch": cmd.base_branch,
        "commands": cmd.commands,
        "allow_no_verification": cmd.allow_no_verification,
        "launcher": cmd.launcher,
        "isolation_warning": cmd.isolation_warning,
        "harness_timeout": cmd.harness_timeout,
        "harness_timeouts": cmd.harness_timeouts,
        "max_limit_wait_hours": cmd.max_limit_wait_hours,
        "checks": cmd.checks,
        "task_edits": cmd.task_edits,
    }
```

The dry-run path (`_previewed`) does not call `_arguments`: only `_started` and `_detach` do, so the preview reads no edits.

- [ ] **Step 7: The CLI hands the settled edits on**

In `unlit/cli/commands/run.py`, the `StartRun(...)` (lines 207-221) becomes:

```python
            start = StartRun(
                target,
                settled.root,
                settled.base_branch,
                commands=settled.settings.verify,
                allow_no_verification=allow_no_verification,
                launcher=settled.launcher,
                isolation_warning=settled.isolation_warning,
                harness_timeout=settled.settings.harness_timeout,
                harness_timeouts=settled.settings.harness_timeouts,
                max_limit_wait_hours=settled.settings.max_limit_wait_hours,
                checks=settled.settings.check,
                task_edits=settled.settings.task_edits,
                detach=detach,
                dry_run=dry_run,
            )
```

No flag and no help text is added.

- [ ] **Step 8: Run the tests to verify they pass**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/runs/contract/test_commands.py tests/modules/runs/application/test_run.py tests/cli/commands/test_run.py
```
Expected: all PASS.

- [ ] **Step 9: Run the three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all three green. Confirm nothing outside the files of this plan changed: `git status --short` lists only the three files of this task plus their three tests.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/contract/commands.py \
        unlit/modules/runs/application/controller.py \
        unlit/cli/commands/run.py \
        tests/modules/runs/contract/test_commands.py \
        tests/modules/runs/application/test_run.py \
        tests/cli/commands/test_run.py
git commit -m "runs: every run service hands the task edits to its preflight

StartRun carries the task edits, _arguments hands them to every run service, and the command line passes the
settled ones.

One pin turned, only by adding the new field:
test_commands.py::test_start_run_defaults_and_field_order gains task_edits last in FIELDS and None among the
defaults. It lists every field of StartRun, so the new one turns it."
```

---

## Self-review (done)

- **Spec coverage.** Behavior 1 (`StartRun`) → Task 3 Step 5; 2 (`_arguments`) → Task 3 Step 6; 3 (run and detached services, the table row by row) → Task 2 Steps 8-13; 4 (preflights, `dict` copy, no key, resume keeps) → Task 1; 5 (CLI) → Task 3 Step 7. Every test row of the spec's tables is in a task: preflights (Task 1), card/story/milestone/board/detach/detach-board service rows (Task 2), controller tests and `RUN_ONLY` (Task 3), contract `FIELDS` (Task 3), CLI row `task-edits` (Task 3). The three pins turn in the tasks the spec names.
- **Placeholders.** None; every code step shows the code.
- **Type consistency.** `task_edits: Mapping[str, object] | None = None` everywhere above the row; `RunConfig(task_edits=None if task_edits is None else dict(task_edits))` in each preflight; `EDITS` is the same literal in every test file.
- **Review Focus.** Each of the five lines has its test in the owning task (named in the section above).
<!-- task-pipeline: validated -->
