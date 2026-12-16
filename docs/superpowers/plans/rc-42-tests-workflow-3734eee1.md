# RC.42 tests(workflow): integrate_replay, integrate_service, docs_commit_replay run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `services/test_integrate_replay.py`, `services/test_integrate_service.py` and `services/test_docs_commit_replay.py` run `IntegrateService`, `MergeGateService` and `DocsCommitService` over the real files, real repository lock and real scratch of a `wired(...)` program in the sandbox, with every test id kept.

**Architecture:** Each test builds a wired program (`tests/modules/workflow/application/wired.py`) that writes its `given` to real disk under `SANDBOX`, then builds the service from `w.app.ports.workflow.files` / `.scratch`, the real repository lock `no_wait_lock(w)`, and the edge fakes `w.fakes.git` and `w.fakes.clock`. `FakeFiles`, `FakeRepositoryLock` and `FakeScratch` leave these three files. The `FakeRepositoryLock` journal of `test_integrate_service.py` (`["lock", repo]`/`["unlock", repo]` among the git argvs) becomes the journal the existing `Watched` + `journal` pair of `services/worktree_answers.py` builds by asking the real lock, at each git call, whether it is taken. The real scratch folder has a random name, so the backfill's `hash-object -t commit -w <path>` is passed to `FakeGitPort` through a small pass-through `Scratched` (in `services/docs_commit_answers.py`) that reads the real scratch file, notes it, and gives git the fixed `SCRATCH` path the scripts key on.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 42, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_integrate_replay.py`, `services/test_integrate_service.py`, `services/test_docs_commit_replay.py` (635 lines).
- Deliverable: the files run the real code over `wired(...)`, ids kept or named under `Dropped:`; a fake or helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- The migration recipe, steps 1–9: record the ids; read; swap the wiring (`wired`, paths under `SANDBOX`); see each test fail for the right reason (flip one row per outcome); move assertions off own-code fakes onto the result, a real read, or an edge fake; inject failures at the edge or as a real sandbox condition, drop by name what cannot survive; delete what nothing names; check (`--durations=10`, collect-only diff, `tests/architecture`); gates and commit.
- The `FakeRepositoryLock` journal rule: a row that proves the lock is held around a git command asks the real lock, with timeout 0, at the moment `FakeGitPort` is called for that argv (a `GitPort` the test wraps around the fake) and asserts it is refused then and free afterwards.

### What the code says (code wins over the card)

- The ids: `test_integrate_replay.py` 24 (1 + 8 refused + 15 called), `test_integrate_service.py` 32 (8 + 23 + 1), `test_docs_commit_replay.py` 31 (1 + 9 + 16 + 1 + 4). **No id is dropped**: every case has a real path (checked by a prototype run of the code below: 87 passed, ruff, `xarch check --strict` and `tests/architecture` green).
- `wired.py` already has everything these files need (`wired(git=, files=, folders=, now=)`, `no_wait_lock`); no keyword is added.
- `services/worktree_answers.py` already exports `REPO`, `WT` (the wired `REPO`/`WT` as text), `Watched(git, repo)` and `journal(git, watched)`. Its `LOCK`/`UNLOCK` are `("lock", REPO)`/`("unlock", REPO)`, the very tuples `integrate_answers.lock(REPO)`/`unlock(REPO)` give, so `test_integrate_service.py`'s rows keep `lock()`/`unlock()` unchanged.
- `integrate_answers.py`'s defaults stay `/abs/repo` and `/abs/wt`: `test_merge_tip.py`, `test_walk_integrate.py`, `task_walk.py`, `test_walk_subtask.py`, `test_walk_task.py` and `test_measure_merge.py` still use them on other cards. `test_integrate_service.py` binds the builders to the sandbox paths with one-line local wrappers, so its `ROWS` table is not touched.
- The replays' `<case>` placeholder is undone by `expand(..., FOLDER)` with `FOLDER = SANDBOX / "case"` (as `services/test_worktree_replay.py` does), not by `relocated(...)`: these recordings carry `<case>`, not an absolute prefix.
- The integrate replay's refused cases name `/abs/repo` and `/abs/wt` literally (the recording's own text). They are refused by argument checks before any file, lock or git is touched, so they stay as recorded.
- The real `TempScratch` makes `<system temp>/unlit-docs-commit-<random>/commit` and removes the folder on leaving. The recorded `<tmp>/scratch/agent-manager-docs-commit-<scratch>/commit` is already mapped to `docs_commit_answers.SCRATCH` by `substituted()`; `Scratched` makes the real call match it.
- Fakes after this card: `FakeFiles` keeps users (`helpers.py`, `test_check_service.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `declared_workflows.py`, `docs_commit_answers.py`, `ports/test_files.py`); `FakeRepositoryLock` keeps users (`helpers.py`, `declared_workflows.py`, `ports/test_repository_lock.py`); `FakeScratch` keeps users (`test_docs_backfill_service.py`, `test_docs_commit_service.py`, `declared_workflows.py`, `ports/test_scratch.py`). `FakeClock` is an edge. **Nothing is deleted**; `LEGACY_WORKFLOW` is not touched.
- `integrate_answers.lock`/`unlock` say in their docstrings that they are what `FakeRepositoryLock` journals; after this card their users read the real lock's journal. Their docstrings are restated as the entry of a lock journal (Task 2), so a `grep -w FakeRepositoryLock` no longer lists `integrate_answers.py` as a user.

## Global Constraints

- Tests run real code and fake only the edges (spec 4.1: `FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`, `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, plus `Mock(spec=Reexec)`). Disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code, disk or SQLite. (`Watched` and `Scratched` are pass-throughs over the `FakeGitPort` edge, not fakes of own code.)
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay. Docstrings state the contract only.
- A test keeps its path, its function name and its row ids. An id that goes is named in the commit body under `Dropped:` (none here).
- A row of `docs/project/engine-test-map/` that names a renamed or removed test is updated in the same card (none here: no id changes).
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`, `architecture/unlit/unlit.yaml` and `tests/architecture/test_rules.py` are not edited. Never loosen a guard, gate or test.
- Run `uv run xarch where <path>` before creating any file (no file is created in this card).
- No private name or personal path in code, tests or docs.
- A card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. **The lock journal read for the wrong reason.** `journal()` puts `LOCK` before a call only when the real lock was refused to a second holder at that call. If the service were built over the raw `git` and not over `watched`, no call is watched, `zip(..., strict=True)` raises, and the row fails loudly; if the lock were never taken, the rows that expect `lock()`/`unlock()` fail. Pinned: `test_merge_tip` rows "a fresh worktree is cut from the local base when there is no origin" and "a registered worktree whose folder is gone is re-added without probing it for a merge" expect `lock()` … `unlock()` around exactly `listing(), add(...)`, and Step 4 of Task 2 flips one.
2. **A "folder gone" row that no longer reaches its path.** With real disk, `WT` must not exist for `GONE` rows; `wired()` makes only `REPO`. If a row's `folders` listed `WT`, the "registered whose folder is gone" row would take the reuse path. Pinned: that row expects the `-f` re-add under the lock.
3. **A scratch file read after it is released, or left behind.** The real `TempScratch` removes its folder on leaving the block. `Scratched` reads the file inside the git call, while the block holds it. Pinned: `test_a_called_case_runs_the_calls_am_recorded` (docs) asserts `git.written` equals the three rebuilt commit texts and every held path is named `commit` in an `unlit-docs-commit-*` folder that no longer exists.
4. **A realpath that differs from the sandbox path.** `DocsCommitService` resolves paths with `Path.resolve()`; the refusal message of `docs_commit.a_document_path_resolving_outside_the_worktree_is_refused` must name `<case>` as `FOLDER`. If `SANDBOX` lay under a symlink, the message would name the resolved folder. Pinned: that refused case compares the whole message (it passes on this machine; if it fails elsewhere, the sandbox path is the cause, not the service).
5. **A refused case that touches the disk outside the sandbox.** The integrate refused cases carry `/abs/repo` and `/abs/wt`. Pinned: `test_a_refused_case_answers_what_am_recorded` (integrate) asserts `w.fakes.git.calls == []`; the argument checks run before `ensure` lists or locks anything.

---

### Task 1: `test_integrate_replay.py` runs the real files and lock

**Files:**
- Modify: `tests/modules/workflow/application/services/test_integrate_replay.py` (lines 1–39 imports and constants, 157–190 `answered` and the two tests)
- Read only: `unlit/modules/workflow/application/services/integrate_service.py`, `unlit/modules/workflow/application/services/worktree_service.py`, `unlit/modules/workflow/application/services/merge_gate_service.py`, `tests/modules/workflow/application/wired.py`, `tests/modules/workflow/steps_recording.py`

**Interfaces:**
- Consumes: `wired(git=..., files=..., folders=...) -> Wired`, `Wired.fakes.git: FakeGitPort`, `Wired.app.ports.workflow.files: Files`, `no_wait_lock(w: Wired) -> RepositoryLock` from `tests.modules.workflow.application.wired`; `SANDBOX: Path` from `tests.fakes.edges`; `expand(value, folder: Path)` from `tests.modules.workflow.steps_recording`.
- Produces: nothing other tasks use. Test-local: `answered(w: Wired, step: dict[str, Any]) -> dict[str, Any]`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_integrate_replay.py > /tmp/before-integrate-replay.txt; tail -1 /tmp/before-integrate-replay.txt`
Expected: `24 tests collected`.

- [ ] **Step 2: Read**

Read the file. It reaches `FakeFiles` (the case's files under `WT` and its folders), `FakeRepositoryLock` (no journal: its taking is not asserted) and `FakeGitPort` (edge, kept). No assertion reads an own-code fake: the two tests assert the returned value and `git.calls`. Run `uv run xarch where tests/modules/workflow/application/services/test_integrate_replay.py` and confirm it may import `bootstrap/`, `tests/fakes/` and `tests/modules/workflow/`.

- [ ] **Step 3: Swap the wiring**

Replace the module docstring (lines 1–3) with:

```python
"""The `integrate` cases of the steps' seam recording, each mapped: the refused ones replayed on `IntegrateService` over
an empty `FakeGitPort`, and the one recorded call of each called case replayed on `IntegrateService` or
`MergeGateService` over `FakeGitPort` and the real files and repository lock of a wired program, git's answers scripted
by hand, the case folder `case` under the sandbox."""
```

Replace the three fake imports (lines 10–12):

```python
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_repository_lock import FakeRepositoryLock
```

with:

```python
from tests.fakes.edges import SANDBOX
```

Insert, directly above `from tests.modules.workflow.steps_recording import CASES, Case, cases, expand`:

```python
from tests.modules.workflow.application.wired import Wired, no_wait_lock, wired
```

Replace the constants (lines 37–39):

```python
FOLDER = Path("/case")
REPO = "/case/repo"
WT = "/case/integrate-wt"
```

with:

```python
FOLDER = SANDBOX / "case"
REPO = f"{FOLDER}/repo"
WT = f"{FOLDER}/integrate-wt"
```

Replace everything from `def answered(` to the end of the file with:

```python
def answered(w: Wired, step: dict[str, Any]) -> dict[str, Any]:
    git, files, lock = w.fakes.git, w.app.ports.workflow.files, no_wait_lock(w)
    gate = MergeGateService(git, files)
    targets = {
        "merge_tip": IntegrateService(git, WorktreeService(git, files, lock, StaleBaseService(git, lock))).merge_tip,
        "measure_merge": gate.measure_merge,
        "merge_completed_gate": gate.merge_completed_gate,
    }
    arguments = {name: value(each) for name, each in step["args"].items()}
    try:
        return {"returned": targets[step["call"]](**arguments)}
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    w = wired()
    (step,) = case.given["do"]

    assert [answered(w, step)] == case.returned
    assert w.fakes.git.calls == []


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    ((index, calls),) = case.observed["git_calls"].items()
    step = [each for each in case.given["do"] if "call" in each][int(index)]
    answers, held, folders = SCRIPTS[case.id]
    w = wired(git=answers, files={Path(WT) / name: body for name, body in held.items()}, folders=[Path(each) for each in folders])

    assert answered(w, step) == expand(case.returned[int(index)], FOLDER)
    assert w.fakes.git.calls == expand(calls, FOLDER)
```

`SCRIPTS`, `REFUSED`, `CALLED`, `REAL`, `CONFLICT`, `LIVE`, `GONE`, `selected`, `value` and the mapping test stay as they are; they now read the sandbox `REPO`/`WT`.

- [ ] **Step 4: See each test fail for the right reason**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_replay.py`
Expected: `24 passed`.

Then flip, one at a time, and read the failure each time:
1. In `SCRIPTS`, change the `folders` of `"integrate.an_existing_branch_and_worktree_are_reused"` from `LIVE` to `GONE`. Run `-k an_existing_branch_and_worktree`. Expected: FAIL — the real `is_folder(WT)` is now false, so the registered worktree is not live: no `MERGE_HEAD` probe, and `ensure` re-adds it with `worktree add -f` (unscripted: `LookupError: no git answer scripted for [... 'add', '-f', ...]`). Put `LIVE` back.
2. In `SCRIPTS`, change the held file of `"integrate.the_gate_fails_a_committed_resolution_that_kept_the_markers"` from `{"a.js": MARKED}` to `{"a.js": PLAIN}`. Run `-k kept_the_markers`. Expected: FAIL — the returned gate detail no longer names `a.js` (the real file read has no markers). Put `MARKED` back.
3. In `test_a_refused_case_answers_what_am_recorded`, change `assert [answered(w, step)] == case.returned` to `assert [answered(w, step)] != case.returned`. Run `-k test_a_refused_case`. Expected: 8 FAIL showing the recorded `ValueError` messages. Put `==` back.

- [ ] **Step 5: Move the assertions**

Nothing to move: the file asserts only the returned value and `FakeGitPort.calls` (an edge).

- [ ] **Step 6: Failures and cases that do not survive**

None: every refused case is an argument check; every called case is reached through real files. No id is dropped.

- [ ] **Step 7: Delete what nothing names**

Run: `grep -rlw FakeFiles tests; grep -rlw FakeRepositoryLock tests`
Expected: both still list `tests/modules/workflow/application/helpers.py` and `tests/modules/workflow/application/services/declared_workflows.py` (and others); nothing is deleted.

- [ ] **Step 8: Check**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_integrate_replay.py`
Expected: `24 passed`, every duration far under 1 s.

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_integrate_replay.py > /tmp/after-integrate-replay.txt; diff /tmp/before-integrate-replay.txt /tmp/after-integrate-replay.txt`
Expected: no output (the timing on the last line may differ; no id line differs).

Run: `uv run ruff check tests/modules/workflow/application/services/test_integrate_replay.py`
Expected: `All checks passed!`

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/services/test_integrate_replay.py
git commit -m "tests(workflow): integrate_replay runs the real code" -m "test_integrate_replay replays the integrate cases on IntegrateService and MergeGateService over the real files and the real repository lock (no_wait_lock) of a wired program, with FakeGitPort as its git; each called case's held files and folders are written under the case folder by wired(files=..., folders=...).

Code wins: the case folder is SANDBOX/case in place of /case. The refused cases keep the recording's /abs paths; they are refused before anything is touched.
FakeFiles and FakeRepositoryLock keep users outside this card, so they are not deleted. No id is dropped."
```

---

### Task 2: `test_integrate_service.py` runs the real files and reads the real lock

**Files:**
- Modify: `tests/modules/workflow/application/services/test_integrate_service.py` (lines 1–40 imports, 141–149 `merged_tip`, 175, 183–185, 199–213, 223)
- Modify: `tests/modules/workflow/application/services/integrate_answers.py` (docstrings of `lock` and `unlock`, lines 77–84)
- Read only: `tests/modules/workflow/application/services/worktree_answers.py` (`REPO`, `WT`, `Watched`, `journal`), `tests/modules/workflow/application/services/test_worktree_service.py:221-229` (the same pattern), `unlit/modules/workflow/adapters/disk_files.py`

**Interfaces:**
- Consumes: `REPO: str`, `WT: str`, `Watched(git: GitPort, repo: str, busy: bool = False)` with `.held: list[bool]`, `journal(git: FakeGitPort, watched: Watched) -> list[list[str]]`, `porcelain(*records)`, `refs(*names)` from `tests.modules.workflow.application.services.worktree_answers`; `wired`, `no_wait_lock` from `tests.modules.workflow.application.wired`; the builders of `tests.modules.workflow.application.services.integrate_answers` (`listing(repo)`, `refs_argv(repo)`, `origin_probe(repo)`, `add(repo, *rest)`, `counted(worktree, base)`, `merge_head(worktree)`, `ancestry(tip, worktree)`, `merge(tip, worktree)`, `unmerged(worktree)`, `lock(repo)`, `unlock(repo)`, `unregistered(repo, worktree, branch_existed)`, `registered(repo, worktree)`, `fresh_calls(repo, worktree, branch_existed)`, `live_calls(repo, worktree)`).
- Produces: nothing other tasks use. Test-local: `merged_tip(answers, folders, when) -> tuple[object, FakeGitPort, list[list[str]]]`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_integrate_service.py > /tmp/before-integrate-service.txt; tail -1 /tmp/before-integrate-service.txt`
Expected: `32 tests collected`.

- [ ] **Step 2: Read**

Read the file. It reaches `FakeFiles(folders=...)` (which folders exist), `FakeRepositoryLock(journal=git.calls)` (its `["lock", repo]`/`["unlock", repo]` interleaved with git argvs) and `FakeGitPort`. The assertions on the lock's journal are `git.calls == [...]` in `test_merge_tip` and in `test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb`. Per the recipe, those rows prove the lock is held around `listing(), add(...)`: they become the journal of `Watched` + `journal`, which ask the real lock at each git call. Read `services/test_worktree_service.py:221-229` for the same pattern. Run `uv run xarch where tests/modules/workflow/application/services/test_integrate_service.py`.

- [ ] **Step 3: Swap the wiring**

Replace lines 1–40 (from `from pathlib import Path` through `from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError`) with:

```python
from pathlib import Path

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services import integrate_answers as integrate
from tests.modules.workflow.application.services.integrate_answers import (
    BASE,
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    TIP,
    TIP_B,
    TIP_SHA,
    absent,
)
from tests.modules.workflow.application.services.worktree_answers import REPO, WT, Watched, journal, porcelain, refs
from tests.modules.workflow.application.wired import no_wait_lock, wired
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError


def listing() -> tuple[str, ...]:
    return integrate.listing(REPO)


def refs_argv() -> tuple[str, ...]:
    return integrate.refs_argv(REPO)


def origin_probe() -> tuple[str, ...]:
    return integrate.origin_probe(REPO)


def add(repo: str, *rest: str) -> tuple[str, ...]:
    return integrate.add(repo, *rest)


def counted(base: str = BASE) -> tuple[str, ...]:
    return integrate.counted(WT, base)


def merge_head(worktree: str = WT) -> tuple[str, ...]:
    return integrate.merge_head(worktree)


def ancestry(tip: str = TIP) -> tuple[str, ...]:
    return integrate.ancestry(tip, WT)


def merge(tip: str = TIP) -> tuple[str, ...]:
    return integrate.merge(tip, WT)


def unmerged() -> tuple[str, ...]:
    return integrate.unmerged(WT)


def lock() -> tuple[str, ...]:
    return integrate.lock(REPO)


def unlock() -> tuple[str, ...]:
    return integrate.unlock(REPO)


def unregistered(branch_existed: bool = False) -> dict[tuple[str, ...], object]:
    return integrate.unregistered(REPO, WT, branch_existed)


def registered() -> dict[tuple[str, ...], object]:
    return integrate.registered(REPO, WT)


def fresh_calls(branch_existed: bool = False) -> list[tuple[str, ...]]:
    return integrate.fresh_calls(REPO, WT, branch_existed)


def live_calls() -> list[tuple[str, ...]]:
    return integrate.live_calls(REPO, WT)
```

(Two blank lines follow `live_calls`, then the existing `ARGS = {...}` line. `ARGS`, `FORBIDDEN`, `WRITES`, `LIVE = [Path(REPO), Path(WT)]`, `GONE = [Path(REPO)]`, the `GitError` constants, `result`, `conflicted`, `a_fresh_merge`, `a_live_merge` and the whole `ROWS` table stay as they are: they now name the sandbox `REPO` and `WT`. `ORIGIN_ADD = add(REPO, WT, "-b", INTEGRATION, "origin/main")` and `counted(base="origin/main")` keep working with the wrappers above.)

Replace `merged_tip` (lines 141–149) with:

```python
def merged_tip(answers: dict[tuple[str, ...], object], folders: list[Path], when: dict[str, object],
               ) -> tuple[object, FakeGitPort, list[list[str]]]:
    """What `merge_tip` gives for `when` over a program wired with git's `answers` and the `folders` made, the
    program's git fake, and its calls with the real git lock's taking and letting go journaled among them."""
    w = wired(git=answers, folders=folders)
    git, lock_ = w.fakes.git, no_wait_lock(w)
    watched = Watched(git, REPO)
    service = IntegrateService(watched, WorktreeService(watched, w.app.ports.workflow.files, lock_, StaleBaseService(watched, lock_)))
    try:
        outcome: object = service.merge_tip(**{**ARGS, **when})
    except (ValueError, GitError, MergeInProgressError) as error:
        outcome = error
    return outcome, git, journal(git, watched)
```

In `test_bad_arguments_raise_before_any_git_runs`, replace:

```python
    outcome, git = merged_tip({}, [], when)
```

with:

```python
    outcome, git, _ = merged_tip({}, [], when)
```

In `test_merge_tip`, replace:

```python
    outcome, git = merged_tip(answers, folders, when)

    assert git.calls == [list(argv) for argv in calls]
```

with:

```python
    outcome, git, journaled = merged_tip(answers, folders, when)

    assert journaled == [list(argv) for argv in calls]
```

(The `forbidden`/`writes_the_base` line at its end keeps reading `git.calls`: git argvs only.)

In `test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb`, replace:

```python
    git = FakeGitPort({
```

with:

```python
    w = wired(git={
```

and replace:

```python
    })
    lock_ = FakeRepositoryLock(journal=git.calls)
    service = IntegrateService(git, WorktreeService(git, FakeFiles(folders=LIVE), lock_, StaleBaseService(git, lock_)))
```

with:

```python
    }, folders=LIVE)
    git, lock_ = w.fakes.git, no_wait_lock(w)
    watched = Watched(git, REPO)
    service = IntegrateService(watched, WorktreeService(watched, w.app.ports.workflow.files, lock_, StaleBaseService(watched, lock_)))
```

and replace:

```python
    assert git.calls == [list(argv) for argv in [
```

with:

```python
    assert journal(git, watched) == [list(argv) for argv in [
```

In `tests/modules/workflow/application/services/integrate_answers.py`, replace the two docstrings:

```python
def lock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is taken."""
    return ("lock", repo)


def unlock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is released."""
    return ("unlock", repo)
```

with:

```python
def lock(repo: str = REPO) -> tuple[str, ...]:
    """The entry a journal of git calls holds where the repository's git lock is taken."""
    return ("lock", repo)


def unlock(repo: str = REPO) -> tuple[str, ...]:
    """The entry a journal of git calls holds where the repository's git lock is let go."""
    return ("unlock", repo)
```

- [ ] **Step 4: See each test fail for the right reason**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_integrate_service.py`
Expected: `32 passed`.

Then flip, one at a time, and read the failure each time:
1. In `ROWS`, row "a fresh worktree is cut from origin base when origin resolves", move `unlock()` to after `counted(base="origin/main")`. Run `-k "origin base"`. Expected: FAIL — the real journal shows `["unlock", REPO]` right after the `worktree add` (the real lock was free at the `rev-list --count` call). Put it back.
2. In `ROWS`, row "a registered worktree whose folder is gone is re-added without probing it for a merge", change `GONE` to `LIVE`. Run `-k "folder is gone"`. Expected: FAIL on the journal — the real `is_folder(WT)` is true, so the service probes `MERGE_HEAD` and reuses the worktree: the journal holds `merge_head()` and no `lock()`/`add(... "-f" ...)`/`unlock()`. Put `GONE` back.
3. In `ROWS`, row "a merge in progress refuses before ensure runs", change `then` to `MergeInProgressError(REPO)`. Expected: FAIL on the worktree attribute (`WT` given). Put `MergeInProgressError(WT)` back.
4. In `test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb`, change `refused.value.worktree == WT` to `== REPO`. Expected: FAIL. Put it back.

- [ ] **Step 5: Move the assertions**

Done in Step 3: the `FakeRepositoryLock` journal became `journal(git, watched)`, which reads the real lock (refused to a second holder at the call that runs under it, free after the last).

- [ ] **Step 6: Failures and cases that do not survive**

None. `NOT_A_REPOSITORY`, `PROBE_BROKE`, `BAD_TIP`, `LOCAL_EDITS`, `NO_GIT` stay scripted on `FakeGitPort` (the edge); "folder gone" is a real missing folder. No id is dropped.

- [ ] **Step 7: Delete what nothing names**

Run: `grep -rlw FakeRepositoryLock tests; grep -rlw FakeFiles tests`
Expected: `FakeRepositoryLock` is named by `tests/architecture/test_fakes_are_edges.py`, `tests/fakes/fake_repository_lock.py`, `tests/modules/workflow/application/helpers.py`, `tests/modules/workflow/application/ports/test_repository_lock.py`, `tests/modules/workflow/application/services/declared_workflows.py` (no longer `integrate_answers.py`); `FakeFiles` still has users. Nothing is deleted.

- [ ] **Step 8: Check**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_integrate_service.py`
Expected: `32 passed`, every duration far under 1 s.

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_integrate_service.py > /tmp/after-integrate-service.txt; diff /tmp/before-integrate-service.txt /tmp/after-integrate-service.txt`
Expected: no id line differs.

Run: `uv run ruff check tests/modules/workflow/application/services/`
Expected: `All checks passed!`

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/services/test_integrate_service.py tests/modules/workflow/application/services/integrate_answers.py
git commit -m "tests(workflow): integrate_service runs the real code" -m "test_integrate_service runs IntegrateService over the real files and the real repository lock (no_wait_lock) of a wired program, with FakeGitPort as its git; which folders exist is wired(folders=...). The FakeRepositoryLock journal became the journal Watched and journal() of worktree_answers build by asking the real lock at each git call: lock before the first call made under it, unlock after the last.

Code wins: the repository and the integration worktree are the wired REPO and WT under the sandbox in place of /abs/repo and /abs/wt; the integrate_answers builders are bound to them by local wrappers, so the rows are unchanged. integrate_answers.lock and unlock are restated as entries of a lock journal.
FakeFiles and FakeRepositoryLock keep users outside this card, so they are not deleted. No id is dropped."
```

---

### Task 3: `test_docs_commit_replay.py` runs the real files, scratch and clock

**Files:**
- Modify: `tests/modules/workflow/application/services/docs_commit_answers.py` (one import, a class `Scratched` appended at the end)
- Modify: `tests/modules/workflow/application/services/test_docs_commit_replay.py` (lines 1–36 docstring, imports and constants; 117–124 constants; 170–216 `arranged`, `answered` and three tests)
- Read only: `unlit/modules/workflow/adapters/temp_scratch.py`, `unlit/modules/workflow/application/services/docs_backfill_service.py:118-125`, `unlit/modules/workflow/application/services/docs_commit_service.py:84-115`, `tests/fakes/fake_scratch.py`

**Interfaces:**
- Consumes: `wired(git=..., files=..., folders=..., now=...) -> Wired`, `Wired.app.ports.workflow.files`, `Wired.app.ports.workflow.scratch` (real `TempScratch`), `Wired.fakes.clock`, `Wired.fakes.git`; `SCRATCH: str`, `rebuilt_raws(shas) -> dict[str, str]` from `docs_commit_answers`.
- Produces: `Scratched(git: GitPort)` in `tests/modules/workflow/application/services/docs_commit_answers.py`, a `GitPort` with `.held: list[Path]` and `.written: list[bytes]`, for this task and for the later cards of `test_docs_backfill_service.py` and `test_docs_commit_service.py`.

- [ ] **Step 1: Record the ids**

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_docs_commit_replay.py > /tmp/before-docs-commit-replay.txt; tail -1 /tmp/before-docs-commit-replay.txt`
Expected: `31 tests collected`.

- [ ] **Step 2: Read**

Read the file. It reaches `FakeFiles` (the case's `repo` folder and `write` files), `FakeScratch` (its default path is `SCRATCH`, the path the `hash-object` scripts are keyed on), `FakeClock(NOW)` (edge) and `FakeGitPort` (edge). No assertion reads an own-code fake. Read `unlit/modules/workflow/adapters/temp_scratch.py`: the real scratch writes `<system temp>/unlit-docs-commit-<random>/commit` and removes the folder on leaving. Read `docs_backfill_service.py:118-125`: the backfill runs `["-C", worktree, "hash-object", "-t", "commit", "-w", str(path)]` inside the holding. Run `uv run xarch where tests/modules/workflow/application/services/docs_commit_answers.py`.

- [ ] **Step 3: Swap the wiring**

In `tests/modules/workflow/application/services/docs_commit_answers.py`, replace:

```python
from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.domain.errors import GitError
```

with:

```python
from tests.fakes.fake_files import FakeFiles
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError
```

and append at the end of the file (two blank lines before it):

```python
class Scratched:
    """`GitPort` over `git` for the docs backfill: a `hash-object -t commit -w <path>` is passed on with `<path>` given as
    `SCRATCH`, after the path is noted in `held` and the bytes of the file there in `written`; any other argv is passed
    on as it is."""

    def __init__(self, git: GitPort) -> None:
        self._git = git
        self.held: list[Path] = []
        self.written: list[bytes] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        if list(argv[2:6]) == ["hash-object", "-t", "commit", "-w"] and len(argv) == 7:
            path = Path(argv[6])
            self.held.append(path)
            self.written.append(path.read_bytes())
            argv = [*argv[:6], SCRATCH]
        return self._git.run(argv, timeout=timeout)
```

In `test_docs_commit_replay.py`, replace the docstring (lines 1–3) with:

```python
"""The `docs_commit` cases of the steps' seam recording, each mapped: the pure ones replayed on the step's rules, the
refused, returned and called ones on `DocsCommitService` over the real files and scratch of a wired program and
`FakeGitPort`, the case folder `case` under the sandbox."""
```

Replace the four fake imports:

```python
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.fake_scratch import FakeScratch
```

with:

```python
from tests.fakes.edges import SANDBOX
```

Replace the `docs_commit_answers` import block with:

```python
from tests.modules.workflow.application.services.docs_commit_answers import (
    PLAN,
    SCRATCH,
    SPEC,
    STAGED_BOTH,
    Scratched,
    add,
    commit,
    drafted,
    ignore,
    on_main,
    rebuilt_raws,
    staged,
    tracked,
)
from tests.modules.workflow.application.wired import Wired, wired
```

Replace:

```python
FOLDER = Path("/case")
REPO = "/case/repo"
```

with:

```python
FOLDER = SANDBOX / "case"
REPO = f"{FOLDER}/repo"
```

Directly after the line `COMMITTING = {**tracked(REPO), add(REPO): "", staged(REPO): STAGED_BOTH, commit(worktree=REPO): ""}`, insert:

```python
REBUILT = [rebuilt_raws(RECORDED_DRAFTS)[key].encode("utf-8") for key in "abc"]
WRITTEN = {
    "docs_commit.the_step_runs_no_forbidden_git_verb_unstamped_drafts": REBUILT,
    "docs_commit.the_backfill_moves_the_ref_once_and_records_it_in_the_reflog": REBUILT,
}
```

Replace everything from `def arranged(` to the end of the file with:

```python
def arranged(case: Case, git: dict[tuple[str, ...], object] | None = None) -> tuple[Wired, dict[str, Any]]:
    """The program wired over the git answers `git`, with the case's repository folder made and its files written, and
    the arguments of its `commit_documents` step."""
    folders: list[Path] = []
    files: dict[Path, bytes | str] = {}
    call: dict[str, Any] = {}
    for step in case.given["do"]:
        if "repo" in step:
            folders.append(Path(expand(step["repo"], FOLDER)))
        elif "write" in step:
            files[Path(expand(step["write"]["path"], FOLDER))] = step["write"]["text"]
        elif set(step) & REPOSITORY_STEPS:
            continue
        else:
            assert step["call"] == "commit_documents"
            call = step
    return wired(git=git, files=files, folders=folders, now=NOW), {key: value(each) for key, each in call["args"].items()}


def answered(w: Wired, args: dict[str, Any]) -> tuple[dict[str, Any], Scratched]:
    git = Scratched(w.fakes.git)
    ports = w.app.ports.workflow
    service = DocsCommitService(git, ports.files, DocsBackfillService(git, ports.scratch, w.fakes.clock))
    try:
        return {"returned": service.commit_documents(**args)}, git
    except ValueError as error:
        return {"raised": {"attributes": {}, "message": str(error), "type": type(error).__name__}}, git


@pytest.mark.parametrize("case", selected(REFUSED))
def test_a_refused_case_answers_what_am_recorded(case: Case):
    w, args = arranged(case)
    answer, _ = answered(w, args)

    assert [answer] == expand(case.returned, FOLDER)
    assert w.fakes.git.calls == case.observed["all_git_calls"]


@pytest.mark.parametrize("case", selected(RETURNED))
def test_a_returned_case_answers_what_am_recorded(case: Case):
    w, args = arranged(case, {**COMMITTING, **on_main(sha(1), REPO)})
    answer, _ = answered(w, args)

    assert [answer] == expand(case.returned, FOLDER)


@pytest.mark.parametrize("case", selected(CALLED))
def test_a_called_case_runs_the_calls_am_recorded(case: Case):
    w, args = arranged(case, SCRIPTS[case.id])
    answer, git = answered(w, args)

    assert [answer] == expand(substituted(case.returned), FOLDER)
    assert w.fakes.git.calls == expand(substituted(case.observed["all_git_calls"]), FOLDER)
    assert git.written == WRITTEN.get(case.id, [])
    assert [(path.name, path.parent.name.startswith("unlit-docs-commit-"), path.exists()) for path in git.held] == [
        ("commit", True, False)
    ] * len(git.written)
```

- [ ] **Step 4: See each test fail for the right reason**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_replay.py`
Expected: `31 passed`.

Then flip, one at a time, and read the failure each time:
1. In `arranged`, skip the plan file: change `files[Path(expand(step["write"]["path"], FOLDER))] = step["write"]["text"]` to `if "plans/" not in step["write"]["path"]: files[...] = ...` (on two lines). Run `-k the_returned_hash`. Expected: FAIL — the returned value becomes the raised `cannot find the plan_path document at '<FOLDER>/repo/docs/superpowers/plans/...'` (the real disk has no plan). Put it back.
2. In `WRITTEN`, change `REBUILT` of the `unstamped_drafts` id to `REBUILT[:2]`. Run `-k unstamped_drafts`. Expected: FAIL — `git.written` holds three commit texts read from the real scratch file. Put it back.
3. In `test_a_called_case_runs_the_calls_am_recorded`, change `("commit", True, False)` to `("commit", True, True)`. Run `-k unstamped_drafts`. Expected: FAIL — the real scratch folder is gone after the holding. Put it back.
4. In `test_a_refused_case_answers_what_am_recorded`, change `==` to `!=` on the answer line. Run `-k test_a_refused_case`. Expected: 16 FAIL showing the recorded `ValueError` messages; the `overrides11` one names `<FOLDER>/escape.md`, read through the real `Path.resolve()`. Put `==` back.

- [ ] **Step 5: Move the assertions**

Nothing read an own-code fake. The new assertions on `Scratched.written`/`.held` read the real scratch file (its bytes while held, its absence after).

- [ ] **Step 6: Failures and cases that do not survive**

None. Every refused case is an argument check or a real missing/escaping file in the sandbox. No id is dropped.

- [ ] **Step 7: Delete what nothing names**

Run: `grep -rlw FakeScratch tests; grep -rlw FakeFiles tests`
Expected: `FakeScratch` is still named by `test_docs_backfill_service.py`, `test_docs_commit_service.py`, `declared_workflows.py`, `ports/test_scratch.py`; `FakeFiles` still has users (`docs_commit_answers.py` among them). Nothing is deleted.

- [ ] **Step 8: Check**

Run: `timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/services/test_docs_backfill_service.py tests/modules/workflow/application/services/test_docs_commit_service.py`
Expected: all pass (the two other files import `docs_commit_answers` and must be unaffected), every duration far under 1 s.

Run: `uv run pytest --collect-only -q tests/modules/workflow/application/services/test_docs_commit_replay.py > /tmp/after-docs-commit-replay.txt; diff /tmp/before-docs-commit-replay.txt /tmp/after-docs-commit-replay.txt`
Expected: no id line differs.

Run: `timeout 600 uv run pytest -q tests/architecture`
Expected: all pass.

- [ ] **Step 9: Gates and commit**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

```bash
git add tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/services/docs_commit_answers.py
git commit -m "tests(workflow): docs_commit_replay runs the real code" -m "test_docs_commit_replay replays the docs_commit cases on DocsCommitService over the real files and the real scratch of a wired program, its clock the wired FakeClock at NOW and its git FakeGitPort; each case's repository folder and files are written under the case folder by wired(files=..., folders=...).

The real scratch folder has a random name, so the backfill's git is Scratched (docs_commit_answers): it reads the real scratch file at each hash-object -t commit -w, notes its path and bytes, and passes the argv on with the path given as SCRATCH. The called cases assert the three rebuilt commit texts were held in the real scratch and that every scratch folder is gone afterwards.

Code wins: the case folder is SANDBOX/case in place of /case.
FakeFiles and FakeScratch keep users outside this card, so they are not deleted. No id is dropped."
```
