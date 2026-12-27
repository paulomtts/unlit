# 4.7 runs: the board and the statuses adapters are wired Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the program runs on `WorkflowRunsBoard`; `BoardRunstoreMilestoneStatuses` moves to
`unlit/modules/runs/adapters/` and reads a card through `workflow`'s `ReadCard`; `unlit/bootstrap/` holds no translating
class.

**Architecture:** Task 1 writes the unit test of `BoardRunstoreMilestoneStatuses` first (red on import), then `git mv`s
the file into `runs`' adapters, swaps its `RunsBoard` for a private `_Workflow` Protocol with `read_card`, and makes
`card_status` match `CardRead` / `BoardRefused` / `StepRefused`; `app.py` builds it with `workflow`. Task 2 switches
`RunsPorts.board` to `WorkflowRunsBoard(workflow)`, drops `_runs`' `board` parameter, deletes
`unlit/bootstrap/board_module_runs_board.py` and changes one sentence of the `RunsBoard` docstring; the unedited existing
suites are its proof.

**Tech Stack:** Python 3, frozen dataclasses for `contract/` commands and results, pydantic models for cards, pytest,
`uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/4-7-runs-the-board-and-786524de.md` (copied in full at the end of this plan, under
"The spec").

## Global Constraints

- `runs` reaches the board through `workflow`'s controller and one adapter, `WorkflowRunsBoard`;
  `bootstrap/board_module_runs_board.py` deleted.
- `BoardRunstoreMilestoneStatuses` lives in `unlit/modules/runs/adapters/` and holds no method that only forwards.
- `MilestoneStatuses` keeps its six methods; `card_status` sends `ReadCard(root, milestone_id)`, answers the card's
  status, raises `runs`' `BoardError` for `BoardRefused` and `StepRefused`; the other five methods are unchanged.
- What a caller of `RunsBoard` sees does not change: the same cards, messages, error types and lock.
- A call with no repository sends an empty path, which `workflow` refuses, so it raises the method's error. No caller
  passes `None`.
- Every adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it
  matches.
- Unit-test shape: a private stub class in the test file answers a given `Result` and keeps each command sent; the test
  imports neither `bootstrap/` nor another module's controller; nothing is added to `tests/fakes/`.
- `unlit/bootstrap/` holds `app.py`, `edges.py`, `ports.py`, `main.py`, `settings.py`, `migrations/` only; `_runs` no
  longer takes `board`; `App.workflow_board` stays.
- Move with `git mv`; a moved file changes only what the task names. New tests first. No `#` comments; docstrings state
  the contract only. `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `tests/recordings/` untouched. Every gate green on this card alone.
- At most about 300 changed lines (`git diff -M --numstat`); the card estimates about 215 counted and 58 moved.
- Stop condition: if any existing test of `tests/modules/runs/` or `tests/acceptance/` needs an edit, stop and say so.
- Every commit carries the trailer `Plan-Hash: <hash>` given by the run (the run's `docs_commit` step prints it; copy
  it from the commit `docs: add spec and plan for 4.7 ...` with `git log -1 --format=%B -- docs/superpowers/plans/4-7-runs-the-board-and-786524de.md`).
- Temporary files only through `tmp_path`/`tempfile`; never run the whole suite or whole folders in a step: the verify
  step runs the gates.

## Review Focus

- Two own runs of one milestone both live: `live_milestone_runs` maps the milestone to the newest (first listed) id.
  Pinned in Task 1 (`test_live_milestone_runs_keeps_the_newest_of_two_live_own_runs`).
- A lease whose `live` is a truthy value that is not `True` (for example `1`): only `True` counts, for `run_is_live` and
  `live_milestone_runs`. Pinned in Task 1 (`test_a_truthy_live_that_is_not_true_is_not_live`).
- A story run listed before the milestone's own run: `latest_run_status` skips it. Pinned in Task 1 by the scripted
  listing, whose newest entry is a story run of `m1` (`test_latest_run_status_is_the_newest_own_run_of_the_milestone`).
- `BoardRefused` with `error_type` `None`: `BoardError.error_type` stays `None`, not `"None"` or `""`. Pinned in Task 1
  (`test_card_status_board_refused_without_a_kind_keeps_none`).
- `card_status` sends nothing to `runstore`, and the listing methods send nothing to `workflow`. Pinned in Task 1: every
  case asserts both stubs' `asked`.

---

### Task 1: `BoardRunstoreMilestoneStatuses` moves to `runs`' adapters and reads a card through `ReadCard`

**Files:**
- Create: `tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`
- Move: `unlit/bootstrap/board_runstore_milestone_statuses.py` → `unlit/modules/runs/adapters/board_runstore_milestone_statuses.py`
  (`git mv`, then edit)
- Modify: `unlit/bootstrap/app.py:10` (import) and `unlit/bootstrap/app.py:785` (`statuses=`)

**Interfaces:**
- Consumes: `unlit.modules.workflow.contract`: `ReadCard(repo: Path, card_id: str)`,
  `ReadCardResult = CardRead | BoardRefused | StepRefused`, `CardRead(card: Card)`,
  `BoardRefused(message: str, error_type: str | None)`, `StepRefused(message: str)`, `Card` (pydantic: `id`, `title`,
  `status`, `parent_id=None`, `description=None`, `blocked_by=[]`, `created_at=None`).
  `unlit.modules.runstore.contract`: `ListRuns(repo_dir: Path, all_projects: bool, limit: int | None, before: str | None)`,
  `RunsResult = RunsShown | RunsRefused`, `RunsShown(data: dict[str, object])` whose `data["runs"]` is a list of dicts
  with keys `id`, `milestone_id`, `story_id`, `status`, `lease` (`None` or a dict with `live`), newest first;
  `RunsRefused(kind: str, message: str)`.
  `unlit.modules.runs.domain.errors`: `BoardError(message, *, error_type=None)`, `RecordsRefusedError(kind, message)`.
- Produces: `unlit.modules.runs.adapters.board_runstore_milestone_statuses.BoardRunstoreMilestoneStatuses(workflow,
  runstore)`; `workflow` has `read_card(cmd: ReadCard) -> ReadCardResult`, `runstore` has
  `runs(cmd: ListRuns) -> RunsResult`. It fills `MilestoneStatuses` with the six methods `card_status`,
  `latest_run_status`, `run_is_live`, `run_status`, `runs_milestone`, `live_milestone_runs`. Task 2 relies on this
  constructor being wired in `app.py` as `BoardRunstoreMilestoneStatuses(workflow, runstore)`.

- [ ] **Step 1: Check where the file goes**

Run: `uv run xarch where unlit/modules/runs/adapters/board_runstore_milestone_statuses.py`
Expected: `part: adapters/ in module 'runs'`, `may import: ... any module's contract/`, and
`tested by: unit tier: tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py` with exactly:

```python
"""Unit: `BoardRunstoreMilestoneStatuses` answers `MilestoneStatuses` over `workflow`'s controller and `runstore`'s
controller, one command per call. `card_status` sends one `ReadCard(root, milestone_id)` and nothing to `runstore`: a
`CardRead` answers the card's status unchanged, a `BoardRefused` raises `BoardError` with the board's message and its
`error_type` (`None` kept `None`), a `StepRefused` raises `BoardError` with the workflow's message and no `error_type`.
Each of the five listing methods sends one `ListRuns(root, all_projects=False, limit=None, before=None)` and nothing to
`workflow`, reads the listing newest first, counts a lease live only when its `live` is `True`, and turns a `RunsRefused`
into `RecordsRefusedError` with its kind and message."""
from collections.abc import Callable
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.board_runstore_milestone_statuses import BoardRunstoreMilestoneStatuses
from unlit.modules.runs.domain.errors import BoardError, RecordsRefusedError
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsResult, RunsShown
from unlit.modules.workflow.contract import BoardRefused, Card, CardRead, ReadCard, ReadCardResult, StepRefused

ROOT = Path("/w/repo")
LISTED = ListRuns(repo_dir=ROOT, all_projects=False, limit=None, before=None)


def _run(run_id: str, milestone_id: str | None, story_id: str | None, status: str, live: object) -> dict[str, object]:
    return {"id": run_id, "milestone_id": milestone_id, "story_id": story_id, "status": status,
            "lease": None if live is None else {"live": live}}


RUNS = [
    _run("r-story", "m1", "s1", "running", True),
    _run("r-m1", "m1", None, "running", True),
    _run("r-m2", "m2", None, "paused", False),
    _run("r-m1-old", "m1", None, "done", None),
    _run("r-loose", None, None, "running", True),
]


class _Workflow:
    """Answers `read_card` with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: ReadCardResult) -> None:
        self.answer = answer
        self.asked: list[ReadCard] = []

    def read_card(self, cmd: ReadCard) -> ReadCardResult:
        self.asked.append(cmd)
        return self.answer


class _Runstore:
    """Answers `runs` with `answer`; keeps each command sent, in order."""

    def __init__(self, answer: RunsResult) -> None:
        self.answer = answer
        self.asked: list[ListRuns] = []

    def runs(self, cmd: ListRuns) -> RunsResult:
        self.asked.append(cmd)
        return self.answer


def _unused_workflow() -> _Workflow:
    return _Workflow(StepRefused("not asked"))


def _listing(runs: list[dict[str, object]]) -> _Runstore:
    return _Runstore(RunsShown({"runs": runs, "as_of_seq": 7, "store_id": "s"}))


def test_card_status_is_the_status_of_the_card_read():
    workflow = _Workflow(CardRead(Card(id="m1", title="M1", status="in_progress")))
    runstore = _listing(RUNS)

    status = BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m1", ROOT)

    assert (status, workflow.asked, runstore.asked) == ("in_progress", [ReadCard(ROOT, "m1")], [])


def test_card_status_board_refused_raises_board_error_with_its_kind():
    workflow = _Workflow(BoardRefused("no card m9", "KeyError"))
    runstore = _listing(RUNS)

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m9", ROOT)

    error = raised.value
    assert (error.message, error.error_type, str(error)) == ("no card m9", "KeyError", "no card m9")
    assert (workflow.asked, runstore.asked) == ([ReadCard(ROOT, "m9")], [])


def test_card_status_board_refused_without_a_kind_keeps_none():
    workflow = _Workflow(BoardRefused("board gone", None))

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, _listing(RUNS)).card_status("m1", ROOT)

    assert (raised.value.message, raised.value.error_type) == ("board gone", None)


def test_card_status_step_refused_raises_board_error_with_no_kind():
    workflow = _Workflow(StepRefused("repo must be absolute"))
    runstore = _listing(RUNS)

    with pytest.raises(BoardError) as raised:
        BoardRunstoreMilestoneStatuses(workflow, runstore).card_status("m1", Path(""))

    error = raised.value
    assert (error.message, error.error_type, str(error)) == ("repo must be absolute", None, "repo must be absolute")
    assert (workflow.asked, runstore.asked) == ([ReadCard(Path(""), "m1")], [])


def test_latest_run_status_is_the_newest_own_run_of_the_milestone():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = (statuses.latest_run_status("m1", ROOT), statuses.latest_run_status("m3", ROOT))

    assert (answers, workflow.asked, runstore.asked) == (("running", None), [], [LISTED, LISTED])


def test_run_is_live_only_for_a_live_lease():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = [statuses.run_is_live(each, ROOT) for each in ("r-m1", "r-m2", "r-m1-old", "r-nobody")]

    assert (answers, workflow.asked, runstore.asked) == ([True, False, False, False], [], [LISTED] * 4)


def test_run_status_is_the_status_of_that_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = (statuses.run_status("r-m2", ROOT), statuses.run_status("r-nobody", ROOT))

    assert (answers, workflow.asked, runstore.asked) == (("paused", None), [], [LISTED, LISTED])


def test_runs_milestone_only_for_the_milestones_own_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)
    statuses = BoardRunstoreMilestoneStatuses(workflow, runstore)

    answers = [statuses.runs_milestone(each, "m1", ROOT) for each in ("r-m1", "r-story", "r-m2", "r-nobody")]

    assert (answers, workflow.asked, runstore.asked) == ([True, False, False, False], [], [LISTED] * 4)


def test_live_milestone_runs_maps_each_live_own_run():
    workflow = _unused_workflow()
    runstore = _listing(RUNS)

    live = BoardRunstoreMilestoneStatuses(workflow, runstore).live_milestone_runs(ROOT)

    assert (live, workflow.asked, runstore.asked) == ({"m1": "r-m1"}, [], [LISTED])


def test_live_milestone_runs_is_empty_when_none_is_live():
    runstore = _listing([_run("r-m2", "m2", None, "paused", False), _run("r-story", "m1", "s1", "running", True)])

    assert BoardRunstoreMilestoneStatuses(_unused_workflow(), runstore).live_milestone_runs(ROOT) == {}


def test_live_milestone_runs_keeps_the_newest_of_two_live_own_runs():
    runstore = _listing([_run("r-new", "m1", None, "running", True), _run("r-old", "m1", None, "running", True)])

    assert BoardRunstoreMilestoneStatuses(_unused_workflow(), runstore).live_milestone_runs(ROOT) == {"m1": "r-new"}


def test_a_truthy_live_that_is_not_true_is_not_live():
    statuses = BoardRunstoreMilestoneStatuses(_unused_workflow(), _listing([_run("r-m1", "m1", None, "running", 1)]))

    assert (statuses.run_is_live("r-m1", ROOT), statuses.live_milestone_runs(ROOT)) == (False, {})


@pytest.mark.parametrize("ask", [
    lambda s: s.latest_run_status("m1", ROOT),
    lambda s: s.run_is_live("r-m1", ROOT),
    lambda s: s.run_status("r-m1", ROOT),
    lambda s: s.runs_milestone("r-m1", "m1", ROOT),
    lambda s: s.live_milestone_runs(ROOT),
], ids=["latest_run_status", "run_is_live", "run_status", "runs_milestone", "live_milestone_runs"])
def test_a_refused_listing_raises_records_refused_error(ask: Callable[[BoardRunstoreMilestoneStatuses], object]):
    workflow = _unused_workflow()
    runstore = _Runstore(RunsRefused("StoreBusyError", "busy"))

    with pytest.raises(RecordsRefusedError) as raised:
        ask(BoardRunstoreMilestoneStatuses(workflow, runstore))

    error = raised.value
    assert (error.kind, error.message, str(error)) == ("StoreBusyError", "busy", "StoreBusyError: busy")
    assert (workflow.asked, runstore.asked) == ([], [LISTED])
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named
'unlit.modules.runs.adapters.board_runstore_milestone_statuses'`.

- [ ] **Step 4: Move the file**

Run: `git mv unlit/bootstrap/board_runstore_milestone_statuses.py unlit/modules/runs/adapters/board_runstore_milestone_statuses.py`

- [ ] **Step 5: Change the moved file's imports, Protocols, constructor, `card_status` and class docstring**

In `unlit/modules/runs/adapters/board_runstore_milestone_statuses.py`, replace everything from the first line down to and
including the body of `card_status` (today the lines from `from pathlib import Path` to
`return self._board.show(milestone_id, repo_dir=root).status`) with exactly:

```python
from pathlib import Path
from typing import Protocol, cast

from unlit.modules.runs.domain.errors import BoardError, RecordsRefusedError
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsResult, RunsShown
from unlit.modules.workflow.contract import BoardRefused, CardRead, ReadCard, ReadCardResult, StepRefused


class _Workflow(Protocol):
    def read_card(self, cmd: ReadCard) -> ReadCardResult: ...


class _Runs(Protocol):
    def runs(self, cmd: ListRuns) -> RunsResult: ...


class BoardRunstoreMilestoneStatuses:
    """`MilestoneStatuses` over the `workflow` module's `ReadCard` and the `runstore` module's run listing, called
    in-process. `card_status` answers the card's status as the board gives it; a refusal by the board raises `BoardError`
    with the board's message and `error_type`, a refusal of the input by the workflow raises `BoardError` with its message
    and no `error_type`. A refused listing raises `RecordsRefusedError` with the store's kind and message. A lease counts
    as live only when its `live` is `True`."""

    def __init__(self, workflow: _Workflow, runstore: _Runs) -> None:
        self._workflow = workflow
        self._runstore = runstore

    def card_status(self, milestone_id: str, root: Path) -> str:
        match self._workflow.read_card(ReadCard(root, milestone_id)):
            case CardRead(card):
                return card.status
            case BoardRefused(message, error_type):
                raise BoardError(message, error_type=error_type)
            case StepRefused(message):
                raise BoardError(message)
```

Leave `latest_run_status`, `run_is_live`, `run_status`, `runs_milestone`, `live_milestone_runs`, `_run` and `_listed`
exactly as they are.

- [ ] **Step 6: Repoint `app.py` to the new home and build it with `workflow`**

In `unlit/bootstrap/app.py`, delete line 10:

```python
from unlit.bootstrap.board_runstore_milestone_statuses import BoardRunstoreMilestoneStatuses
```

and add, in the sorted block of `unlit.modules.runs.adapters` imports, right before
`from unlit.modules.runs.adapters.grafo_graph_runner import GrafoGraphRunner`:

```python
from unlit.modules.runs.adapters.board_runstore_milestone_statuses import BoardRunstoreMilestoneStatuses
```

In `_runs`, change

```python
        statuses=BoardRunstoreMilestoneStatuses(runs_board, runstore),
```

to

```python
        statuses=BoardRunstoreMilestoneStatuses(workflow, runstore),
```

- [ ] **Step 7: Run the new test and the services that script statuses**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`
Expected: PASS (17 tests: 12 plain, 5 parametrized).

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/services/test_board_run_service.py tests/acceptance/test_runs.py`
Expected: PASS, no test edited.

Run: `uv run ruff check unlit/modules/runs/adapters/board_runstore_milestone_statuses.py unlit/bootstrap/app.py tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`
Expected: `All checks passed!` (if the import order is flagged, fix it by hand to ruff's order; never add `# noqa`).

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py unlit/modules/runs/adapters/board_runstore_milestone_statuses.py unlit/bootstrap/app.py
git commit -m "feat(runs): move the milestone statuses adapter into runs and read a card through ReadCard

Plan-Hash: <hash>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(`git status` must show the move as `renamed:`; `git diff -M --stat HEAD~1` shows the file as a rename.)

---

### Task 2: the program runs on `WorkflowRunsBoard`; `board_module_runs_board.py` deleted

**Files:**
- Modify: `unlit/bootstrap/app.py` (line 9 import, `_runs` call site at lines 291-294, `_runs` at lines 759-785)
- Delete: `unlit/bootstrap/board_module_runs_board.py` (`git rm`)
- Modify: `unlit/modules/runs/application/ports/runs_board.py:10` (one docstring sentence)
- Test (unedited, the proof): `tests/modules/runs/adapters/test_workflow_runs_board.py`,
  `tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py`, `tests/acceptance/test_runs.py`,
  `tests/acceptance/test_composition.py`, `tests/acceptance/test_edges.py`, `tests/acceptance/test_workflow_board.py`,
  `tests/modules/runs/application/services/test_live_board_service.py`,
  `tests/modules/runs/application/services/test_board_run_service.py`

**Interfaces:**
- Consumes: `unlit.modules.runs.adapters.workflow_runs_board.WorkflowRunsBoard(workflow)` (cards 4.5 and 4.6; not
  changed here), whose `workflow` has `read_board_roots`, `read_card_tree`, `read_card`, `add_card_comment`,
  `list_card_comments`, `hold_board_lock` — `WorkflowController` has them all. `BoardRunstoreMilestoneStatuses(workflow,
  runstore)` from Task 1.
- Produces: `_runs(*, settings, clock, runstore, harness, workflow, profile) -> tuple[RunsPorts, RunsController]`;
  `RunsPorts.board` is a `WorkflowRunsBoard`. `App.workflow_board` and `BoardModuleBoard` unchanged.

- [ ] **Step 1: See the deleted file's users (red check)**

Run: `grep -rn "board_module_runs_board\|BoardModuleRunsBoard" unlit tests`
Expected now: two hits in `unlit/bootstrap/app.py` (the import on line 9 and `runs_board = BoardModuleRunsBoard(board)`)
plus the file itself. After Step 4 this command must print nothing.

- [ ] **Step 2: Switch `_runs` to `WorkflowRunsBoard` and drop its `board` parameter**

In `unlit/bootstrap/app.py`:

Delete line 9:

```python
from unlit.bootstrap.board_module_runs_board import BoardModuleRunsBoard
```

Add, in the sorted block of `unlit.modules.runs.adapters` imports, right after
`from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps` and before
`from unlit.modules.runs.adapters.workflow_subtask_walker import WorkflowSubtaskWalker`:

```python
from unlit.modules.runs.adapters.workflow_runs_board import WorkflowRunsBoard
```

Change the call site in `build` from

```python
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, board=workflow_board,
        profile=profile,
    )
```

to

```python
    runs_ports, runs = _runs(
        settings=settings, clock=clock, runstore=runstore, harness=harness, workflow=workflow, profile=profile,
    )
```

Change the head of `_runs` from

```python
def _runs(
    *,
    settings: Settings,
    clock: Clock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    board: BoardModuleBoard,
    profile: ProfileController,
) -> tuple[RunsPorts, RunsController]:
```

to

```python
def _runs(
    *,
    settings: Settings,
    clock: Clock,
    runstore: RunstoreController,
    harness: HarnessController,
    workflow: WorkflowController,
    profile: ProfileController,
) -> tuple[RunsPorts, RunsController]:
```

and, in its body, change

```python
    runs_board = BoardModuleRunsBoard(board)
    ports = RunsPorts(
        records=RunstoreRunRecords(runstore),
        outbox=RunstoreOutboxRecords(runstore),
        board=runs_board,
```

to

```python
    ports = RunsPorts(
        records=RunstoreRunRecords(runstore),
        outbox=RunstoreOutboxRecords(runstore),
        board=WorkflowRunsBoard(workflow),
```

Leave `workflow_board = BoardModuleBoard(board, harness, files)`, its use by `_workflow`, `App.workflow_board` and the
import of `BoardModuleBoard` (still used by `App`, `build` and `_workflow`) as they are.

- [ ] **Step 3: Delete the translating class**

Run: `git rm unlit/bootstrap/board_module_runs_board.py`

- [ ] **Step 4: Check `unlit/bootstrap/` and the imports**

Run: `ls unlit/bootstrap/`
Expected: only `__init__.py`, `app.py`, `edges.py`, `main.py`, `migrations`, `ports.py`, `settings.py` (and
`__pycache__`).

Run: `grep -rn "board_module_runs_board\|BoardModuleRunsBoard\|bootstrap.board_runstore_milestone_statuses" unlit tests`
Expected: no output.

- [ ] **Step 5: Change the `RunsBoard` docstring sentence**

In `unlit/modules/runs/application/ports/runs_board.py`, change the class docstring from

```python
    """The board `runs` reads its milestones and cards from and writes its comments to.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """
```

to

```python
    """The board `runs` reads its milestones and cards from and writes its comments to.

    `repo_dir` names the directory whose board is meant; a call that names no absolute `repo_dir` is refused with the
    method's own error (`BoardError`; `BoardLockError` for `write_lock`). Every failure of an operation is a `BoardError`
    carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """
```

No signature, default or method docstring changes.

- [ ] **Step 6: Run the existing suites that pin the board's behavior, unedited**

Run: `timeout 600 uv run pytest -q -n 4 tests/modules/runs/adapters/test_workflow_runs_board.py tests/modules/runs/adapters/test_board_runstore_milestone_statuses.py tests/acceptance/test_runs.py tests/acceptance/test_composition.py tests/acceptance/test_edges.py tests/acceptance/test_workflow_board.py tests/modules/runs/application/services/test_live_board_service.py tests/modules/runs/application/services/test_board_run_service.py`
Expected: PASS. If any of these fails and would need an edit to pass, stop and report it (spec 4.2 stop condition);
do not edit the test.

Run: `uv run ruff check unlit/bootstrap/app.py unlit/modules/runs/application/ports/runs_board.py`
Expected: `All checks passed!`

Run: `git diff -M --numstat dev...HEAD; git diff -M --numstat`
Expected: about 215 counted changed lines over both tasks plus the moved file as a rename; well under 300.

The full gates (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`) are run by the verify
step; `xarch`'s `pass-through` guard must not name `card_status`, and `dead-code.untested` must not name the moved file.

- [ ] **Step 7: Commit**

```bash
git add unlit/bootstrap/app.py unlit/modules/runs/application/ports/runs_board.py
git commit -m "feat(runs): run the program on WorkflowRunsBoard and delete the bootstrap board translator

Plan-Hash: <hash>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

(`git rm` in Step 3 already staged the deletion; `git show --stat HEAD` lists `unlit/bootstrap/board_module_runs_board.py`
as deleted.)

---

## Self-review against the spec

| Spec item | Where |
|---|---|
| 1 Goal: `_runs` builds `WorkflowRunsBoard(workflow)`, no `board` parameter | Task 2 Step 2 |
| 1 Goal: `board_module_runs_board.py` deleted | Task 2 Steps 3-4 |
| 1 Goal / 3.1: statuses moved to `runs/adapters/`, built with `workflow`, `card_status` sends `ReadCard` and translates | Task 1 Steps 4-6 |
| 3.1 the five listing methods unchanged, one `ListRuns` each, nothing to `workflow` | Task 1 Step 5 (left as is), Step 2 tests |
| 3.1 `RunsRefused` → `RecordsRefusedError` for each of the five | Task 1 Step 2, parametrized test |
| 3.1 docstring names `ReadCard`, the run listing, `BoardError`, `RecordsRefusedError`; no `RunsBoard` | Task 1 Step 5 |
| 3.2 `RunsBoard` docstring sentence | Task 2 Step 5 |
| 3.3 wiring; `App.workflow_board` unchanged | Task 1 Step 6, Task 2 Step 2 |
| 3.4 `ls unlit/bootstrap/`, no import of the two old paths | Task 2 Step 4 |
| 3.5 error paths | Task 1 tests (board refusal, workflow refusal with an empty root, refused listing, unknown run id); `repo_dir=None` pinned by the unedited `test_workflow_runs_board.py` (Task 2 Step 6) |
| 4.1 the new unit test, every row of its table, `ROOT = Path("/w/repo")`, two private stubs with `asked`, the five-entry scripted listing | Task 1 Step 2 |
| 4.2 existing tests unedited, stop condition | Task 2 Step 6, Global Constraints |
| 4.3 gates | Task 2 Step 6 note; the verify step |
| 5 out of scope: `App.workflow_board`, `BoardModuleBoard`, `WorkflowRunsBoard`, contracts, signatures | not touched by any step |

Placeholder scan: the only `<hash>` is the run's `Plan-Hash`, which exists only after the docs commit; Global Constraints
says where to copy it from. Types: `BoardRunstoreMilestoneStatuses(workflow, runstore)`, `ReadCard(repo, card_id)`,
`BoardRefused(message, error_type)`, `StepRefused(message)`, `ListRuns(repo_dir, all_projects, limit, before)` match the
contract files read for this plan. Review Focus: each of the five lines has its test in Task 1.

---

## The spec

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
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text fb17fc7a -->
