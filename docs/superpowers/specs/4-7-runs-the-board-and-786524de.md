# 4.7 runs: the board and the statuses adapters are wired — design

Card `786524de`, plan key `bootstrap-untangle/board-switch`. Parent design:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch `docs/bootstrap-untangle-spec`
(read it with `git show docs/bootstrap-untangle-spec:<path>`). Line numbers below are of that file. Where this card and
the parent plan differ, the card is right.

## 1. Goal

The program runs on `WorkflowRunsBoard`, and no translating class is left in `unlit/bootstrap/`:

- `_runs` in `unlit/bootstrap/app.py` builds `WorkflowRunsBoard(workflow)` and no longer takes the parameter `board`.
- `unlit/bootstrap/board_module_runs_board.py` is deleted.
- `BoardRunstoreMilestoneStatuses` moves to `unlit/modules/runs/adapters/` and is built with `workflow`'s controller in
  place of `RunsBoard`; its `card_status` sends `ReadCard` and translates the answer.
- The port `RunsBoard` says, in its class docstring, that a call naming no absolute `repo_dir` is refused.

Requirements served: `R-BOARD` (parent line 47), `R-STATUSES` (line 48), `R-TESTS` (line 49), `R-WIRES` (line 50).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `runs` reaches the board through `workflow`'s controller and one adapter, `WorkflowRunsBoard`; `bootstrap/board_module_runs_board.py` deleted. | Parent table, line 47; D2, lines 179-205 |
| `BoardRunstoreMilestoneStatuses` lives in `unlit/modules/runs/adapters/` and holds no method that only forwards. | Parent table, line 48 |
| `MilestoneStatuses` keeps its six methods; `card_status` sends `ReadCard(root, milestone_id)`, answers the card's status, raises `runs`' `BoardError` for `BoardRefused` and `StepRefused`; the other five methods are unchanged. | Parent 5.5, lines 357-367 |
| What a caller of `RunsBoard` sees does not change: the same cards, messages, error types and lock. | Parent 5.2, lines 303-308 |
| A call with no repository sends an empty path, which `workflow` refuses, so it raises the method's error. No caller passes `None`. | Parent 5.2, lines 310-314; D2, line 204 |
| Every adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it matches. | Parent table, line 49; 5.3, lines 321-322 |
| Unit-test shape: a private stub class in the test file answers a given `Result` and keeps each command sent; the test imports neither `bootstrap/` nor another module's controller; nothing is added to `tests/fakes/`. | Parent D5, lines 241-253 |
| `unlit/bootstrap/` holds `app.py`, `edges.py`, `ports.py`, `main.py`, `settings.py`, `migrations/` only; `_runs` no longer takes `board`; `App.workflow_board` stays. | Parent table, line 50; 5.6, lines 369-376 |
| Move with `git mv`; a moved file changes only what the task names. New tests first. No `#` comments; docstrings state the contract only. `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` untouched. Every gate green on this card alone. | Plan "Rules that bind every task"; `CLAUDE.md` |
| At most about 300 changed lines (`git diff -M --numstat`); the card estimates about 215 counted and 58 moved. | `CLAUDE.md` "Cutting cards"; card |

## 3. Observable behavior

### 3.1 `BoardRunstoreMilestoneStatuses` (new home `unlit/modules/runs/adapters/board_runstore_milestone_statuses.py`)

Constructor: `BoardRunstoreMilestoneStatuses(workflow, runstore)`. `workflow` is anything with
`read_card(cmd: ReadCard) -> ReadCardResult` (`workflow`'s controller in the program); `runstore` is anything with
`runs(cmd: ListRuns) -> RunsResult` (`runstore`'s controller). The class still fills `MilestoneStatuses`
(`unlit/modules/runs/application/ports/milestone_statuses.py`), whose six methods and docstrings do not change.

**`card_status(milestone_id, root) -> str`**

- Sends exactly one `ReadCard(root, milestone_id)` to `read_card`, and nothing to `runstore`.
- `CardRead(card)` → answers `card.status`, unchanged.
- `BoardRefused(message, error_type)` → raises `runs`' `BoardError` (`unlit/modules/runs/domain/errors.py:48`) with
  `.message == message`, `.error_type == error_type`, `str(error) == message`.
- `StepRefused(message)` → raises `BoardError` with `.message == message` and `.error_type is None`.

**The five listing methods.** Each sends exactly one `ListRuns(repo_dir=root, all_projects=False, limit=None,
before=None)` to `runstore.runs` per call, and nothing to `workflow`. The listing is newest first, as `runstore` gives
it. Behavior is exactly today's:

| Method | Answer over `RunsShown({"runs": [...]})` |
|---|---|
| `latest_run_status(milestone_id, root)` | the `status` of the first entry whose `milestone_id` is that id and whose `story_id` is `None`; `None` when there is none. A story's run of the milestone and another milestone's run are skipped. |
| `run_is_live(run_id, root)` | `True` only when the entry with that `id` has a `lease` whose `live` is `True`; `False` for a lease that is not live, for `lease` `None`, and for no such run. |
| `run_status(run_id, root)` | the `status` of the entry with that `id`; `None` for no such run. |
| `runs_milestone(run_id, milestone_id, root)` | `True` only when the entry with that `id` has that `milestone_id` and `story_id` `None`; `False` for a story's run, another milestone's run, and no such run. |
| `live_milestone_runs(root)` | every `milestone_id` that is not `None`, from entries with `story_id` `None` and a live lease, mapped to the `id` of the first (newest) such entry; `{}` when none. Story runs, runs with no milestone, runs with no lease and runs whose lease is not live are left out. |

- `RunsRefused(kind, message)` → each of the five raises `runs`' `RecordsRefusedError` with `.kind == kind`,
  `.message == message`, `str(error) == f"{kind}: {message}"`.

**Docstring.** The class docstring names `workflow`'s `ReadCard` and `runstore`'s run listing, and the errors above:
a board refusal raises `BoardError`, a refused listing raises `RecordsRefusedError`. It no longer names `RunsBoard`.

### 3.2 The port `RunsBoard` (`unlit/modules/runs/application/ports/runs_board.py`)

One sentence of the class docstring changes. Today (line 10): "`repo_dir` names the directory whose board is meant;
`None` means the working directory's." After: `repo_dir` names the directory whose board is meant; a call that names no
absolute `repo_dir` is refused with the method's own error (`BoardError`; `BoardLockError` for `write_lock`). No
signature, default or method docstring changes, and no caller is changed.

### 3.3 The wiring (`unlit/bootstrap/app.py`)

- `_runs(*, settings, clock, runstore, harness, workflow, profile)`: the parameter `board` is gone, and its call site
  no longer passes `board=workflow_board`.
- `RunsPorts.board` is `WorkflowRunsBoard(workflow)` (`unlit/modules/runs/adapters/workflow_runs_board.py`).
- `RunsPorts.statuses` is `BoardRunstoreMilestoneStatuses(workflow, runstore)`, imported from its new home.
- Unchanged: `workflow_board = BoardModuleBoard(board, harness, files)`, its use by `_workflow`, and
  `App.workflow_board` (read by `tests/acceptance/test_edges.py`, `tests/acceptance/test_workflow_board.py` and
  `tests/modules/workflow/application/`).
- A caller of `app.ports.runs.board` sees the same cards, messages, error types and lock as before; this is pinned by
  existing tests, unedited (section 4.2).

### 3.4 `unlit/bootstrap/` afterwards

`ls unlit/bootstrap/` shows only `__init__.py`, `app.py`, `edges.py`, `main.py`, `migrations/`, `ports.py`,
`settings.py` (and `__pycache__`). No file in `unlit/` or `tests/` imports `unlit.bootstrap.board_module_runs_board` or
`unlit.bootstrap.board_runstore_milestone_statuses`.

### 3.5 Error paths, summed up

| Condition | Observable result |
|---|---|
| The board refuses a card read for `card_status` | `BoardError(message, error_type=...)`, the board's fields unchanged |
| `workflow` refuses the input (for example an empty or relative `root`) for `card_status` | `BoardError(message)`, `error_type is None` |
| `runstore` refuses the listing | `RecordsRefusedError(kind, message)` |
| A run id the listing does not hold | `run_is_live` → `False`, `run_status` → `None`, `runs_milestone` → `False` |
| A `RunsBoard` call with `repo_dir=None` | refused with the method's own error; no caller makes one |

## 4. Tests

### 4.1 New: `tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py` (unit tier, about 125 lines)

Tier: **unit**. It checks what one adapter translates, handed stub clients; the parent's D5 (lines 241-253) and the
litmus "handing an adapter a stub client and checking what it translates" put it there. It imports neither
`unlit.bootstrap` nor another module's controller, only `workflow`'s and `runstore`'s `contract` and `runs`' own
classes. Written first, before the move, so it fails on import until the file moves.

Shape: module docstring `"""Unit: ..."""`. Two small private classes in the file, after
`tests/modules/resources/adapters/test_runstore_step_costs.py` and
`tests/modules/planning/adapters/test_board_plan_board.py`: one answers `read_card` with a given `ReadCardResult`, one
answers `runs` with a given `RunsResult`; each keeps every command it was sent in `asked`. Each case asserts the answer
(or the raised error with its fields) and the commands sent to both stubs. `ROOT = Path("/w/repo")`.

The scripted listing holds, newest first: a story's run of milestone `m1` with a live lease; milestone `m1`'s own run
with a live lease; another milestone `m2`'s own run with a lease that is not live; an older run of `m1` with
`lease` `None`; a live run with `milestone_id` `None`.

| Case | Asserts |
|---|---|
| `card_status`, `CardRead` | the card's status; `[ReadCard(ROOT, "m1")]` sent to `workflow`; nothing to `runstore` |
| `card_status`, `BoardRefused("no card m9", "KeyError")` | `BoardError`, `.message`, `.error_type == "KeyError"`, `str(error)`; the command sent |
| `card_status`, `StepRefused("repo must be absolute")` | `BoardError`, `.message`, `.error_type is None`; the command sent |
| `latest_run_status` | `m1`'s own newest run's status (not the story run's); `None` for a milestone with no run; the `ListRuns` sent |
| `run_is_live` | `True` for a live own run; `False` for a lease not live; `False` for `lease` `None`; `False` for an unknown id |
| `run_status` | the status of a given id; `None` for an unknown id |
| `runs_milestone` | `True` for `m1`'s own run; `False` for the story run, for another milestone's run with `m1`, for an unknown id |
| `live_milestone_runs` | `{"m1": <m1's own live run id>}`: the story run, `m2`'s not-live run, the run with no lease and the run with no milestone are left out; nothing sent to `workflow` |
| `RunsRefused("StoreBusyError", "busy")`, one row per listing method (parametrized, five rows) | `RecordsRefusedError` with `.kind`, `.message`, `str(error) == "StoreBusyError: busy"` |

Every listing case also asserts `asked == [ListRuns(repo_dir=ROOT, all_projects=False, limit=None, before=None)]`.

### 4.2 Existing tests that pin behavior, run unedited

Not edited; each must stay green:

- `tests/modules/runs/` as a whole, above all `application/services/test_board_run_service.py` and
  `test_live_board_service.py` (they script a stand-in of `MilestoneStatuses`, so its six methods stay) and
  `adapters/test_workflow_runs_board.py`.
- `tests/acceptance/`, above all `test_runs.py` (board runs over the real wiring) and `test_composition.py` (the
  `RunsBoard` write lock across processes, through `app.ports.runs.board`).
- `tests/acceptance/test_edges.py`, `tests/acceptance/test_workflow_board.py` and
  `tests/modules/workflow/application/` (they read `App.workflow_board`).

**Stop condition:** if any existing test of `tests/modules/runs/` or `tests/acceptance/` needs an edit, stop and say
so.

### 4.3 Gates

`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`, all green with this card alone. In
particular `xarch`'s `pass-through` guard must not report `card_status` in its new home (it now translates), and
`dead-code.untested` must find the new test reaching the moved file.

## 5. Out of scope

- Removing `App.workflow_board` or `BoardModuleBoard`.
- The agent phases `_runs` works out from `describe_workflows`: the next story (`S5 phases`, parent D4).
- Any change to `WorkflowRunsBoard`, `workflow`'s contract or use cases: cards 4.5 and 4.6 (`15481933`) and the
  `workflow` cards before them.
- Changing a signature or default of `RunsBoard`, or any caller of it.
- `ADR` and `docs/project/testing.md` (`R-DOCS`): another card.

## 6. For the planner

Files, with the plan-format header and Global Constraints copied from section 2:

| File | Change |
|---|---|
| `tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py` | new, section 4.1, written first |
| `unlit/bootstrap/board_runstore_milestone_statuses.py` → `unlit/modules/runs/adapters/board_runstore_milestone_statuses.py` | `git mv`, then: drop the `RunsBoard` import and parameter; add a private `_Workflow` Protocol with `read_card` next to `_Runs`; `__init__(self, workflow, runstore)`; `card_status` matches `CardRead` / `BoardRefused` / `StepRefused` (section 3.1); class docstring per 3.1 |
| `unlit/modules/runs/application/ports/runs_board.py` | one docstring sentence, section 3.2 |
| `unlit/bootstrap/app.py` | imports and `_runs`, section 3.3 |
| `unlit/bootstrap/board_module_runs_board.py` | `git rm` |

Run `uv run xarch where unlit/modules/runs/adapters/board_runstore_milestone_statuses.py` before the move. Imports:
`ReadCard`, `ReadCardResult`, `CardRead`, `BoardRefused`, `StepRefused` from `unlit.modules.workflow.contract`;
`BoardError` and `RecordsRefusedError` from `unlit.modules.runs.domain.errors`. `WorkflowRunsBoard` is the model for the
Protocol and the match.

Suggested tasks: (1) the new test and the move with `card_status` translated, green with the test (the old bootstrap
import in `app.py` repointed to the new home and constructed with `workflow`); (2) the wiring switch to
`WorkflowRunsBoard`, the `git rm`, the `board` parameter dropped, and the port docstring, with the existing suites of
4.2 as its proof and the `ls` check of 3.4.

Review Focus candidates (spec silent, likely to bite): two own runs of one milestone both live (the newest id wins in
`live_milestone_runs`); a lease dict whose `live` is a truthy non-`True` value (only `True` counts); a story run listed
before the milestone's own run (`latest_run_status` must skip it); `BoardRefused` with `error_type` `None` (kept
`None`); `card_status` must send nothing to `runstore`.
