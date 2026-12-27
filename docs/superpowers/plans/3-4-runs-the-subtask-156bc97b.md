# 3.4 runs: the subtask walker moves to runs' adapters — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `WorkflowSubtaskWalker` moves from `unlit/bootstrap/` to `unlit/modules/runs/adapters/` unchanged, and gets its
first unit test, `tests/modules/runs/adapters/test_workflow_subtask_walker.py`.

**Architecture:** a pure `git mv` of one file plus two one-line import edits (`unlit/bootstrap/app.py`, the child script
`_EDITED_WALKS` in `tests/acceptance/test_composition.py`). The new unit test hands the walker a private stub
(`_Answering`) that answers a fixed `WalkSubtaskResult` and keeps every `WalkSubtask` it was sent, and asserts the port's
answer or the raised error with its fields, and the command sent.

**Tech Stack:** Python 3.13, pytest, pydantic, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/3-4-runs-the-subtask-156bc97b.md` (copied in full below, under "The spec").

The test code below was run before this plan was written, against the walker at its current path (only the import line
differed): 37 passed in 0.26 s; 265 lines.

## Global Constraints

- Gates, all three green on this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`; a pure rename counts 0). This card: about 267.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Move with `git mv`, same file name, same class name; the moved file's content does not change at all (body,
  docstring, imports).
- No behaviour change: an existing assertion that turns red is a mistake to find, never a test to change.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`,
  `tests/fakes/` are not touched.
- The unit test imports neither `unlit.bootstrap` nor any module's controller, nor `tests/fakes/`; it writes no file
  (plain `Path` values only).
- Never set `TMPDIR` to `/tmp` or `/dev/shm`.
- Every commit carries this card's `Plan-Hash` trailer: the value of the trailer on the commit that adds this plan.

## Review Focus

1. A `WalkBusy` mapped to the wrong `kind`, or its message wrapped twice: `str(error)` must be
   `StoreBusyError: <message>` exactly once. Pinned by `test_a_refusal_busy_store_or_mismatch_raises_its_error`
   (compares `type`, `str` and `vars` of the error).
2. A checkpoint with no saved time that still sends a command: `asked` must stay `[]`. Pinned by
   `test_a_checkpoint_with_no_saved_time_is_refused_before_anything_is_sent`.
3. A harness map whose values stay runs' `HarnessAssignment` (same fields): pinned by the `type(each)` assertion in
   `test_each_walk_sends_the_run_place_and_agent_settings`.
4. `check_commands`/`protected` sent as lists, or reordered: the tuple equality in
   `test_task_and_repair_carry_the_checker_and_the_flow` fails on a list (`("a",) != ["a"]`) and on a swapped order
   (the run's commands are `["ruff check", "pytest -q"]`, not sorted).
5. `walk_integrate` given a value that is not a `RunCheckpoint` must not raise: pinned by the
   `("integrate", "not a checkpoint")` row of `test_no_checkpoint_starts_at_the_first_phase`. Also pinned beyond the
   spec's list: the checkpoint's `agent` arrives as a new `dict` even when the runs checkpoint holds a read-only mapping
   (`MappingProxyType`), and the `SubtaskDrive`'s `results` is a copy, not the summary's own dict.

---

## The spec

# 3.4 runs: the subtask walker: design

Card `156bc97b` (Plan-Key `bootstrap-untangle/walker`, kind refactor). Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below. Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither file is in this checkout's tree.
Read them with `git show docs/bootstrap-untangle-spec:<path>`. Where the card and PLAN differ, the card is right.

## 1. Goal

`WorkflowSubtaskWalker` moves from `unlit/bootstrap/` to `unlit/modules/runs/adapters/`, where the other adapters of
`runs`' ports live. It implements the port `SubtaskWalker` (`unlit/modules/runs/application/ports/subtask_walker.py`).
It gets its first unit test, `tests/modules/runs/adapters/test_workflow_subtask_walker.py`.

Nothing a caller can observe changes: every answer, every raised error and every command sent to `workflow` stays the
same. `tests/acceptance/test_composition.py` and the integration tests of `runs` already pin this behaviour, and they
must stay green with no assertion changed.

Done when `ls unlit/bootstrap/` shows only `__init__.py`, `app.py`, `board_module_runs_board.py`,
`board_runstore_milestone_statuses.py`, `edges.py`, `main.py`, `migrations/`, `ports.py`, `settings.py` (and
`__pycache__`).

## 2. Inherited constraints

- BU `R-MOVED` (line 46): `WorkflowSubtaskWalker` lives in `unlit/modules/runs/adapters/`, unchanged except for its
  imports. Here the imports do not change either: every import the file has is allowed at the new path.
- BU `R-TESTS` (line 49): every moved adapter has a unit test in `tests/modules/runs/adapters/`, with a row for every
  variant of every `Result` it matches.
- BU D5 (lines 241-253): the unit test gives the adapter a small private class, written in the test file, that answers
  a `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/`
  nor another module's controller. Nothing is added to `tests/fakes/`.
- BU 5.3 (lines 316-334): the file moves with `git mv` under the same name; the class name does not change; only
  `bootstrap/app.py`'s import changes with it. The unit test asserts the port's answer, or the raised error with its
  fields, and the command sent.
- BU 5.4 (lines 336-350), last table row (line 348): in `tests/acceptance/test_composition.py`, the child script
  `_EDITED_WALKS` builds the walker around a recording stub with no app; only its one import line changes, to name the
  new module. No assertion changes (line 350).
- BU 8 (lines 426-444): nothing a user or program can observe changes; `architecture/unlit/unlit.yaml`,
  `tests/architecture/`, `ruff.toml` and `pyproject.toml` are not touched.
- PLAN "Rules that bind every task" (lines 66-79): `uv run xarch where <path>` before a file is made or moved; move with
  `git mv`; new tests first; no behaviour change; an existing assertion that turns red is a mistake to find, never a
  test to change; no `#` comments; contract-only docstrings; `tests/recordings/` not touched; the three gates green on
  this card alone; a stop condition stops the task.
- PLAN `walker` (lines 215-224): the files and tests named here. The card's list of tests is the one that counts.
- `CLAUDE.md`: gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; at most about 300
  changed lines (`git diff -M --numstat`; a pure rename counts 0); temporary files only through `tempfile` or
  `tmp_path` (this card writes none).
- `uv run xarch where unlit/modules/runs/adapters/workflow_subtask_walker.py`: `adapters/` of module `runs`; may import
  runs' `domain/`, `application/` and `contract/`, `kernel/`, and any module's `contract/`. The file's imports
  (`unlit.kernel.stop`, `unlit.modules.runs.contract`, `unlit.modules.runs.domain.*`, `unlit.modules.workflow.contract`)
  are all allowed.
- `uv run xarch where tests/modules/runs/adapters/test_workflow_subtask_walker.py`: **unit tier**; may import runs'
  `adapters/`, `application/ports/` and `domain/`, `kernel/`, any module's `contract/`; may not import fakes; no I/O;
  test helpers only from `tests/modules/runs/`.

## 3. Changes

| File | Change |
|---|---|
| `unlit/bootstrap/workflow_subtask_walker.py` | `git mv` to `unlit/modules/runs/adapters/workflow_subtask_walker.py`. Content unchanged. |
| `unlit/bootstrap/app.py` (line 26) | `from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker` becomes `from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker`, placed where ruff's import sort (`I001`) wants it. Its use in `walker(run)` (about lines 769-770) does not change. |
| `tests/acceptance/test_composition.py` (line 269) | Inside the child script `_EDITED_WALKS`, the line `from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker` names the new module. Nothing else in the file changes. |
| `tests/modules/runs/adapters/test_workflow_subtask_walker.py` | New, about 225 lines, written first. |

No other file imports `unlit.bootstrap.workflow_subtask_walker` (checked with grep during exploration); no yaml or toml
file names it.

## 4. Behavior the tests pin

The walker is built as `WorkflowSubtaskWalker(workflow, run, folder)`: `workflow` is anything with
`walk_subtask(cmd: WalkSubtask) -> WalkSubtaskResult`, `run` a runs `Run` (`unlit.modules.runs.contract`), `folder` a
`Path`. Each of its three methods sends exactly one `WalkSubtask` to `workflow.walk_subtask` and translates the answer.

### 4.1 The answer and the errors (all three walks)

| `workflow` answers | `walk_task` returns / raises | `walk_integrate` and `walk_repair` return / raise |
|---|---|---|
| `SubtaskWalked(summary)` | `SubtaskDrive(status, failed_phase, detail, before_phase, resumed_at, results=dict(summary.results), warnings=tuple(summary.warnings), skipped=tuple(summary.skipped))` | `WalkEnd(summary.status, summary.failed_phase, summary.detail)` |
| `WalkRefused(phase, message)` | raises `SubtaskWalkError`, `str(error) == message` | same |
| `WalkBusy(message)` | raises `RecordsRefusedError` with `.kind == "StoreBusyError"`, `.message == message`, `str(error) == f"StoreBusyError: {message}"` | same |
| `CheckpointMismatched(message)` | raises `CheckpointMismatchError`, `str(error) == message` | same |

The `SubtaskWalked` summary used in the tests sets every field to a value that is not its default (for example status
`stopped`, `failed_phase`, `detail`, `before_phase`, `resumed_at`, two results, one warning, one skipped phase), so a
field that is dropped or swapped shows. The `SubtaskDrive`'s `results` is a `dict`, `warnings` and `skipped` are
`tuple`s.

In every row, exactly one command was sent, whatever the answer.

### 4.2 The command sent

Common to all three walks:

- `workflow` is `"task"`, `"integrate"` or `"repair"`, by the method called.
- `story_id`, `subtask`, `repo_dir`, `commands`, `extra_context` and `stop` are the values given, passed through (the
  same objects; `subtask` is the runs `SubtaskRun` given).
- `run == RunPlace(run.id, folder)`.
- `agents == AgentSettings(config.launcher, {role: workflow HarnessAssignment(harness=..., model=...)},
  config.harness_timeout, dict(config.harness_timeouts), config.max_limit_wait_hours)`, with `config = run.config`. The
  harness map's values are `workflow`'s `HarnessAssignment` (`unlit.modules.workflow.contract`), not runs' one.

The run used for this sets every one of those fields to a value that is not its default: a launcher, a harness map of
two roles, a `harness_timeout`, a `harness_timeouts` map, a `max_limit_wait_hours`, a checker
`CheckConfig(commands=[two commands], max_fixes=3, protected=[one path])`, and a non-empty `task_edits` (flow).

By walk:

| Field | `task` | `repair` | `integrate` |
|---|---|---|---|
| `check_commands` | `tuple(check.commands)`, order kept | same as `task` | `()` |
| `max_fixes` | `check.max_fixes` | same as `task` | `2` |
| `protected` | `tuple(check.protected)` | same as `task` | `()` |
| `task_edits` | `config.task_edits` | same as `task` | `None` |
| `card` | the given runs `Card` as `workflow`'s `Card` | `None` | `None` |
| `parent_story` | the given runs `Card` as `workflow`'s `Card` | `None` | `None` |

With a run whose `config.check` is `None`, a `task` walk and a `repair` walk send `check_commands == ()` and
`max_fixes == 2` and `protected == ()`: no check command.

### 4.3 The cards

`walk_task`'s `card` and `parent_story` arrive as `unlit.modules.workflow.contract.Card` (`type(cmd.card) is
WorkflowCard`), equal to `WorkflowCard.model_validate(runs_card.model_dump())`. The test card sets `id`, `title`,
`status`, `parent_id`, `description`, `blocked_by` and `created_at`, so every field is checked to come across.

### 4.4 The checkpoint

`resume_from` is a runs `RunCheckpoint` (`unlit.modules.runs.domain.resume`) or `None`.

- `None` sends `resume_from=None`.
- A checkpoint with `saved_at` set arrives as `SavedCheckpoint(run_id, card_id, seq, CheckpointRecord(workflow, digest,
  reason, dict(agent), saved_at, adoption))`, where `adoption` is `Adoption(floor.phase, floor.loop, floor.source_run,
  floor.floor)` when the checkpoint has a `CheckpointFloor`, and `None` when it has none. Both cases are tested.
- A checkpoint with `saved_at=None` raises `ValueError` with the message
  `checkpoint <card_id>#<seq> carries no saved time to continue from`, and **no command is sent** (the stub's `asked`
  list stays empty).
- For `walk_integrate` only, `resume_from` is typed `object | None`: a `RunCheckpoint` is converted as above; any other
  value (a string, `None`) sends `resume_from=None`.

These conversions are the same in all three walks; the test checks the floor/no-floor/no-saved-time cases over all
three walks in one table, plus the `integrate` "not a checkpoint" case.

## 5. Tests

All are in `tests/modules/runs/adapters/test_workflow_subtask_walker.py`, **unit tier**: the tier BU D5 assigns to an
adapter's translation test. It hands the adapter a stub client and checks what it translates; no I/O, no process, no
clock. The real controller path is the integration tier's and stays covered by the existing integration tests of `runs`
and by `tests/acceptance/test_composition.py`, which this card does not change except for the import line.

Shape (template `tests/modules/runs/adapters/test_workflow_controller_steps.py`; other examples
`tests/modules/planning/adapters/test_board_plan_board.py`, `tests/modules/resources/adapters/test_runstore_step_costs.py`):

- A module docstring that states the walker's contract (what §4 says), in the repository's docstring style.
- A private class `_Answering` holding a `result` and an `asked: list[WalkSubtask]`; `walk_subtask(cmd)` appends `cmd`
  and returns `result`.
- Module constants: `REPO = Path("/repo")`, `FOLDER = Path("/runs/r1")`, the story and card ids, a `SubtaskRun`, the
  full `Run` of §4.2 and a `Run` with `check=None`. Plain `Path` values; nothing is written to disk.
- A helper per walk that calls it with fixed arguments, so the tables can be over `("task", "integrate", "repair")`.

| # | Test | What it proves |
|---|---|---|
| 1 | `test_a_walked_subtask_ends_as_the_port_says` — parametrised over the three walks | §4.1 row 1: `task` gives the full `SubtaskDrive`, `integrate` and `repair` the `WalkEnd`; one command sent. |
| 2 | `test_a_refusal_busy_store_or_mismatch_raises_its_error` — parametrised over 3 walks × 3 results (refused, busy, mismatched), each with (exception type, message, fields) | §4.1 rows 2-4, including `RecordsRefusedError.kind`, `.message` and `str`; one command sent. |
| 3 | `test_each_walk_sends_the_run_place_and_agent_settings` — over the three walks | §4.2 common fields: `workflow`, `run`, `agents` (with workflow's `HarnessAssignment`), and the given `story_id`, `subtask`, `repo_dir`, `commands`, `extra_context`, `stop` passed through. |
| 4 | `test_task_and_repair_carry_the_checker_and_the_flow` — over `task`, `repair` | §4.2 table: `check_commands` as an ordered tuple, `max_fixes`, `protected` as a tuple, `task_edits`. |
| 5 | `test_an_integrate_walk_carries_no_checker_and_no_flow` | §4.2 table: integrate sends `()`, `2`, `()`, `None` even though the run has a checker and a flow. |
| 6 | `test_a_run_with_no_checker_sends_no_check_command` — over `task`, `repair` | §4.2: with `check=None`, `check_commands == ()`, `max_fixes == 2`, `protected == ()`. |
| 7 | `test_the_card_and_the_parent_story_arrive_as_workflow_cards` | §4.3: `task` sends workflow `Card`s equal field by field; `integrate` and `repair` send `card=None`, `parent_story=None` (may be folded into test 3's assertions). |
| 8 | `test_a_checkpoint_arrives_as_a_saved_checkpoint` — over 3 walks × (with floor, without floor) | §4.4: the `SavedCheckpoint` with its `CheckpointRecord`, `dict(agent)` and `Adoption` or `None`. |
| 9 | `test_a_checkpoint_with_no_saved_time_is_refused_before_anything_is_sent` — over the three walks | §4.4: `ValueError` with the exact message; `asked == []`. |
| 10 | `test_no_checkpoint_starts_at_the_first_phase` — over 3 walks with `None`, plus `integrate` with a non-checkpoint value | §4.4: `resume_from is None` in the command. |

Rows 7 and 10 may be merged into neighbouring tests if that keeps the file near 225 lines; every listed behaviour must
still have an assertion.

Existing tests that must stay green unchanged (except the one import line): `tests/acceptance/test_composition.py`
(`_EDITED_WALKS`, `_BUSY_WALK`, `_REPAIR_WALK`), and the integration tests of `runs` that walk subtasks through
`App.ports.runs.walker(run)`.

### 5.1 Inputs a reviewer should check

- A `WalkBusy` that maps to the wrong `kind` string, or a message wrapped twice (`str(error)` must be
  `StoreBusyError: <message>` exactly once).
- A checkpoint with no saved time that still sends a command: `asked` must be empty, since the error is raised while the
  command is built.
- A harness map whose values stay runs' `HarnessAssignment`: both are pydantic models with the same fields, so the test
  also asserts `type(value) is` workflow's `HarnessAssignment` for each role, so that a wrong type shows.
- `protected` and `check_commands` sent as lists rather than tuples, or reordered.
- `walk_integrate` given a non-`RunCheckpoint` value must not raise.

## 6. Size

Moved file: about 166 lines, a pure rename (0 counted lines with `git diff -M`). `app.py` and `test_composition.py`: one
line each. New test: about 225 lines. Total about 230 counted lines, within the 300-line cap. If the test grows past
about 290 lines, stop and say so rather than cut assertions.

## 7. Out of scope

- The two board translators `board_module_runs_board.py` and `board_runstore_milestone_statuses.py`: sibling cards (BU
  5.5 and PLAN S4).
- Any change to what a walk carries, to `WalkSubtask`, `SubtaskSummary` or any other `workflow` contract type, or to the
  port `SubtaskWalker`.
- Any edit to `WorkflowSubtaskWalker`'s body, its docstring or its imports.
- Other edits to `tests/acceptance/test_composition.py` (the `app.ports` rows of BU 5.4 belong to an earlier card).
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`,
  `tests/fakes/`.

---

## File Structure

| File | Responsibility | Change |
|---|---|---|
| `unlit/modules/runs/adapters/workflow_subtask_walker.py` | `SubtaskWalker` over `workflow`'s controller | moved here with `git mv` from `unlit/bootstrap/workflow_subtask_walker.py`, content unchanged |
| `unlit/bootstrap/app.py` | composition root | line 26's import removed; the same class imported from the new module after line 120 |
| `tests/acceptance/test_composition.py` | composition acceptance | line 269 (inside `_EDITED_WALKS`) names the new module |
| `tests/modules/runs/adapters/test_workflow_subtask_walker.py` | unit test of the walker's translation | new |

One task: the test cannot turn green without the move, and the move is not done without its imports, so a reviewer
cannot approve one part and reject another.

---

### Task 1: Move the walker to runs' adapters, with its unit test

**Files:**
- Create: `tests/modules/runs/adapters/test_workflow_subtask_walker.py`
- Move: `unlit/bootstrap/workflow_subtask_walker.py` → `unlit/modules/runs/adapters/workflow_subtask_walker.py`
- Modify: `unlit/bootstrap/app.py:26` (remove) and after `unlit/bootstrap/app.py:120` (add)
- Modify: `tests/acceptance/test_composition.py:269`

**Interfaces:**
- Consumes: `WorkflowSubtaskWalker(workflow, run, folder)` with `walk_task(*, story_id, subtask, repo_dir, commands, card,
  parent_story, extra_context, stop, resume_from) -> SubtaskDrive`, `walk_integrate(*, story_id, subtask, repo_dir,
  commands, extra_context, stop, resume_from) -> WalkEnd` and `walk_repair(...)` (same keywords as `walk_integrate`)
  `-> WalkEnd`, as they are today in `unlit/bootstrap/workflow_subtask_walker.py`.
- Produces: the import path `unlit.modules.runs.adapters.workflow_subtask_walker.WorkflowSubtaskWalker`. No other name
  changes.

- [ ] **Step 1: Check where the files go**

Run:

```bash
uv run xarch where unlit/modules/runs/adapters/workflow_subtask_walker.py
uv run xarch where tests/modules/runs/adapters/test_workflow_subtask_walker.py
```

Expected: the first says `adapters/` of module `runs` (may import runs' `domain/`, `application/`, `contract/`,
`kernel/`, any module's `contract/`); the second says unit tier (may import runs' `adapters/`, `application/ports/`,
`domain/`, `kernel/`, any module's `contract/`; no fakes; no I/O). If either says otherwise, stop and report.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_workflow_subtask_walker.py` with exactly this content:

```python
"""Unit: `WorkflowSubtaskWalker` sends one `WalkSubtask` per walk to `workflow` and translates its answer. Every walk
records into `RunPlace(run.id, folder)` and runs its agents with `run.config`'s launcher, its harness map as `workflow`'s
`HarnessAssignment`, its timeouts and its limit wait; the story, the subtask, the repository, the commands, the extra
context and the stop go through as given. A `task` and a `repair` walk carry the run's checker, its commands and its
protected paths as tuples in the order given, and the run's flow; with no checker the walk carries `()`, `2` and `()`, and
an `integrate` walk carries `()`, `2`, `()` and no flow. A `task` walk carries its card and its story as `workflow`'s
`Card`; the other walks carry none. A checkpoint arrives as a `SavedCheckpoint`, its floor as an `Adoption` or `None`;
`None`, and on an `integrate` walk anything that is not a checkpoint, starts at the first phase; a checkpoint with no
saved time raises `ValueError` before anything is sent. A walked subtask answers the full `SubtaskDrive` on `task` and
the `WalkEnd` on `integrate` and `repair`; a refusal raises `SubtaskWalkError`, a busy journal `RecordsRefusedError` of
kind `StoreBusyError` and a mismatched checkpoint `CheckpointMismatchError`, each with the workflow's message, one command
sent."""
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
from unlit.modules.runs.contract import Card, CheckConfig, HarnessAssignment, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
from unlit.modules.runs.domain.resume import CheckpointFloor, RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd
from unlit.modules.workflow.contract import (
    Adoption,
    AgentSettings,
    CheckpointMismatched,
    CheckpointRecord,
    RunPlace,
    SavedCheckpoint,
    SubtaskSummary,
    SubtaskWalked,
    WalkBusy,
    WalkRefused,
    WalkSubtask,
    WalkSubtaskResult,
)
from unlit.modules.workflow.contract import Card as WorkflowCard
from unlit.modules.workflow.contract import HarnessAssignment as WorkflowHarness

WALKS = ("task", "integrate", "repair")
CHECKED_WALKS = ("task", "repair")

REPO = Path("/repo")
FOLDER = Path("/runs/r1")
RUN_ID = "20261208T090000Z-c3c3c3c3"
EARLIER_RUN = "20261207T090000Z-a1a1a1a1"
STORY, CARD = "story-1", "card-1"
COMMANDS = ("pytest -q",)
EXTRA = {"check": {"clean": False}}
STOP = StopSignal()
SUBTASK = SubtaskRun(card_id=CARD, branch="m6/card-1", base_branch="main", worktree_path=Path("/wt/card-1"))

SUBTASK_CARD = Card(
    id=CARD, title="Do it", status="todo", parent_id=STORY, description="the subtask", blocked_by=["card-0"],
    created_at="2026-12-08T09:00:00Z",
)
STORY_CARD = Card(
    id=STORY, title="Story", status="in_progress", parent_id="milestone-1", description="the story",
    blocked_by=["story-0"], created_at="2026-12-07T09:00:00Z",
)
WORKFLOW_SUBTASK_CARD = WorkflowCard(
    id=CARD, title="Do it", status="todo", parent_id=STORY, description="the subtask", blocked_by=["card-0"],
    created_at="2026-12-08T09:00:00Z",
)
WORKFLOW_STORY_CARD = WorkflowCard(
    id=STORY, title="Story", status="in_progress", parent_id="milestone-1", description="the story",
    blocked_by=["story-0"], created_at="2026-12-07T09:00:00Z",
)

FLOW = {"prompts": {"plan": "plan.md"}}
CONFIG = RunConfig(
    launcher="bwrap",
    harness_map={
        "planner": HarnessAssignment(harness="claude", model="opus"),
        "implementer": HarnessAssignment(harness="codex", model="gpt"),
    },
    harness_timeout=600.0,
    harness_timeouts={"plan": 900.0},
    max_limit_wait_hours=1.5,
    check=CheckConfig(commands=["ruff check", "pytest -q"], max_fixes=3, protected=["docs"]),
    task_edits=FLOW,
)
RUN = Run(id=RUN_ID, workflow="task", repo_dir=REPO, base_branch="main", branch_prefix="m6", config=CONFIG)
UNCHECKED_RUN = Run(id=RUN_ID, workflow="task", repo_dir=REPO, base_branch="main", branch_prefix="m6", config=RunConfig())
AGENTS = AgentSettings(
    "bwrap",
    {"planner": WorkflowHarness(harness="claude", model="opus"), "implementer": WorkflowHarness(harness="codex", model="gpt")},
    600.0,
    {"plan": 900.0},
    1.5,
)

SUMMARY = SubtaskSummary(
    status="stopped", results={"plan": {"ok": True}, "implement": {"files": 2}}, skipped=["review"],
    warnings=["slow harness"], failed_phase="implement", detail="stopped on request", before_phase="verify",
    resumed_at="plan",
)
WALKED = SubtaskWalked(SUMMARY)
DRIVE = SubtaskDrive(
    status="stopped", failed_phase="implement", detail="stopped on request", before_phase="verify", resumed_at="plan",
    results={"plan": {"ok": True}, "implement": {"files": 2}}, warnings=("slow harness",), skipped=("review",),
)
END = WalkEnd("stopped", "implement", "stopped on request")

SAVED_AT = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)
CHECKPOINT = RunCheckpoint(
    EARLIER_RUN, CARD, 4, "task", "d1", "parked", MappingProxyType({"loop": 1}), SAVED_AT,
    CheckpointFloor("implement", 1, EARLIER_RUN, 2),
)


class _Answering:
    def __init__(self, result: WalkSubtaskResult) -> None:
        self.result = result
        self.asked: list[WalkSubtask] = []

    def walk_subtask(self, cmd: WalkSubtask) -> WalkSubtaskResult:
        self.asked.append(cmd)
        return self.result


def _walk(workflow: _Answering, name: str, run: Run = RUN, resume_from: object = None) -> object:
    walker = WorkflowSubtaskWalker(workflow, run, FOLDER)
    if name == "task":
        return walker.walk_task(
            story_id=STORY, subtask=SUBTASK, repo_dir=REPO, commands=COMMANDS, card=SUBTASK_CARD,
            parent_story=STORY_CARD, extra_context=EXTRA, stop=STOP, resume_from=resume_from,
        )
    walk = walker.walk_integrate if name == "integrate" else walker.walk_repair
    return walk(
        story_id=STORY, subtask=SUBTASK, repo_dir=REPO, commands=COMMANDS, extra_context=EXTRA, stop=STOP,
        resume_from=resume_from,
    )


def _asked(name: str, run: Run = RUN, resume_from: object = None) -> list[WalkSubtask]:
    workflow = _Answering(WALKED)
    _walk(workflow, name, run, resume_from)
    return workflow.asked


def _raised(excinfo: pytest.ExceptionInfo[Exception]) -> tuple[type, str, dict[str, object]]:
    return type(excinfo.value), str(excinfo.value), vars(excinfo.value)


@pytest.mark.parametrize("name, expected", [
    ("task", DRIVE),
    ("integrate", END),
    ("repair", END),
])
def test_a_walked_subtask_ends_as_the_port_says(name, expected):
    workflow = _Answering(WALKED)

    answer = _walk(workflow, name)

    assert (answer, len(workflow.asked)) == (expected, 1)


def test_a_task_walk_answers_its_own_results_warnings_and_skipped_phases():
    answer = _walk(_Answering(WALKED), "task")

    assert (type(answer.results), type(answer.warnings), type(answer.skipped)) == (dict, tuple, tuple)
    assert answer.results is not SUMMARY.results


@pytest.mark.parametrize("name", WALKS)
@pytest.mark.parametrize("result, error", [
    (WalkRefused("plan", "no such phase"), (SubtaskWalkError, "no such phase", {})),
    (
        WalkBusy("journal gave up"),
        (RecordsRefusedError, "StoreBusyError: journal gave up", {"kind": "StoreBusyError", "message": "journal gave up"}),
    ),
    (CheckpointMismatched("digest moved"), (CheckpointMismatchError, "digest moved", {})),
])
def test_a_refusal_busy_store_or_mismatch_raises_its_error(name, result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        _walk(workflow, name)

    assert (_raised(excinfo), len(workflow.asked)) == (error, 1)


@pytest.mark.parametrize("name", WALKS)
def test_each_walk_sends_the_run_place_and_agent_settings(name):
    [cmd] = _asked(name)

    assert (cmd.workflow, cmd.run, cmd.agents) == (name, RunPlace(RUN_ID, FOLDER), AGENTS)
    assert [type(each) for each in cmd.agents.harness_map.values()] == [WorkflowHarness, WorkflowHarness]
    assert cmd.agents.harness_timeouts is not CONFIG.harness_timeouts
    assert (cmd.story_id, cmd.repo_dir, cmd.commands) == (STORY, REPO, COMMANDS)
    assert (cmd.subtask is SUBTASK, cmd.extra_context is EXTRA, cmd.stop is STOP) == (True, True, True)


@pytest.mark.parametrize("name", CHECKED_WALKS)
def test_task_and_repair_carry_the_checker_and_the_flow(name):
    [cmd] = _asked(name)

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected, cmd.task_edits) == (("ruff check", "pytest -q"), 3, ("docs",), FLOW)


def test_an_integrate_walk_carries_no_checker_and_no_flow():
    [cmd] = _asked("integrate")

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected, cmd.task_edits) == ((), 2, (), None)


@pytest.mark.parametrize("name", CHECKED_WALKS)
def test_a_run_with_no_checker_sends_no_check_command(name):
    [cmd] = _asked(name, UNCHECKED_RUN)

    assert (cmd.check_commands, cmd.max_fixes, cmd.protected) == ((), 2, ())


def test_the_card_and_the_parent_story_arrive_as_workflow_cards():
    [cmd] = _asked("task")

    assert (type(cmd.card), type(cmd.parent_story)) == (WorkflowCard, WorkflowCard)
    assert (cmd.card, cmd.parent_story) == (WORKFLOW_SUBTASK_CARD, WORKFLOW_STORY_CARD)


@pytest.mark.parametrize("name", ["integrate", "repair"])
def test_an_integrate_or_repair_walk_carries_no_card(name):
    [cmd] = _asked(name)

    assert (cmd.card, cmd.parent_story) == (None, None)


@pytest.mark.parametrize("name", WALKS)
@pytest.mark.parametrize("checkpoint, adoption", [
    (CHECKPOINT, Adoption("implement", 1, EARLIER_RUN, 2)),
    (replace(CHECKPOINT, floor=None), None),
])
def test_a_checkpoint_arrives_as_a_saved_checkpoint(name, checkpoint, adoption):
    [cmd] = _asked(name, resume_from=checkpoint)

    record = CheckpointRecord("task", "d1", "parked", {"loop": 1}, SAVED_AT, adoption)
    assert cmd.resume_from == SavedCheckpoint(EARLIER_RUN, CARD, 4, record)
    assert type(cmd.resume_from.checkpoint.agent) is dict


@pytest.mark.parametrize("name", WALKS)
def test_a_checkpoint_with_no_saved_time_is_refused_before_anything_is_sent(name):
    workflow = _Answering(WALKED)

    with pytest.raises(ValueError, match="carries no saved time") as excinfo:
        _walk(workflow, name, resume_from=replace(CHECKPOINT, saved_at=None))

    message = "checkpoint card-1#4 carries no saved time to continue from"
    assert (type(excinfo.value), str(excinfo.value), workflow.asked) == (ValueError, message, [])


@pytest.mark.parametrize("name, resume_from", [
    ("task", None),
    ("integrate", None),
    ("repair", None),
    ("integrate", "not a checkpoint"),
])
def test_no_checkpoint_starts_at_the_first_phase(name, resume_from):
    [cmd] = _asked(name, resume_from=resume_from)

    assert cmd.resume_from is None
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/adapters/test_workflow_subtask_walker.py -q`

Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.workflow_subtask_walker'`.
(`ruff check` on this file also reports `I001` at this point, because ruff cannot yet find the module and sorts it as a
third-party import; it clears after the move in Step 4. Do not reorder the imports by hand.)

- [ ] **Step 4: Move the file**

```bash
git mv unlit/bootstrap/workflow_subtask_walker.py unlit/modules/runs/adapters/workflow_subtask_walker.py
```

Do not edit the moved file.

- [ ] **Step 5: Point `app.py` at the new module**

In `unlit/bootstrap/app.py`, delete line 26:

```python
from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
```

and add the same class's new import right after line 120, so the block reads:

```python
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
```

Its use in `walker(run)` (about lines 768-769 after the deletion) does not change.

- [ ] **Step 6: Point the composition child script at the new module**

In `tests/acceptance/test_composition.py`, inside `_EDITED_WALKS` (line 269), replace

```python
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
```

with

```python
    from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker
```

keeping its four-space indent. Nothing else in the file changes.

- [ ] **Step 7: Check nothing else names the old module**

Run: `grep -rn "bootstrap.workflow_subtask_walker\|bootstrap/workflow_subtask_walker" unlit tests architecture pyproject.toml ruff.toml`

Expected: no output. Then run `ls unlit/bootstrap/`.

Expected: exactly `__init__.py`, `app.py`, `board_module_runs_board.py`, `board_runstore_milestone_statuses.py`,
`edges.py`, `main.py`, `migrations`, `ports.py`, `settings.py` (and `__pycache__` if present).

- [ ] **Step 8: Run the new test and the composition test to verify they pass**

Run:

```bash
timeout 300 uv run pytest tests/modules/runs/adapters/test_workflow_subtask_walker.py -q
timeout 600 uv run pytest tests/acceptance/test_composition.py -q -n 4
```

Expected: `37 passed` for the first; the second all passed, no assertion changed.

- [ ] **Step 9: Run the three gates**

```bash
uv run ruff check
uv run xarch check --strict
timeout 1800 uv run pytest -q -n 4
```

Expected: `All checks passed!`; xarch reports no violation; pytest all passed. If an existing test turns red, find the
mistake in Steps 4-6; never edit that test.

- [ ] **Step 10: Check the size**

Run: `git add -A unlit tests && git diff --cached -M --numstat`

Expected: the rename line shows `0 0`; `app.py` `1 1`; `test_composition.py` `1 1`; the new test `265 0`. Total under 300.

- [ ] **Step 11: Commit**

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/3-4-runs-the-subtask-156bc97b.md | head -1)
echo "Plan-Hash is [$hash]"
git add unlit/modules/runs/adapters/workflow_subtask_walker.py unlit/bootstrap/workflow_subtask_walker.py \
  unlit/bootstrap/app.py tests/acceptance/test_composition.py tests/modules/runs/adapters/test_workflow_subtask_walker.py
git commit -m "refactor(runs): the subtask walker lives in runs' adapters, with its unit test" \
  -m "WorkflowSubtaskWalker moves from unlit/bootstrap/ unchanged; app.py and the composition child script import it from its new module." \
  -m "Plan-Hash: $hash"
```

Expected: the hash printed is not empty; `git status --short` shows nothing for these files.

---

## Self-review

- Spec §1 goal and done-condition: Steps 4, 7. §3 changes table: Steps 2, 4, 5, 6. §4.1: tests
  `test_a_walked_subtask_ends_as_the_port_says`, `test_a_task_walk_answers_its_own_results_warnings_and_skipped_phases`,
  `test_a_refusal_busy_store_or_mismatch_raises_its_error`. §4.2: `test_each_walk_sends_the_run_place_and_agent_settings`,
  `test_task_and_repair_carry_the_checker_and_the_flow`, `test_an_integrate_walk_carries_no_checker_and_no_flow`,
  `test_a_run_with_no_checker_sends_no_check_command`. §4.3: `test_the_card_and_the_parent_story_arrive_as_workflow_cards`,
  `test_an_integrate_or_repair_walk_carries_no_card`. §4.4: `test_a_checkpoint_arrives_as_a_saved_checkpoint`,
  `test_a_checkpoint_with_no_saved_time_is_refused_before_anything_is_sent`, `test_no_checkpoint_starts_at_the_first_phase`.
  §5 rows 1-10 all present (row 7 split in two tests). §5.1: Review Focus 1-5. §6 size: Step 10 (265 lines, under the
  290 stop line). §7: nothing out of scope is touched.
- No placeholders; every name used in the test exists in `unlit.modules.runs.*` or `unlit.modules.workflow.contract`
  (checked by running it).
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 4cf70928 -->
