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
