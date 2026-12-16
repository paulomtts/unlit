# RC.51 tests(workflow): delete the old rig and what is left of the workflow fakes; empty LEGACY_WORKFLOW Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `LEGACY_WORKFLOW` is empty, the three workflow journals leave `LEGACY_MOCKS`, and the workflow fakes, helpers and
port tests that nothing names are deleted.

**Architecture:** four test files still build the controller through `helpers.py`, so they move to `wired(...)` first
(Tasks 1 and 2). A new helper, `no_wait_controller(w)`, is the controller as `bootstrap/` builds it, but its git lock waits
for nothing, so a busy lock answers at once. Then the guard is tightened, the dead files go, and the test map's rows name
tests over the real code (Task 3).

**Tech Stack:** Python 3.13, pytest, SQLite, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file; the card is the spec, and its work is prepended below. The milestone's spec and plan
are on the local branch `docs/real-code-tests-spec` (or `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 51).

## The card's work (the spec of this plan)

- Delete `helpers.py`, `walk_rig.py`, the support files nothing names (`services/declared_workflows.py`,
  `services/*_answers.py` when unused) and `tests/modules/workflow/application/ports/` (15 files).
- Delete what is left of the twelve workflow fakes, except `FakeBoardPort` (RC.77 deletes it).
- Empty `LEGACY_WORKFLOW`; the journals leave `LEGACY_MOCKS`.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under `Dropped:` as
  `<id>: fake-only` or `<id>: moved to <test id>`.
- A row of `docs/project/engine-test-map/` that names a removed test is updated.
- An assertion on what an own-code fake recorded becomes one on the `Result`, on a real read, or on what an edge fake
  recorded. A failure is a fake edge scripted to fail, or a real condition in the sandbox.
- Each moved test is first seen failing with its outcome flipped. A test over 1 s is fixed or named in the report.
- Out of scope: every other module's tests, `unlit/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`, `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`.

## Global Constraints

- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only: no history, no
  implementation, no comparison with `am`.
- Fakes only for the edges; never a new fake for `unlit`'s own code, disk or SQLite.
- Never loosen the profile, a guard, a gate or an existing test; `tests/architecture/test_rules.py` and
  `architecture/unlit/unlit.yaml` are not edited, and `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The pinned `am` checkout is read, never edited.
- The repository is public: no private project name, personal path or personal detail.
- Push nothing; never call `unlit run` or `unlit resume`.
- Every commit message ends with the trailer `Plan-Hash: <hash>`, with the value the brief's `## plan_hash` gives.

## What the code says (the code wins over the card)

The code below was tried in a scratch copy of this branch first: the moved tests pass, the map guard finds no missing test,
and `ruff` and `xarch check --strict` are clean after each task.

- **The card says "none to migrate". Four files do still need it.** RC.32 left `test_ensure_worktree.py`, `test_merge_tip.py`,
  `test_refresh_repository.py` and `test_set_card_status.py` (28 ids) on `helpers.py`, because `wired` had no `busy` then.
  It has it now, and no other card covers them. They are small, so this card moves them; nothing is dropped from them.
- **The controller of `wired` waits ten minutes for a busy git lock.** `HarnessRepositoryLock` is built with the harness's
  default wait, on the real clock. The service tests use `no_wait_lock(w)`; `no_wait_controller(w)` is the same for the
  controller. `unlit/` is not changed.
- **`walk_rig.py` and `FakeStopCheck` are already gone.** Ten names are left in `LEGACY_WORKFLOW`.
- **The three `services/*_answers.py` files stay.** Migrated tests use them. `docs_commit_answers.py` is not touched.
- **`ports/` holds 14 test files and `__init__.py`,** 175 ids. `FakeBoardPort`, `FakeGitPort`, `FakeCommandRunner` and
  `FakeSleeper` stay and lose their port tests, as the card says.
- **103 rows of the test map name a deleted port test.** 93 are about the board, and nearly all of their cases already run
  on the real board, under the same id, in `tests/acceptance/test_workflow_board.py`.
- **Map prose is left to RC.78.** Findings and replay notes that only mention a deleted fake's name are not rows and name no
  test. This card changes a finding only where it describes a deleted port test.

## Review Focus

1. A busy git lock, asked through the controller: it must answer `RepositoryBusy` at once and run no git command, never wait
   ten minutes. Task 1 pins it (`test_no_wait_controller_reports_a_lock_held_elsewhere_at_once`, and the busy row of each of
   the three files).
2. `no_wait_controller` drifting from the controller `bootstrap/` builds: the same command must give the same answer and the
   same git calls. Task 1 pins it (`test_no_wait_controller_answers_and_calls_git_as_the_wired_controller`).
3. A status written while the board's lock is refused: the error must reach the caller and no card may change. Task 2 pins it
   (`test_a_lock_not_taken_propagates`, which reads every card back).
4. A relative `repo` given to `set_card_status`: it must be refused before any lock is taken, in any folder. Task 2 pins it
   (the `locked` column reads the lock files on disk).
5. A map row that names a test that does not prove the same case. Task 3 pins that each named function exists
   (`test_every_map_row_names_a_test_that_exists`), and its script checks every `moved to` id; the reviewer reads the rows.

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/workflow/application/wired.py` | modify | gains `no_wait_controller`; `declared_parts` takes a git and a lock |
| `tests/modules/workflow/application/test_wired.py` | modify | proves `no_wait_controller` |
| `tests/modules/workflow/application/services/integrate_answers.py` | modify | `REPO` and `WT` are the sandbox's |
| `tests/modules/workflow/application/test_{refresh_repository,ensure_worktree,merge_tip}.py` | modify | run the real code |
| `tests/modules/workflow/application/test_set_card_status.py` | rewrite | runs over the real board |
| `tests/architecture/test_fakes_are_edges.py` | modify | `LEGACY_WORKFLOW` empty; three journals gone from `LEGACY_MOCKS` |
| `tests/modules/workflow/application/{helpers.py,services/declared_workflows.py,ports/}` | delete | |
| ten files of `tests/fakes/` | delete | |
| twelve files of `docs/project/engine-test-map/` | modify | rows name real-code tests |

---

### Task 1: the three git use cases run the real code

**Files:**
- Modify: `tests/modules/workflow/application/wired.py`
- Modify: `tests/modules/workflow/application/services/integrate_answers.py:1-12`
- Test: `tests/modules/workflow/application/test_wired.py`, `test_refresh_repository.py`, `test_ensure_worktree.py`,
  `test_merge_tip.py` (same folder)

**Interfaces:**
- Consumes (they exist): `wired(git=, folders=, busy=) -> Wired`; `no_wait_lock(w) -> RepositoryLock`;
  `lock_path(repo, name="git") -> Path`; `walk_service(w) -> WalkService`; `Watched(git, repo, busy=False)`,
  `journal(git, watched) -> list[list[str]]`, `LOCK` and `UNLOCK` of `services/worktree_answers.py`.
- Produces: `no_wait_controller(w: Wired, git: GitPort | None = None) -> WorkflowController`;
  `declared_parts(w: Wired, git: GitPort | None = None, lock: RepositoryLock | None = None) -> Declared`.

- [ ] **Step 1: Record the ids**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/test_{ensure_worktree,merge_tip,refresh_repository,set_card_status}.py | grep :: > /tmp/rc51-before.txt
wc -l /tmp/rc51-before.txt
```

Expected: `28`.

- [ ] **Step 2: Write the failing tests of `no_wait_controller`**

In `tests/modules/workflow/application/test_wired.py`, add `no_wait_controller,` on its own line just before
`no_wait_lock,` in the import from `wired`, and replace the import from the contract with:

```python
from unlit.modules.workflow.contract import AgentSettings, DescribeWorkflows, RefreshRepository, RepositoryBusy, WalkSubtask
```

Append to the file:

```python
def test_no_wait_controller_answers_and_calls_git_as_the_wired_controller():
    remote, prune = ("-C", str(REPO), "remote"), ("-C", str(REPO), "worktree", "prune")
    w = wired(git={remote: "", prune: ""})
    own = FakeGitPort({remote: "", prune: ""})

    wired_answer = w.workflow.refresh_repository(RefreshRepository(REPO))
    answer = no_wait_controller(w, own).refresh_repository(RefreshRepository(REPO))

    assert (answer, own.calls, w.fakes.git.calls) == (wired_answer, [list(remote), list(prune)], [list(remote), list(prune)])
    assert no_wait_controller(w).describe_workflows(DescribeWorkflows(2)) == w.workflow.describe_workflows(DescribeWorkflows(2))


def test_no_wait_controller_reports_a_lock_held_elsewhere_at_once():
    w = wired(busy=[REPO])

    result = no_wait_controller(w).refresh_repository(RefreshRepository(REPO))

    assert (result, w.fakes.git.calls) == (
        RepositoryBusy(str(REPO), f"timed out after 0s waiting for the git lock {lock_path(REPO)}"), [])
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: collection error, `ImportError: cannot import name 'no_wait_controller'`.

- [ ] **Step 4: Add `no_wait_controller`**

In `tests/modules/workflow/application/wired.py`, add these four imports, each in its alphabetical place:

```python
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.repository_git_service import RepositoryGitService
from unlit.modules.workflow.application.services.suite_verdict_service import SuiteVerdictService
```

Replace `__all__` with:

```python
__all__ = [
    "BASE", "BRANCH", "REPO", "WT", "Declared", "Wired", "controller", "declared_parts", "declared_workflows",
    "held_elsewhere", "lock_free", "lock_path", "no_wait_controller", "no_wait_lock", "relocated", "released", "running",
    "walk_service", "wired",
]
```

Replace the head of `declared_parts`, from its `def` line to the line that builds `worktree`, with this (the lines from
`plan_check = ...` on stay as they are):

```python
def declared_parts(w: Wired, git: GitPort | None = None, lock: RepositoryLock | None = None) -> Declared:
    """The declared workflows as `bootstrap/` builds them, over `w`'s workflow ports and its git, command runner and
    clock fakes, with the services their steps and gates are bound to: each workflow the service gives digests as the
    one `w.workflow` describes and explains for the same arguments. `git` and `lock`, when given, stand in for `w`'s git
    fake and its repository lock."""
    ports, runner = w.app.ports.workflow, w.fakes.commands
    git = w.fakes.git if git is None else git
    lock = ports.lock if lock is None else lock
    worktree = WorktreeService(git, ports.files, lock, StaleBaseService(git, lock))
```

Add this function after `walk_service` and before `running`:

```python
def no_wait_controller(w: Wired, git: GitPort | None = None) -> WorkflowController:
    """The workflow controller as `bootstrap/` builds it, over `w`'s workflow ports and edge fakes, but with
    `no_wait_lock(w)` as its repository lock: a git lock held elsewhere is reported busy at once. `git`, when given,
    stands in for `w`'s git fake. Its walk is `walk_service(w)`, which waits for the lock as `w.workflow` does."""
    git, lock = w.fakes.git if git is None else git, no_wait_lock(w)
    parts = declared_parts(w, git, lock)
    return WorkflowController(
        walk_service(w), worktree=parts.worktree, integrate=IntegrateService(git, parts.worktree),
        merge_gate=parts.merge_gate, repository=RepositoryGitService(git, lock), suite=SuiteVerdictService(parts.verify),
        checks=parts.checks, rollup=parts.rollup, workflows=parts.service,
    )
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/test_wired.py`
Expected: all pass.

- [ ] **Step 6: Move `test_refresh_repository.py`**

Replace the import of `step_parts` with:

```python
from tests.modules.workflow.application.services.worktree_answers import LOCK, REPO, UNLOCK, Watched, journal
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
```

Delete the lines `REPO = "/abs/repo"`, `LOCK = ("lock", REPO)` and `UNLOCK = ("unlock", REPO)`. Replace `BUSY_MESSAGE` with:

```python
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"
```

The table `REFRESH` stays as it is. Replace the two test functions with:

```python
@pytest.mark.parametrize("given, busy, when, then, calls", REFRESH)
def test_refresh_repository(given, busy, when, then, calls):
    w = wired(git=given, busy=busy)
    watched = Watched(w.fakes.git, REPO, busy=REPO in busy)

    result = no_wait_controller(w, watched).refresh_repository(when)

    assert (result, [tuple(call) for call in journal(w.fakes.git, watched)]) == (then, calls)


def test_only_the_fetch_is_given_a_time_limit():
    w = wired(git={REMOTE: "origin\n", FETCH: "", PRUNE: ""})

    w.workflow.refresh_repository(RefreshRepository(Path(REPO)))

    assert [(tuple(argv), timeout) for argv, timeout in w.fakes.git.timeouts] == [(FETCH, 600.0)]
```

`Watched` asks the real lock at each git call, so `LOCK` and `UNLOCK` in `calls` now say when the real lock was held.

- [ ] **Step 7: Move `test_ensure_worktree.py`**

Delete the imports of `FakeFiles` and `step_parts`. After the last import from `worktree_answers`, add:

```python
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
```

Replace `BUSY_MESSAGE` and the test function (the table `ENSURE` stays):

```python
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"
```

```python
@pytest.mark.parametrize("given, folders, busy, when, then", ENSURE)
def test_ensure_worktree(given, folders, busy, when, then):
    w = wired(git=given, folders=folders, busy=busy)

    assert no_wait_controller(w).ensure_worktree(when) == then
```

- [ ] **Step 8: Move `test_merge_tip.py` and the constants it takes**

In `tests/modules/workflow/application/services/integrate_answers.py`, delete `REPO = "/abs/repo"` and `WT = "/abs/wt"`, and
make the module's docstring and first imports:

```python
"""What git answers `IntegrateService.merge_tip` and `MergeGateService`, as `FakeGitPort` scripts: the arguments' usual
values, the argv of each command the two services run, git's printed answers, and the answers and calls of the states a
merge meets. Every builder takes the repository as `repo` (`REPO`, in the sandbox, unless given) and the integration
worktree as `worktree` (`WT`, in the sandbox, unless given)."""

from tests.modules.workflow.application.services.worktree_answers import REPO as REPO
from tests.modules.workflow.application.services.worktree_answers import WT as WT
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from unlit.modules.workflow.domain.errors import GitError
```

In `test_merge_tip.py`, delete the imports of `FakeFiles` and `step_parts`. After the import from `integrate_answers`, add:

```python
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
```

Replace `BUSY_MESSAGE` and the test function (the table `MERGES` stays):

```python
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"
```

```python
@pytest.mark.parametrize("given, folders, busy, when, then", MERGES)
def test_merge_tip(given, folders, busy, when, then):
    w = wired(git=given, folders=folders, busy=busy)

    assert no_wait_controller(w).merge_tip(when) == then
```

- [ ] **Step 9: Run the three files**

Run: `uv run pytest -q --durations=5 tests/modules/workflow/application/test_{refresh_repository,ensure_worktree,merge_tip}.py`
Expected: 24 passed, none over 1 s.

- [ ] **Step 10: See the rows fail for the right reason**

Flip the outcomes in the working files, run, and read each failure: the real outcome shown must be the one the id names.

```bash
cp -r tests/modules/workflow/application /tmp/rc51-application
sed -i 's/RepositoryRefreshed(True), \[LOCK/RepositoryRefreshed(False), [LOCK/; s/RepositoryBusy(REPO, BUSY_MESSAGE)/RepositoryBusy(REPO, "x")/; s/GitFailed(str(/GitFailed("x" + str(/; s/StepRefused("/StepRefused("x/; s/MergeInProgress(WT, str/MergeInProgress("x", str/; s/WorktreeEnsured(BRANCH, WT/WorktreeEnsured("x", WT/; s/TipMerged(True, False/TipMerged(False, False/' tests/modules/workflow/application/test_{refresh_repository,ensure_worktree,merge_tip}.py
uv run pytest -q tests/modules/workflow/application/test_{refresh_repository,ensure_worktree,merge_tip}.py
cp /tmp/rc51-application/test_{refresh_repository,ensure_worktree,merge_tip}.py tests/modules/workflow/application/
rm -r /tmp/rc51-application
```

Expected: 18 failed, 6 passed (the rows whose outcome the command does not flip). The busy rows fail with
`RepositoryBusy(repo='.../repo', message='timed out after 0s waiting for the git lock ...')`. After the copy back, 24 pass.

- [ ] **Step 11: Check and commit**

```bash
uv run ruff check && uv run xarch check --strict && uv run pytest -q tests/modules/workflow/application
git add tests/modules/workflow/application
git commit -m "tests(workflow): refresh_repository, ensure_worktree, merge_tip run the real code" -m "RC.32 left these files on the old rig until wired had a busy lock. no_wait_controller is the controller as bootstrap builds it, with a git lock that waits for nothing, so a lock held elsewhere answers at once." -m "Plan-Hash: <the value of the brief's plan_hash section>"
```

---

### Task 2: `set_card_status` runs over the real board

**Files:**
- Test: `tests/modules/workflow/application/test_set_card_status.py` (rewritten)

**Interfaces:**
- Consumes (they exist): `wired(cards=) -> Wired`; `w.app.workflow_board.show(card_id, repo_dir=) -> Card`;
  `lock_path(REPO, "board") -> Path`; `no_wait_lock(w).held(repo)`.
- Produces: nothing a later task uses.

- [ ] **Step 1: Replace the file**

A project lock's file is made when the lock is taken and is never deleted. So the table removes the board lock files once the
cards are on the board, and the files there after the call say which board locks the call took. For the refused lock, the
thread already holds the repository's git lock, and the real lock refuses to take a second one (`LockOrderError`).

```python
"""Integration: a card's status written on the board and rolled up its ancestors, answered as a result through the
controller."""

from collections.abc import Iterable
from pathlib import Path
from uuid import UUID

import pytest

from tests.modules.workflow.application.wired import REPO, Wired, lock_path, no_wait_lock, wired
from unlit.modules.workflow.contract import BoardFailed, Card, CardStatusSet, SetCardStatus, StepRefused
from unlit.modules.workflow.domain.errors import BoardLockError

MILESTONE, STORY, FINISHED, OPEN = (str(UUID(int=number)) for number in range(101, 105))
CARDS = (
    Card(id=MILESTONE, title="Milestone", status="in_progress"),
    Card(id=STORY, title="Story", status="in_progress", parent_id=MILESTONE),
    Card(id=FINISHED, title="Finished subtask", status="done", parent_id=STORY),
    Card(id=OPEN, title="Open subtask", status="in_progress", parent_id=STORY),
)
AS_GIVEN = {card.id: card.status for card in CARDS}
BOARD_LOCK = lock_path(REPO, "board")


def statuses(w: Wired) -> dict[str, str]:
    """The status the real board shows for each of `CARDS`, by card id."""
    return {card.id: w.app.workflow_board.show(card.id, repo_dir=REPO).status for card in CARDS}


def board_locks() -> list[Path]:
    """The board lock files on disk, of whichever repository."""
    return sorted(BOARD_LOCK.parent.glob("*.board.lock"))


def boarded(cards: Iterable[Card]) -> Wired:
    """The wired program with `cards` on its board and no board lock file left, so a file there later is a lock taken
    since."""
    w = wired(cards=cards)
    for path in board_locks():
        path.unlink()
    return w


@pytest.mark.parametrize("given, when, then, stored, locked", [
    pytest.param(CARDS, SetCardStatus(REPO, OPEN, "done"), CardStatusSet(OPEN, "done"), dict.fromkeys(AS_GIVEN, "done"),
                 [BOARD_LOCK], id="a status is written and rolled up to the milestone"),
    pytest.param(CARDS, SetCardStatus(REPO, "no-such-card", "done"),
                 BoardFailed("no card, issue, or document with id no-such-card"), AS_GIVEN, [BOARD_LOCK],
                 id="an unknown card is a board failure"),
    pytest.param(CARDS, SetCardStatus(Path("repo"), OPEN, "done"),
                 StepRefused("set_card_status needs an absolute path for repo, got PosixPath('repo')"), AS_GIVEN, [],
                 id="a relative repo is refused before the board"),
])
def test_set_card_status(given, when, then, stored, locked):
    w = boarded(given)

    result = w.workflow.set_card_status(when)
    taken = board_locks()

    assert (result, taken, statuses(w)) == (then, locked, stored)


def test_a_lock_not_taken_propagates():
    w = wired(cards=CARDS)

    with no_wait_lock(w).held(str(REPO)), pytest.raises(BoardLockError) as raised:
        w.workflow.set_card_status(SetCardStatus(REPO, OPEN, "done"))

    assert (raised.value.kind, raised.value.message.startswith(f"{BOARD_LOCK}: "), statuses(w)) == (
        "LockOrderError", True, AS_GIVEN)
```

- [ ] **Step 2: Run it**

Run: `uv run pytest -q --durations=5 tests/modules/workflow/application/test_set_card_status.py`
Expected: 4 passed, none over 1 s.

- [ ] **Step 3: See the rows fail for the right reason**

```bash
cp tests/modules/workflow/application/test_set_card_status.py /tmp/rc51-set-card.py
sed -i 's/CardStatusSet(OPEN, "done")/CardStatusSet(OPEN, "x")/; s/BoardFailed("no/BoardFailed("xno/; s/StepRefused("/StepRefused("x/; s/"LockOrderError", True/"x", True/' tests/modules/workflow/application/test_set_card_status.py
uv run pytest -q tests/modules/workflow/application/test_set_card_status.py
cp /tmp/rc51-set-card.py tests/modules/workflow/application/test_set_card_status.py
```

Expected: 4 failed, each showing the real outcome the id names. After the copy back, 4 pass.

- [ ] **Step 4: Check that no id went**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/test_{ensure_worktree,merge_tip,refresh_repository,set_card_status}.py | grep :: | diff /tmp/rc51-before.txt -
grep -rln "workflow.application.helpers" tests
```

Expected: no output from either command.

- [ ] **Step 5: Check and commit**

```bash
uv run ruff check && uv run xarch check --strict
git add tests/modules/workflow/application/test_set_card_status.py
git commit -m "tests(workflow): set_card_status runs the real code" -m "The cards are on the real board and are read back from it; the lock files on disk say which board lock was taken." -m "Plan-Hash: <the value of the brief's plan_hash section>"
```

---

### Task 3: delete the old rig, the ten fakes and the port tests

**Files:**
- Modify: `tests/architecture/test_fakes_are_edges.py:41-52,98-106`
- Delete: `tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/application/services/declared_workflows.py`,
  `tests/modules/workflow/application/ports/`
- Delete: `tests/fakes/fake_agent_launcher.py`, `fake_recorded_runs.py`, `fake_repository_lock.py`, `fake_subtask_engine.py`,
  `fake_files.py`, `fake_dispatch_files.py`, `fake_suite_logs.py`, `fake_scratch.py`, `fake_repo_doc_reader.py`,
  `fake_role_files.py`
- Modify: `README.md` and `test_{board,fake_board,worktree,stale_base,docs_commit,plan_check,loader,prompt,verify,engine,dispatch}.md`
  in `docs/project/engine-test-map/`
- Test: `tests/architecture/test_fakes_are_edges.py`, `tests/architecture/test_map_rows_name_real_tests.py`

**Interfaces:**
- Consumes: Tasks 1 and 2 (nothing imports `helpers.py` any more).
- Produces: `LEGACY_WORKFLOW = ()`; `LEGACY_MOCKS` without `CheckpointJournal`, `PhaseJournal` and `StepJournal`.

- [ ] **Step 1: Record the ids that go**

```bash
uv run pytest --collect-only -q tests/modules/workflow/application/ports > /tmp/rc51-ports.txt
tail -1 /tmp/rc51-ports.txt
```

Expected: `175 tests collected`.

- [ ] **Step 2: Tighten the guard first**

In `tests/architecture/test_fakes_are_edges.py`, replace the whole tuple `LEGACY_WORKFLOW` with the first block and the whole
tuple `LEGACY_MOCKS` with the second. `_LEGACY_TUPLES` stays as it is.

```python
LEGACY_WORKFLOW = ()
```

```python
LEGACY_MOCKS = (
    "DetachFiles",
    "DocumentBackups",
    "RunJournal",
    "StoreFolders",
)
```

- [ ] **Step 3: Run the guard to see it fail**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: 2 failed. `test_every_fake_is_an_edge_or_is_listed_as_still_to_remove` names the ten fakes, and
`test_an_integration_test_mocks_only_an_edge_or_a_port_listed_as_still_to_move` names the three journals.

- [ ] **Step 4: Check that only the dead files name each other, then delete them**

```bash
grep -rlwE "Fake(AgentLauncher|RecordedRuns|RepositoryLock|SubtaskEngine|Files|DispatchFiles|SuiteLogs|Scratch|RepoDocReader|RoleFiles)" tests --include=*.py | sort
grep -rnE "services\.declared_workflows import|workflow\.application\.helpers import" tests
```

Expected: the first lists only `tests/fakes/fake_*.py`, `helpers.py`, `services/declared_workflows.py` and files of `ports/`;
the second only the import inside `helpers.py`. If another file shows, stop and report it.

```bash
git rm -q -r tests/modules/workflow/application/ports
git rm -q tests/modules/workflow/application/helpers.py tests/modules/workflow/application/services/declared_workflows.py
git rm -q tests/fakes/fake_{agent_launcher,recorded_runs,repository_lock,subtask_engine,files,dispatch_files,suite_logs,scratch,repo_doc_reader,role_files}.py
rm -rf tests/modules/workflow/application/ports
```

- [ ] **Step 5: Run the guard to see it pass**

Run: `uv run pytest -q tests/architecture/test_fakes_are_edges.py`
Expected: all pass.

- [ ] **Step 6: See the test map fail**

Run: `uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py`
Expected: 1 failed, `test_every_map_row_names_a_test_that_exists`, with lines such as
`docs/project/engine-test-map/test_board.md:157: P::test_the_fake: no file tests/modules/workflow/application/ports/test_board.py`.

- [ ] **Step 7: Point the rows at the real tests**

Write this script to `/tmp/rc51-repoint.py` (outside the repository; it is not committed) and run it once from the repository
root with `python3 /tmp/rc51-repoint.py`. It asserts that every text it replaces is there exactly once. A failed assertion
leaves some maps already changed: `git checkout docs/project/engine-test-map`, correct the script, and run it again.

What it does: a board row names the same case on the real board (`A`); a case only a fake could show loses its row; the lock
rows name the tests of the real lock; the aliases and bullets of deleted files go; the README's `Added` counts follow
(257 becomes 243).

```python
import re
from pathlib import Path

MAP = Path("docs/project/engine-test-map")


def edit(name, *pairs):
    path = MAP / name
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        assert text.count(old) == 1, (name, text.count(old), old)
        text = text.replace(old, new)
    path.write_text(text, encoding="utf-8")


def lines(name, change):
    path = MAP / name
    kept = [change(line) for line in path.read_text(encoding="utf-8").split("\n")]
    path.write_text("\n".join(line for line in kept if line is not None), encoding="utf-8")


ON_THE_REAL_BOARD = (
    ("P::test_the_fake_records_writes", "A::test_the_real_board_records_writes"),
    ("P::test_the_fake_refuses", "A::test_the_real_board_refuses"),
    ("P::test_a_comment_body_reaches_the_fake_byte_for_byte", "A::test_a_comment_body_reaches_the_real_board_byte_for_byte"),
    ("P::test_the_fake", "A::test_the_real_board"),
    ("P::test_a_refused_write", "A::test_a_refused_write"),
    ("P::test_comment_add_returns", "A::test_comment_add_returns"),
    ("P::test_writes_are_kept", "A::test_writes_are_kept"),
    ("P::test_the_default_comment", "A::test_the_default_comment"),
)
CHILD_ORDER = "`BR::test_children_come_back_oldest_first_and_a_grandchild_is_not_a_child`"


def board_line(line):
    if "| fake only |" in line:
        return None
    if line.startswith("| `test_fake_board_answers_every_argv"):
        return ("| `test_fake_board_answers_every_argv_like_real_brd_for_the_same_card_tree:1272` | reshaped | "
                "`A::test_the_real_board`, `A::test_the_real_board_refuses`, `A::test_the_real_board_records_writes` | there is "
                "no second board to compare: `## The contract on the real board` |")
    if "| both |" in line:
        return re.sub(r"`P::[^`]+`, ", "", line).replace("| both |", "| real board |").replace(
            "the real side blocks", "the test blocks").replace(
            "the real side reads back where the fake reads `writes`", "read back from the board").replace(
            "the real side also runs `am`'s long hostile body", "`am`'s long hostile body included")
    if "| real only |" in line:
        line = line.replace("| real only |", "| real board |")
        return re.sub(r"\| (the fake has no project|the fake holds no issue|`repo_dir` selects nothing on the fake|the fake has no "
                      r"command line) \|$", "| |", line)
    return line


lines("test_board.md", board_line)
edit(
    "test_board.md",
    ("""`tests/modules/workflow/adapters/test_board_module_board.py`; `P` is
`tests/modules/workflow/application/ports/test_board.py`; `D` is `tests/modules/workflow/domain/test_board.py`; `E` is
`tests/modules/workflow/domain/test_errors.py`.""",
     """`tests/modules/workflow/adapters/test_board_module_board.py`; `D` is `tests/modules/workflow/domain/test_board.py`; `E`
is `tests/modules/workflow/domain/test_errors.py`."""),
    ("""1. The fake and the real board share one contract by case, not by code: the same case ids run in `P` (integration,
   over the fake) and in `A` (acceptance, over the wired adapter), and the meta-test proves every row of
   `## One contract, two boards` names tests that exist. One table run on both boards is impossible under the profile:
   an acceptance test may import test code only from `tests/acceptance/` and no fake, an integration test no bootstrap.
   A case added to one side and not the other is caught only in review. Milestone 4, the maintainer's call.""",
     """1. The contract's cases run on the real board alone (`A`, acceptance, over the wired adapter): the port test that
   repeated them over a fake is gone, and the meta-test proves every row of `## The contract on the real board` names
   tests that exist. Closed by card `f910f5f1`."""),
    ("""   has children and all are released, and a blocker id the board does not hold holds the card back. Every case but the
   last runs on both boards under one id; `a blocker not on the board holds the card back` runs on the fake only, since
   the board refuses to seed an unknown blocker. None, by design.""",
     """   has children and all are released, and a blocker id the board does not hold holds the card back. Every case but the
   last runs on the real board (`A`), which refuses to seed an unknown blocker. None, by design."""),
    ("""## One contract, two boards

Each case of the fake's contract tables in `P`, with the test that runs it on each board. `both` runs under the same
id in `P` and `A`; `fake only` and `real only` say why the other board cannot run it.
""",
     """## The contract on the real board

Each case of `BoardPort`'s contract, with the test that runs it on the real board.
"""),
)

SEEDING = "tests/modules/workflow/application/test_wired.py::test_a_card_the_board_cannot_hold_is_refused"
ROWS = {
    "`test_children_are_ordered_by_created_at_not_insertion:127`":
        f"| `test_children_are_ordered_by_created_at_not_insertion:127` | reshaped | {CHILD_ORDER} | the board's own order, proved "
        "where the rows' dates are chosen |",
    "`test_seeding_under_an_unknown_parent_fails_loudly:191`":
        f"| `test_seeding_under_an_unknown_parent_fails_loudly:191` | reshaped | `{SEEDING}[a parent given later]` | `wired` refuses "
        "what it cannot put on the real board |",
    "`test_seeding_a_stored_blocked_status_fails_loudly:392`":
        f"| `test_seeding_a_stored_blocked_status_fails_loudly:392` | reshaped | `{SEEDING}[a blocked status]` | |",
    "`test_seeding_a_duplicate_card_id_fails_loudly:399`":
        f"| `test_seeding_a_duplicate_card_id_fails_loudly:399` | reshaped | `{SEEDING}[an id given twice]` | |",
    "`test_seeding_an_invalid_comment_fails_loudly:415`":
        "| `test_seeding_an_invalid_comment_fails_loudly:415` | reshaped | `A::test_the_real_board_refuses[comment_add on an unknown "
        "card]`, `A::test_the_real_board_refuses[a whitespace-only comment body]` | a comment is seeded by the board's own "
        "`comment_add`; its `link` row is left, as `:196` |",
    "`P::test_the_write_lock_is_reentrant_and_entered_once`":
        "| added | `A::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself` | |",
    "`P::test_the_write_lock_is_free_after_an_error_inside_it`":
        "| added | `A::test_the_lock_is_free_after_a_board_error_inside_it` | |",
    "`P::test_the_write_lock_records_each_repo_dir`": "| added | `RS::test_the_lock_is_taken_for_the_repo_dir_given` | |",
    "`P::test_a_lock_error_raises_on_entry_and_holds_nothing`":
        "| added | `RS::test_a_lock_error_propagates_before_any_board_call` | |",
}
FAKE_ALONE = ("`P::test_the_fake[a blocker not on the board holds the card back]`", "`P::test_seeding_is_not_recorded`",
              "`P::test_calls_say_whether_the_calling_thread_held_the_lock`",
              "`P::test_call_dirs_hold_the_repo_dir_of_every_operation`")


def fake_board_line(line):
    if any(name in line for name in FAKE_ALONE):
        return None
    for name, row in ROWS.items():
        if line.startswith("|") and name in line:
            return row
    for old, new in ON_THE_REAL_BOARD:
        line = line.replace(old, new)
    return line.replace("; `created_at` is kept |", " |").replace("| the seeded comment is dated after the fake's clock |", "| |").replace(
        "| seeded with `FakeBoardPort.block` |", "| |")


edit(
    "test_fake_board.md",
    ("""1. The fake is held to the real board case by case: every case of `P`'s tables that the real board can be seeded for
   runs again under the same id over the wired adapter in `tests/acceptance/test_workflow_board.py`, and the cases
   that run on one board only say why ([test_board.md](test_board.md), `## One contract, two boards`). Closed by card
   `3f7d3404`.""",
     """1. The cases run on the real board itself, over the wired adapter (`A`; [test_board.md](test_board.md), `## The contract
   on the real board`): no port test proves the fake any more, and what only a fake could show is dropped. Closed by
   card `f910f5f1`."""),
    ("""   `blocked_by` ascending by id. The fake now does both, pinned by
   `P::test_the_fake_refuses[set_status to a status outside the board's vocabulary]` and
   `P::test_the_fake[blocked_by lists the ids ascending]`. Closed by card `3f7d3404`.""",
     """   `blocked_by` ascending by id. The fake now does both; the board's own rule is pinned by
   `A::test_the_real_board_refuses[set_status to a status outside the board's vocabulary]` and
   `A::test_the_real_board[blocked_by lists the ids ascending]`. Closed by card `3f7d3404`."""),
    ("""Abbreviations: `P` is `tests/modules/workflow/application/ports/test_board.py`; `D` is
`tests/modules/workflow/domain/test_board.py`.""",
     """Abbreviations: `A` is `tests/acceptance/test_workflow_board.py`; `BR` is
`tests/modules/board/adapters/test_db_card_repo.py`; `RS` is
`tests/modules/workflow/application/services/test_rollup.py`; `D` is `tests/modules/workflow/domain/test_board.py`."""),
)
lines("test_fake_board.md", fake_board_line)

edit(
    "test_worktree.md",
    ("""`tests/modules/workflow/application/services/test_worktree_service.py`; `P` is
`tests/modules/workflow/application/ports/test_git.py`; `F` is `tests/modules/workflow/application/ports/test_files.py`;
`D` is""", """`tests/modules/workflow/application/services/test_worktree_service.py`;
`D` is"""),
    ("""`G` is `tests/git/modules/workflow/adapters/test_git_cli.py`; `PL` is
`tests/modules/workflow/application/ports/test_repository_lock.py`; `HL` is
`tests/modules/harness/adapters/test_process_lock.py`.""",
     """`G` is `tests/git/modules/workflow/adapters/test_git_cli.py`; `HR` is
`tests/modules/workflow/adapters/test_harness_repository_lock.py`; `W` is
`tests/modules/workflow/application/test_wired.py`; `HL` is `tests/modules/harness/adapters/test_process_lock.py`."""),
    ("| | added | `P::test_a_list_answers_one_item_per_call_then_runs_out` | `FakeGitPort` pinned to the port; the file's other tests "
     "likewise |\n", ""),
    ("| | added | `F::test_the_fake_says_whether_two_paths_are_one_place` | `FakeFiles.is_folder` and `.same_place`, beside "
     "`F::test_the_fake_says_whether_a_path_is_a_folder` |\n", ""),
    ("| | added | `PL::test_holding_journals_the_lock_and_its_release` | `FakeRepositoryLock` pinned to the port; the journal given is "
     "kept as that object |\n", ""),
    ("`PL::test_a_block_that_raises_releases_the_lock_and_the_error_propagates` |  |",
     "`HR::test_a_held_lock_is_held_for_the_block_and_released_after_it_raised` | the real adapter |"),
    ("`PL::test_a_busy_repository_times_out_holding_nothing` |  |",
     "`W::test_a_busy_repositorys_real_lock_is_refused_until_released` | the real lock, held by a second holder |"),
    ("`PL::test_another_repository_is_not_busy` |  |", "`W::test_a_busy_repository_never_blocks_another` |  |"),
    ("| | added | `PL::test_busy_may_change_between_holds` |  |\n", ""),
)
edit(
    "test_stale_base.md",
    ("`tests/modules/workflow/application/services/test_stale_base_service.py`; `PL` is\n"
     "`tests/modules/workflow/application/ports/test_repository_lock.py`; `SR` is",
     "`tests/modules/workflow/application/services/test_stale_base_service.py`; `SR` is"),
    ("`unlit/modules/workflow/application/ports/repository_lock.py` and its fake `FakeRepositoryLock`; the adapter",
     "`unlit/modules/workflow/application/ports/repository_lock.py`; the adapter"),
)
edit(
    "test_docs_commit.md",
    ("`F` is `tests/modules/workflow/application/ports/test_files.py`; `DF` is", "`DF` is"),
    ("""`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `SC` is
`tests/modules/workflow/application/ports/test_scratch.py`; `TS` is""",
     "`tests/modules/workflow/application/services/test_docs_backfill_service.py`; `TS` is"),
    ("the port `Scratch`, its fake `FakeScratch` and its adapter `TempScratch`", "the port `Scratch` and its adapter `TempScratch`"),
)
lines("test_docs_commit.md", lambda line: None if line.startswith(("| | added | `F::", "| | added | `SC::")) else line)
edit(
    "test_plan_check.md",
    ("""`tests/modules/workflow/application/services/test_plan_check_service.py`; `P` is
`tests/modules/workflow/application/ports/test_files.py`; `D` is""",
     """`tests/modules/workflow/application/services/test_plan_check_service.py`;
`D` is"""),    ("""- `P::test_the_fake_answers`, `P::test_the_fake_refuses`, `P::test_the_fake_appends`: the fake's answers and error
  texts, pinned equal to the real file system's.
""", ""),
)
edit(
    "test_loader.md",
    ("""3. **The port's test proves the fake, not the adapter.** Its integration-tier test
   (`tests/modules/workflow/application/ports/test_role_files.py`) proves that `FakeRoleFiles` answers as the port
   promises; the adapter's behaviour is proved by `A` below. `RoleFiles` has its first user,
   `DeclaredWorkflowsService.check`, whose tests read the roles through `FakeRoleFiles`. Closed by card `6eaf7a21`.""",
     """3. **The port has no test of its own.** The adapter's behaviour is proved by `A` below, and `RoleFiles`' first user,
   `DeclaredWorkflowsService.check`, reads the real bundles in its tests. Closed by card `6eaf7a21`."""),
    ("| `tests/modules/workflow/application/ports/test_role_files.py::test_the_fake`, `::test_the_fake_refuses` | the fake answers as "
     "the port promises (Finding 3) |\n", ""),
)
edit(
    "test_prompt.md",
    ("| new: `FakeRepoDocReader` | `tests/fakes/fake_repo_doc_reader.py` |\n", ""),
    ("`P` `tests/modules/workflow/application/ports/test_repo_doc_reader.py`, `AS`", "`AS`"),
    ("- `P::test_the_fake` (6 rows): no use case calls `RepoDocReader` yet, so this is the port's whole integration proof.\n", ""),
)
edit(
    "test_verify.md",
    ("""`tests/modules/workflow/application/services/test_verify_replay.py`, `PC` is
`tests/modules/workflow/application/ports/test_command_runner.py`, `PL` is
`tests/modules/workflow/application/ports/test_suite_logs.py`, `U` is""",
     "`tests/modules/workflow/application/services/test_verify_replay.py`, `U` is"),
    ("""- `PC::test_the_fake`, `PC::test_the_fake_records_its_calls_and_copies_them`,
  `PC::test_the_fake_raises_a_scripted_error_and_refuses_an_unscripted_argv`: `FakeCommandRunner` keeps the port's
  contract.
- `PL::test_the_fake`,
  `PL::test_the_fake_refuses_a_missing_folder_naming_the_stdout_log`: `FakeSuiteLogs` keeps the port's contract.
""", ""),
)
edit(
    "test_engine.md",
    ("""- `tests/modules/workflow/application/ports/test_subtask_engine.py::test_a_walk_answers_and_records_its_plan`,
  `tests/modules/workflow/application/ports/test_subtask_engine.py::test_a_scripted_error_is_raised_and_the_plan_still_recorded`.
""", ""),
)
edit(
    "test_dispatch.md",
    ("| new: `DispatchFiles`, `LocalDispatchFiles`, `FakeDispatchFiles` |", "| new: `DispatchFiles`, `LocalDispatchFiles` |"),
    ("`unlit/modules/workflow/adapters/local_dispatch_files.py`, `tests/fakes/fake_dispatch_files.py` |",
     "`unlit/modules/workflow/adapters/local_dispatch_files.py` |"),
    ("over `harness`'s `BuildCommand` and `Launch`, `FakeAgentLauncher` |", "over `harness`'s `BuildCommand` and `Launch` |"),
    ("[the first attempt is numbered one]` | over `FakeDispatchFiles` |", "[the first attempt is numbered one]` | on real folders |"),
    ("""- `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`: the port's fake and its disk adapter.
""", "- `tests/modules/workflow/adapters/test_local_dispatch_files.py`: the port's disk adapter.\n"),
    ("""  `tests/modules/workflow/application/ports/test_dispatch_files.py` and
  `tests/modules/workflow/adapters/test_local_dispatch_files.py`.
""", "  `tests/modules/workflow/adapters/test_local_dispatch_files.py`.\n"),
    ("- `tests/modules/workflow/application/ports/test_agent_launcher.py`: the launcher's fake against its port.\n", ""),
    ("""- `tests/modules/workflow/application/ports/test_sleeper.py`,
  `tests/modules/workflow/application/ports/test_recorded_runs.py`: the two ports' fakes;
  `tests/modules/workflow/adapters/test_system_sleeper.py`: the sleeper's adapter.
""", "- `tests/modules/workflow/adapters/test_system_sleeper.py`: the sleeper's adapter.\n"),
)
edit(
    "README.md",
    ("| `tests/steps/test_worktree.py` | `175188b8` | 44 | 41 | 3 | 26 |", "| `tests/steps/test_worktree.py` | `175188b8` | 44 | 41 | 3 | 22 |"),
    ("| `b0619ec5` | 41 | 41 | 0 | 10 |", "| `b0619ec5` | 41 | 41 | 0 | 9 |"),
    ("| `3429c885`, `9f7e3355` | 37 | 36 | 1 | 24 |", "| `3429c885`, `9f7e3355` | 37 | 36 | 1 | 22 |"),
    ("| 87 | 87 | 0 | 17 |", "| 87 | 87 | 0 | 15 |"),
    ("| `6cd37fc7` | 33 | 27 | 6 | 18 |", "| `6cd37fc7` | 33 | 27 | 6 | 14 |"),
    ("| 138 | 129 | 9 | 20 |", "| 138 | 129 | 9 | 19 |"),
    ("| **Total** | | | 807 | 758 | 49 | 257 |", "| **Total** | | | 807 | 758 | 49 | 243 |"),
    ("""22. The fake and the real board share one contract by case, not by code: the same case ids run over the fake and over
    the wired adapter, and a case added to one side only is caught only in review. Milestone 4, the maintainer's
    call. [test_board.md, Finding 1](test_board.md#findings)""",
     """22. The board's contract cases run on the real board alone, over the wired adapter. Closed by card `f910f5f1`.
    [test_board.md, Finding 1](test_board.md#findings)"""),
    ("""28. The fake is held to the real board case by case: every case the real board can be seeded for runs again under the
    same id over the wired adapter. Closed by card `3f7d3404`. [test_fake_board.md, Finding 1](test_fake_board.md#findings)""",
     """28. The fake's cases run on the real board itself, over the wired adapter. Closed by card `f910f5f1`.
    [test_fake_board.md, Finding 1](test_fake_board.md#findings)"""),
)
```

- [ ] **Step 8: Run the map's guards**

```bash
uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py
grep -rn "workflow/application/ports/test_" docs/project/engine-test-map
git diff docs/project/engine-test-map/test_fake_board.md docs/project/engine-test-map/test_worktree.md
```

Expected: all pass; the `grep` prints nothing; the diff reads well.

- [ ] **Step 9: Write the `Dropped:` list**

Write this script to `/tmp/rc51-dropped.py`. It asserts that every `moved to` id is a test that exists now.

```python
import re
import sys
from pathlib import Path

PORTS = "tests/modules/workflow/application/ports/"
BOARD = "tests/acceptance/test_workflow_board.py"
ROLLUP = "tests/modules/workflow/application/services/test_rollup.py"
WIRED = "tests/modules/workflow/application/test_wired.py"
LOCK = "tests/modules/workflow/adapters/test_harness_repository_lock.py"
CHILDREN = "tests/modules/board/adapters/test_db_card_repo.py"

TABLES = {
    "test_board.py::test_the_fake[": f"{BOARD}::test_the_real_board[",
    "test_board.py::test_the_fake_refuses[": f"{BOARD}::test_the_real_board_refuses[",
    "test_board.py::test_the_fake_records_writes[": f"{BOARD}::test_the_real_board_records_writes[",
}
MOVED = {
    "test_board.py::test_the_fake[children are ordered by created_at, not insertion]":
        f"{CHILDREN}::test_children_come_back_oldest_first_and_a_grandchild_is_not_a_child",
    "test_board.py::test_a_refused_write_changes_nothing": f"{BOARD}::test_a_refused_write_changes_nothing",
    "test_board.py::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments":
        f"{BOARD}::test_comment_add_returns_a_new_id_and_lists_after_seeded_comments",
    "test_board.py::test_writes_are_kept_in_call_order_across_kinds":
        f"{BOARD}::test_writes_are_kept_in_call_order_across_kinds",
    "test_board.py::test_a_comment_body_reaches_the_fake_byte_for_byte":
        f"{BOARD}::test_a_comment_body_reaches_the_real_board_byte_for_byte",
    "test_board.py::test_the_default_comment_author_is_unlit": f"{BOARD}::test_the_default_comment_author_is_unlit",
    "test_board.py::test_the_write_lock_is_reentrant_and_entered_once":
        f"{BOARD}::test_the_write_lock_is_reentrant_and_set_status_inside_it_does_not_wait_on_itself",
    "test_board.py::test_the_write_lock_is_free_after_an_error_inside_it":
        f"{BOARD}::test_the_lock_is_free_after_a_board_error_inside_it",
    "test_board.py::test_the_write_lock_records_each_repo_dir": f"{ROLLUP}::test_the_lock_is_taken_for_the_repo_dir_given",
    "test_board.py::test_a_lock_error_raises_on_entry_and_holds_nothing":
        f"{ROLLUP}::test_a_lock_error_propagates_before_any_board_call",
    "test_repository_lock.py::test_a_block_that_raises_releases_the_lock_and_the_error_propagates":
        f"{LOCK}::test_a_held_lock_is_held_for_the_block_and_released_after_it_raised",
    "test_repository_lock.py::test_a_busy_repository_times_out_holding_nothing":
        f"{WIRED}::test_a_busy_repositorys_real_lock_is_refused_until_released",
    "test_repository_lock.py::test_another_repository_is_not_busy": f"{WIRED}::test_a_busy_repository_never_blocks_another",
}
NOT_ON_A_REAL_BOARD = "test_board.py::test_the_fake[a blocker not on the board holds the card back]"


def fate(name):
    if name in MOVED:
        return f"moved to {MOVED[name]}"
    if name != NOT_ON_A_REAL_BOARD:
        for table, real in TABLES.items():
            if name.startswith(table):
                return f"moved to {real}{name.removeprefix(table)}"
    return "fake-only"


ids = [line for line in Path(sys.argv[1]).read_text().splitlines() if line.startswith(PORTS)]
kept = Path(sys.argv[2]).read_text().splitlines()
for each in ids:
    end = fate(each.removeprefix(PORTS))
    if end != "fake-only":
        target = end.removeprefix("moved to ")
        assert any(line == target or line.startswith(f"{target}[") for line in kept), target
    print(f"Dropped: {each}: {end}")
```

```bash
uv run pytest --collect-only -q tests/acceptance/test_workflow_board.py tests/modules/workflow tests/modules/board/adapters/test_db_card_repo.py > /tmp/rc51-kept.txt
python3 /tmp/rc51-dropped.py /tmp/rc51-ports.txt /tmp/rc51-kept.txt > /tmp/rc51-dropped.txt
wc -l < /tmp/rc51-dropped.txt
grep -c "fake-only$" /tmp/rc51-dropped.txt
```

Expected: `175`, then `124` (the other 51 are `moved to`).

- [ ] **Step 10: All the gates**

Run: `uv run pytest -q --durations=10 && uv run ruff check && uv run xarch check --strict`
Expected: all pass, `All checks passed!`, `OK: no violations`. On a busy machine the suite can take more than ten minutes: run
it in the background and wait for it.

- [ ] **Step 11: Commit**

Put the brief's `plan_hash` value in place of `<hash>`:

```bash
{
  printf '%s\n\n' "tests(workflow): the old rig and the last workflow fakes go; LEGACY_WORKFLOW is empty"
  printf '%s\n' "helpers.py, services/declared_workflows.py, ten fakes and the port tests had no user left. The three services/*_answers.py" "files stay: migrated tests use them. FakeBoardPort stays for the runs tests. The test map's rows name the real board and" "the real lock."
  printf '\n'
  cat /tmp/rc51-dropped.txt
  printf '\n%s\n' "Plan-Hash: <hash>"
} > /tmp/rc51-message.txt
git add -A tests docs/project/engine-test-map
git commit -F /tmp/rc51-message.txt
git status --short
```

Expected: `git status` prints nothing.

## What to report

- The four files RC.32 left behind, which this card moved.
- The fakes `FakeGitPort`, `FakeCommandRunner` and `FakeSleeper` have no test of their own now, as the card asks.
- Any test over 1 s that `--durations` shows in the files this card changed.
- Map prose that still mentions deleted fakes by name, for RC.78.
