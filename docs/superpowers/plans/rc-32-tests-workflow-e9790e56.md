## Spec: RC.32 tests(workflow): five step files run the real code; four wait for the real lock

Card `e9790e56`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 32, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P (line)**;
- the RC.31 spec `docs/superpowers/specs/rc-31-tests-workflow-8ef7ec69.md` (this tree), cited as **RC.31 §n**.

### 0. The split this card needs (read first)

The card names nine files. Four of them hold a row that proves a **held lock** is reported:

| File | Row or test |
|---|---|
| `test_refresh_repository.py` | `test_refresh_repository[a busy lock is reported and no git runs]` |
| `test_ensure_worktree.py` | `test_ensure_worktree[a busy lock is reported]` |
| `test_merge_tip.py` | `test_merge_tip[a busy lock while making the worktree is reported]` |
| `test_set_card_status.py` | `test_a_lock_not_taken_propagates` (the board's write lock) |

The recipe moves such a row onto `wired(busy=...)` (P Story F, "Interfaces" and recipe bullet 4). `busy` does not exist,
and it cannot be added as test code:

- `bootstrap/` builds `ProcessLocks(data_dir)` with its defaults (`unlit/bootstrap/app.py:575`): a 600 s timeout
  (`LOCK_TIMEOUT_SECONDS`) measured on the real `time.monotonic` and paced by the real sleep
  (`unlit/modules/harness/adapters/process_lock.py:154-170`). A second holder makes the service wait 600 s of wall clock.
- A second holder in the same thread is re-entrant (`threading.RLock` and `_depth`, `process_lock.py:86-101`): the
  service would get the lock and the row would pass for the wrong reason (Review Focus 2).
- `ProcessLock`s are cached for the whole process by path (`_LOCKS`, `process_lock.py:147-193`), and the sandbox path is
  the same in every test, so the first app to build a lock pins its sleep and clock for every later test (Review Focus 3).

RC.31 §7 already set `busy` aside as "its own card, before the first card that needs it", and named Tasks 37 and 41 as
that first need. Task 32 needs it first. That card is not this one: it changes `bootstrap/` (D §5.1 line 337: "any other
clock or sleep an adapter takes ... is filled from `edges.clock` or `edges.sleeper`") and likely `process_lock.py`'s
cache, and it carries an owner question (the `kernel` `Clock` has only `now()`, so the production lock would measure its
wait on wall time). The card rules forbid finishing a card by dropping cases, and a `Dropped: moved to` for these four
would leave the controller's `RepositoryLockTimeoutError` → `RepositoryBusy` mapping (`controller.py:232,249,277`)
unproved at this tier.

**So this card is cut in two:**

- **RC.32 (this spec):** `test_check_ref.py`, `test_run_git.py`, `test_explain_flow.py`, `test_verify_suite.py`,
  `test_measure_merge.py` (232 lines, 33 ids) run the real code. Nothing is dropped.
- **The follow-up card (to be cut, before RC.37):** "the real locks wait on the edges; `wired` gains `busy`", then
  `test_refresh_repository.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_set_card_status.py` (243 lines,
  28 ids) on `wired`. Section 8 lists what it must settle.

### 1. Goal

After this card the five files of section 0 build the real `WorkflowController` through `wired(...)` /
`controller(...)` of `tests/modules/workflow/application/wired.py` (RC.31), keep every path, function name and row id,
and assert only on a `Result`, a raised error, or what an edge fake recorded (`FakeGitPort.calls`,
`FakeCommandRunner.calls`). No file of the five imports `helpers.py`, `FakeFiles` or `FakeCommandRunner` directly any
more. Nothing in `unlit/` changes.

### 2. Inherited constraints

| Constraint | Source |
|---|---|
| Workflow tests keep `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper`, `FakeClock`; the other workflow fakes go | D §5.5 line 436; P Story F first paragraph |
| Edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake for `unlit`'s own code, disk or SQLite | D §4.1 lines 215-228 |
| Disk is real, in `SANDBOX`; `conftest.py` empties it before every test | D §5.3 lines 364-396; RC.31 §5 |
| A failure of the outside world is injected at the edge: a fake edge scripted to fail, else a real sandbox condition | D §3.1 lines 80-88 |
| A test keeps its path, function name and row ids; a gone id is listed under `Dropped:` | D §7 lines 457-468 |
| An assertion on an own-code fake becomes one on the `Result`, a real read, or an edge fake's record | D §7 line 462-464; recipe step 5 |
| `pytest --durations=10 <files>`: any test over 1 s is fixed or named | D §8 line 488; recipe step 8 |
| No `#` comments; docstrings state the contract; no wall clock in tests | CLAUDE.md; `tests/architecture/test_no_wall_clock.py` |
| `services/worktree_answers.py` and `services/integrate_answers.py` keep their `/abs/...` defaults (later cards use them) | explore; P Task 51 |
| Code wins where card, spec or plan disagree about what exists | card rules |

### 3. Files

| File | Action | `xarch where` |
|---|---|---|
| `tests/modules/workflow/application/test_check_ref.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_run_git.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_explain_flow.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_verify_suite.py` | modify | test, integration tier |
| `tests/modules/workflow/application/test_measure_merge.py` | modify | test, integration tier |

Each file may import `tests.fakes.*`, `tests.modules.workflow.application.wired`, the `services/*_answers.py` builders,
and the workflow contract and domain. Run `uv run xarch where <file>` before editing each. `wired.py` needs no new
keyword for these five (recipe step 3).

### 4. Observable behavior, file by file

Throughout, `REPO`, `WT` are those of `wired.py` (`SANDBOX/repo`, `SANDBOX/repo/.claude/worktrees/m1/task-9`).

### 4.1 `test_check_ref.py` (6 ids) and `test_run_git.py` (8 ids)

- The module constant `REPO = "/abs/repo"` becomes `str(REPO)` of `wired`; every argv and `CheckRef`/`RunGit` path is
  built from it. Rows that use a relative or blank path (`Path("repo")`, `Path("rel/repo")`, `Path("  ")`) keep it: the
  service refuses them before git (`repository_git_service.py:19-40`), and the `StepRefused` texts stay as they are.
- `step_parts(given)` becomes `w = wired(git=given)`; the call is `w.workflow.check_ref(when)` /
  `w.workflow.run_git(when)`; calls are read as `[tuple(call) for call in w.fakes.git.calls]`.
- Every row's expected `Result` and calls are unchanged apart from the path text. `GitFailed` texts are built from the
  scripted `GitError`s, so they follow the new argv.

### 4.2 `test_explain_flow.py` (7 ids: 1 + 3 + 3)

`walk_parts().controller` becomes `controller()` in all three tests. No fake is read; expected values are unchanged.

### 4.3 `test_verify_suite.py` (8 ids)

- `WT = "/case/wt"` becomes `wired`'s `WT`; `"/case/missing"` becomes `REPO / "missing"` (never made).
- `walk_parts(runner=FakeCommandRunner(given, directories=[WT]))` becomes `w = wired(commands=given, folders=[WT])`;
  `WT` is then a real folder and a directory `FakeCommandRunner` knows (wired.py `folders`; `verify.py:19` asks
  `runner.is_directory`).
- The `ran` column is `(argv, cwd)` pairs read from `w.fakes.commands.calls`, with `cwd` the text of `WT` in the form the
  runner records it (as today, `str`).
- The two refused rows name the new path in their `StepRefused` text
  (`... got PosixPath('<SANDBOX>/repo/missing')`); the relative row keeps `PosixPath('wt')`.
- Ids are kept, so `docs/project/engine-test-map/test_bases.md:143` and `test_integration.md:68` stay valid.

### 4.4 `test_measure_merge.py` (3 rows + 1 standalone)

- The git answers come from `integrate_answers.in_progress(str(WT))`, `finished(str(WT))` and
  `merge_status(str(WT))`; `STATUS_BROKE` is built over `merge_status(str(WT))`.
- `held(touched)` becomes real files: `wired(git=answers, files={WT / name: body for name, body in touched.items()})`.
  `MeasureMerge(WT)`. Expected `MergeMeasured` / `GitFailed` values are unchanged.
- `test_measure_merge_lets_an_unreadable_touched_file_propagate`: a real unreadable file. `wired(git=in_progress(str(WT)),
  files={WT / "a.js": MARKED})`, then the file's mode is set to `0o000`; `measure_merge` raises `PermissionError`
  (`merge_gate_service.py:68-69` reads through `DiskFiles.read_bytes`, which propagates `OSError`). The test restores the
  mode in a `finally` so the sandbox can be emptied. The suite runs as a non-root user; as root the read would succeed and
  the test would fail loudly, never pass falsely.
- The `worktree_answers.WT` import goes; the `FakeFiles` import goes.

### 5. Error paths

The only error paths are the ones the files already prove: a git failure scripted on `FakeGitPort` (§4.1, §4.4), a
command that cannot start scripted on `FakeCommandRunner` (§4.3), a missing or relative folder (§4.3, real sandbox
condition), and an unreadable file (§4.4, real sandbox condition). No case is fake-only; nothing is dropped.

### 6. Tests that prove it

All five files are integration tier: each drives a step through the real controller built by `bootstrap/` over the edge
fakes, with real disk in the sandbox.

- **Recipe step 1:** `uv run pytest --collect-only -q <the five files> > /tmp/before.txt` (33 ids).
- **Recipe step 4 (Review Focus 2):** flip one expected outcome per `Result` variant and see the real outcome in the
  failure, then put it back:
  - check_ref: `RefChecked(True)`, `RefChecked(False)`, one `GitFailed`, one `StepRefused`;
  - run_git: `GitRan`, one `GitFailed`, one `StepRefused`;
  - explain_flow: `TaskExplained` (first test), `UnknownFlow`, `FlowsRefused`;
  - verify_suite: `SuiteVerified`, `SuiteFailed`, `SuiteMissing`, `SuiteUnrunnable`, the missing-folder `StepRefused`;
  - measure_merge: `MergeMeasured(True, ...)`, `MergeMeasured(False, ...)`, `GitFailed`; for the standalone test, write
    the file readable and see `pytest.raises` fail.
  A row that passes with its outcome flipped is fixed in its `given`.
- **Recipe step 7:** `FakeFiles`, `FakeCommandRunner`, `FakeRepositoryLock`, `FakeBoardPort`, `helpers.py` and
  `walk_rig.py` keep users (the four deferred files and later batches): nothing is deleted; `LEGACY_WORKFLOW`,
  `LEGACY_SHARED` and `LEGACY_MOCKS` in `tests/architecture/test_fakes_are_edges.py` are unchanged.
- **Recipe step 8:** `uv run pytest -q --durations=10 <the five files>` all pass, none over 1 s (or named in the report);
  `--collect-only` after equals before; `uv run pytest -q tests/architecture` passes (the map rows name the same ids).
- **Recipe step 9:** the three gates, then one commit
  `tests(workflow): check_ref, run_git, explain_flow, verify_suite, measure_merge run the real code`, with no
  `Dropped:` list and a body line saying the four lock files wait for the `busy` card (section 0).

### 7. Out of scope

- `test_refresh_repository.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_set_card_status.py`: left on the
  old rig, untouched, for the follow-up card (section 0, section 8).
- `busy` in `wired.py`; any change in `unlit/` (`bootstrap/`, `process_lock.py`).
- Editing `services/worktree_answers.py` or `services/integrate_answers.py` (later cards use their defaults).
- Deleting any fake, helper, rig or port test; `LEGACY_*` tuples (Task 51).
- The other batches of Story F; every other module's tests; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; the profile;
  `pytest-xdist`.

### 8. What the follow-up card must settle (for whoever cuts it)

1. `bootstrap/` builds `ProcessLocks` with `sleep=edges.sleeper.sleep` and a monotonic read from `edges.clock`
   (D §5.1 line 337). Owner question: production would then measure the 600 s wait on `SystemClock.now()` (wall time)
   instead of `time.monotonic`, unless `Edges` or `Clock` gains a monotonic reading.
2. The process-wide `_LOCKS` cache keeps the first registry's sleep and clock; a per-test app needs its own edges on
   every acquire, or the cache must hand out the timing of the registry that asked (a `process_lock.py` change with its
   own unit test).
3. `wired(busy=...)`: the second holder holds the lock through a separate open file description (as another process
   would), never through the same thread's `RLock`; afterwards the lock is free.
4. The board's write lock (`BoardLockError`, `test_set_card_status.py::test_a_lock_not_taken_propagates`) is the
   harness project lock `board` with the same timeout; the same seam covers it.
5. Then the four files: drop `("lock", REPO)` / `("unlock", REPO)` from the expected git calls of
   `test_refresh_repository.py` and prove the hold either with a real lock asked from another thread at timeout 0 at the
   git call, or `moved to tests/acceptance/test_composition.py::test_a_worktree_step_holds_the_repositorys_git_lock_across_processes`;
   `test_set_card_status.py` cards become UUID-id cards on the real board, read back through `app.workflow_board.show`,
   and its map rows (`docs/project/engine-test-map/test_orchestrate.md:469,822,823`) are checked.

### 9. Handoff notes for the planner

- One task per file is too fine (Task Right-Sizing): two tasks suit — (A) `check_ref`, `run_git`, `explain_flow`
  (mechanical path and wiring swap); (B) `verify_suite`, `measure_merge` (folders, real files, the unreadable file).
- `wired`'s `folders` both makes the folder and tells `FakeCommandRunner` it exists (`wired.py:84`); there is no need to
  pass `directories=` by hand.
- Read `FakeCommandRunner.calls`' tuple shape (`tests/fakes/fake_command_runner.py`) before writing the `ran` column.
- A file mode of `0o000` blocks `fresh_sandbox()` only for folders, not files, but restore it anyway in `finally`.
- Run `uv run xarch where` on every file before editing, and `uv run xarch check --strict` before the commit. The commit
  is made by the executing engineer, never by the spec or plan step.

---

# RC.32 tests(workflow): five step files run the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `test_check_ref.py`, `test_run_git.py`, `test_explain_flow.py`, `test_verify_suite.py` and `test_measure_merge.py` build the real `WorkflowController` through `wired(...)` / `controller(...)`, keep all 33 ids, and assert only on a `Result`, a raised error, or an edge fake's record.

**Architecture:** Each file swaps `helpers.step_parts` / `helpers.walk_parts` (own-code fakes) for `tests/modules/workflow/application/wired.py` (RC.31), which builds the app through `bootstrap/` over the edge fakes with real disk in `SANDBOX`. Paths move from `/abs/...` and `/case/...` to `wired`'s `REPO` and `WT`. Nothing in `unlit/` changes; `wired.py` gains nothing.

**Tech Stack:** Python 3, pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/rc-32-tests-workflow-e9790e56.md` (prepended above this plan, verbatim).

## Global Constraints

- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only.
- A test keeps its path, function name and row ids; no id is dropped in this card (no `Dropped:` list).
- Edges are the ten of D §4.1 plus `Mock(spec=Reexec)`; no fake for `unlit`'s own code, disk or SQLite.
- Disk is real, in `SANDBOX`; `conftest.py` empties it before every test.
- No test asserts on the wall clock (`tests/architecture/test_no_wall_clock.py`).
- `services/worktree_answers.py` and `services/integrate_answers.py` keep their `/abs/...` defaults: do not edit them.
- Do not delete `FakeFiles`, `FakeCommandRunner`, `FakeRepositoryLock`, `FakeBoardPort`, `helpers.py`, `walk_rig.py`; do not touch `LEGACY_WORKFLOW`, `LEGACY_SHARED`, `LEGACY_MOCKS` in `tests/architecture/test_fakes_are_edges.py`.
- Out of scope, untouched: `test_refresh_repository.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_set_card_status.py`, `wired.py`, everything in `unlit/`, `tests/scenario/`.
- `pytest --durations=10 <the five files>`: any test over 1 s is fixed or named in the report.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never loosen the profile, a guard, a gate or an existing test.

## Review Focus

1. **A row that passes for the wrong reason after the swap** (e.g. a git answer keyed on the old `/abs/repo` argv, so `FakeGitPort` raises `LookupError` and nothing matches). Expected: every `Result` variant fails visibly when its expected value is flipped. Pinned by the outcome-flip steps (Task 1 Step 5, Task 2 Step 6).
2. **The unreadable-file test run as root** — the read succeeds. Expected: the test fails loudly, never passes. `pytest.raises(PermissionError)` already fails when nothing is raised; Task 2 Step 6 proves it by leaving the file readable once.
3. **A `0o000` file left behind** in the sandbox after the unreadable-file test fails. Expected: the next test's `fresh_sandbox()` still works. The test restores the mode in `finally` (Task 2 Step 3).
4. **The "missing worktree" row whose folder exists by accident.** Expected: `REPO / "missing"` is never made — it is not passed in `folders` and `wired` makes only `REPO`; the row's `StepRefused` names it (Task 2 Step 2 row "a worktree that does not exist is refused").
5. **The `cwd` text form `FakeCommandRunner` records** (a `str`, not a `Path`). Expected: the `ran` column compares against `CWD = str(WT)`; a `Path` there would never equal. Pinned by the green/red/opt-out/unrunnable rows of Task 2 Step 2.

---

## Facts the engineer needs (read before Task 1)

- `tests/modules/workflow/application/wired.py`:
  - `REPO: Path` (= `SANDBOX/repo`, made by every `wired()` call), `WT: Path` (= `REPO/.claude/worktrees/m1/task-9`, **not** made unless given in `folders` or as a parent of `files`).
  - `wired(git=..., files=..., folders=..., commands=...) -> Wired`; `Wired.workflow` is the real `WorkflowController`, `Wired.fakes.git` is the `FakeGitPort`, `Wired.fakes.commands` is the `FakeCommandRunner`.
  - `folders` both makes the folders on disk and tells `FakeCommandRunner.is_directory` they exist (`wired.py:84`).
  - `files` writes each `Path: str|bytes` (str as UTF-8), parents made.
  - `controller(**given)` is `wired(**given).workflow`.
- `FakeGitPort.calls` is a `list[list[str]]` (`tests/fakes/fake_git.py:22`); unscripted argv raises `LookupError`.
- `FakeCommandRunner.calls` is a `list[tuple[list[str], str, dict | None]]` — `(argv, cwd, env)` with `cwd` a `str` (`tests/fakes/fake_command_runner.py`).
- `VerifyService._worktree` (`unlit/modules/workflow/application/services/verify.py:15-21`) refuses with `verify.run_suite needs an existing absolute worktree directory, got {worktree!r}` — the `repr` of the `Path` given.
- `MergeGateService._marked` (`merge_gate_service.py:68-69`) calls `DiskFiles.is_file` then `read_bytes`; `LocalFiles.read_bytes` (`unlit/infra/files.py:49-57`) only swallows `FileNotFoundError`, so a `0o000` file raises `PermissionError`.
- `integrate_answers.in_progress(worktree)`, `finished(worktree)`, `status(worktree)` take the worktree as a `str`.
- `uv run xarch where <file>` says each of the five is "test, integration tier, mirrors application/controller.py in module 'workflow'".

---

### Task 1: check_ref, run_git, explain_flow run the real controller

Mechanical path and wiring swap. These are test-only changes over code that already behaves; the RED step here is the outcome flip (Step 5), which proves each row reaches the real controller.

**Files:**
- Modify: `tests/modules/workflow/application/test_check_ref.py` (whole file)
- Modify: `tests/modules/workflow/application/test_run_git.py` (whole file)
- Modify: `tests/modules/workflow/application/test_explain_flow.py` (whole file)

**Interfaces:**
- Consumes: `tests.modules.workflow.application.wired.REPO: Path`, `wired(git=...) -> Wired`, `controller() -> WorkflowController`.
- Produces: nothing new; the 21 ids (6 + 8 + 7) are unchanged.

- [ ] **Step 1: Record the ids before**

Run:
```bash
uv run xarch where tests/modules/workflow/application/test_check_ref.py
uv run xarch where tests/modules/workflow/application/test_run_git.py
uv run xarch where tests/modules/workflow/application/test_explain_flow.py
uv run pytest --collect-only -q tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py > /tmp/before.txt
tail -1 /tmp/before.txt
```
Expected: each `where` says "test, integration tier"; the last line is `33 tests collected`.

- [ ] **Step 2: Rewrite `test_check_ref.py`**

Replace the whole file with:

```python
"""Integration: a ref probe in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO as REPO_PATH
from tests.modules.workflow.application.wired import wired
from unlit.modules.workflow.contract import CheckRef, GitFailed, RefChecked, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = str(REPO_PATH)
VERIFY = ("-C", REPO, "rev-parse", "--verify", "--quiet", "refs/heads/main")
MAIN_ABSENT = GitError("no output", argv=list(VERIFY), exit_code=1)
VERIFY_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(VERIFY), exit_code=128)
VERIFY_NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(VERIFY), exit_code=None)

CHECK_REF = [
    pytest.param({VERIFY: f"{'1' * 40}\n"}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(True), [VERIFY],
                 id="a ref that resolves exists"),
    pytest.param({VERIFY: MAIN_ABSENT}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(False), [VERIFY],
                 id="a ref git answers exit 1 for does not exist"),
    pytest.param({VERIFY: VERIFY_BROKE}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_BROKE), 128), [VERIFY],
                 id="a broken repository is a git failure never read as absent"),
    pytest.param({VERIFY: VERIFY_NO_GIT}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_NO_GIT), None), [VERIFY],
                 id="git that cannot start is a git failure never read as absent"),
    pytest.param({}, CheckRef(Path(REPO), "  "), StepRefused("check_ref needs a non-empty ref, got '  '"), [],
                 id="a blank ref is refused before git runs"),
    pytest.param({}, CheckRef(Path("repo"), "refs/heads/main"),
                 StepRefused("check_ref needs an absolute path for repo, got PosixPath('repo')"), [],
                 id="a relative repo is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", CHECK_REF)
def test_check_ref(given, when, then, calls):
    w = wired(git=given)

    assert (w.workflow.check_ref(when), [tuple(call) for call in w.fakes.git.calls]) == (then, calls)
```

- [ ] **Step 3: Rewrite `test_run_git.py`**

Replace the whole file with:

```python
"""Integration: one git command run in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO as REPO_PATH
from tests.modules.workflow.application.wired import wired
from unlit.modules.workflow.contract import GitFailed, GitRan, RunGit, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = str(REPO_PATH)
HEAD = ("symbolic-ref", "--quiet", "--short", "HEAD")
HEAD_ARGV = ("-C", REPO, *HEAD)
LOG = ("log", "-1", "--format=%H %s")
LOG_ARGV = ("-C", REPO, *LOG)
NO_HEAD = GitError("no output", argv=list(HEAD_ARGV), exit_code=1)
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(HEAD_ARGV),
                            exit_code=128)
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(HEAD_ARGV), exit_code=None)

RUN_GIT = [
    pytest.param({HEAD_ARGV: "main\n"}, RunGit(Path(REPO), HEAD), GitRan("main\n"), [HEAD_ARGV],
                 id="git exiting 0 answers its whole stdout with the trailing newline kept"),
    pytest.param({LOG_ARGV: f"{'1' * 40} first commit\n"}, RunGit(Path(REPO), LOG), GitRan(f"{'1' * 40} first commit\n"), [LOG_ARGV],
                 id="an argument holding a space reaches git as one argument"),
    pytest.param({HEAD_ARGV: NO_HEAD}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_HEAD), 1), [HEAD_ARGV],
                 id="git exiting 1 is a git failure carrying exit code 1"),
    pytest.param({HEAD_ARGV: NOT_A_REPOSITORY}, RunGit(Path(REPO), HEAD), GitFailed(str(NOT_A_REPOSITORY), 128), [HEAD_ARGV],
                 id="git exiting 128 is a git failure carrying exit code 128"),
    pytest.param({HEAD_ARGV: NO_GIT}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_GIT), None), [HEAD_ARGV],
                 id="git that cannot start is a git failure with no exit code"),
    pytest.param({}, RunGit(Path("rel/repo"), HEAD),
                 StepRefused("run_git needs an absolute path for repo, got PosixPath('rel/repo')"), [],
                 id="a relative repo is refused before git runs"),
    pytest.param({}, RunGit(Path("  "), HEAD), StepRefused("run_git needs an absolute path for repo, got PosixPath('  ')"), [],
                 id="a blank repo is refused before git runs"),
    pytest.param({}, RunGit(Path(REPO), ()), StepRefused("run_git needs at least one git argument, got ()"), [],
                 id="no git argument is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", RUN_GIT)
def test_run_git(given, when, then, calls):
    w = wired(git=given)

    assert (w.workflow.run_git(when), [tuple(call) for call in w.fakes.git.calls]) == (then, calls)
```

- [ ] **Step 4: Rewrite `test_explain_flow.py`**

Replace the whole file with (the local name is `workflow`, so it never shadows the imported `controller`):

```python
"""Integration: one flow of a repository profile explained, through the controller over the fakes."""

import pytest

from tests.modules.workflow.application.wired import controller
from unlit.modules.workflow.contract import DeclarationProblem, ExplainFlow, ExplainTask, FlowsRefused, TaskExplained, UnknownFlow

TASK = {"name": "task", "remove": ["validate_plan"]}
QUICK = {"name": "quick", "remove": ["plan"]}
FIXED = {"name": "task", "step": {"fix": {"model": "claude-opus-5-5"}}}
FLOWS = {"task": TASK, "quick": QUICK, "fast": {"name": "fast", "remove": ["spec"]}}


def test_a_named_flow_is_task_explained_as_its_task():
    workflow = controller()

    answer = workflow.explain_flow(ExplainFlow("quick", FLOWS))

    assert (isinstance(answer, TaskExplained), answer) == (True, workflow.explain_task(ExplainTask(task_edits=QUICK)))


@pytest.mark.parametrize("flows, asked, same_as", [
    pytest.param({}, ExplainFlow("task", {}), ExplainTask(), id="task the profile does not write is the bundled task"),
    pytest.param(FLOWS, ExplainFlow("task", FLOWS, max_fixes=3), ExplainTask(max_fixes=3, task_edits=TASK),
                 id="the fix cap checks the flow"),
    pytest.param({"task": FIXED}, ExplainFlow("task", {"task": FIXED}, max_fixes=2),
                 ExplainTask(max_fixes=2, task_edits=FIXED), id="a flow only a checked task accepts"),
])
def test_a_flow_is_explained_as_its_task(flows, asked, same_as):
    workflow = controller()

    assert asked.flows == flows
    assert workflow.explain_flow(asked) == workflow.explain_task(same_as)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FLOWS, ExplainFlow("nope", FLOWS), UnknownFlow("nope", ("fast", "quick", "task")),
                 id="an unknown flow names the profile's flows, sorted"),
    pytest.param({}, ExplainFlow("nope", {}), UnknownFlow("nope", ()), id="an unknown flow of a profile with none"),
    pytest.param({"task": FIXED}, ExplainFlow("task", {"task": FIXED}), FlowsRefused((
        DeclarationProblem("workflow.task.step.fix", "is not a step of this flow"),
    )), id="a refused flow keys its problems as the profile names them"),
])
def test_explain_flow_refuses(given, when, then):
    assert when.flows == given
    assert controller().explain_flow(when) == then
```

- [ ] **Step 5: Flip one outcome per `Result` variant and see it fail (RED proof)**

One at a time, edit the expected value, run, see the failure show the real outcome, then put it back:

| File | Row id | Flip |
|---|---|---|
| `test_check_ref.py` | `a ref that resolves exists` | `RefChecked(True)` → `RefChecked(False)` |
| `test_check_ref.py` | `a ref git answers exit 1 for does not exist` | `RefChecked(False)` → `RefChecked(True)` |
| `test_check_ref.py` | `a broken repository is a git failure never read as absent` | `GitFailed(str(VERIFY_BROKE), 128)` → `GitFailed(str(VERIFY_BROKE), 1)` |
| `test_check_ref.py` | `a blank ref is refused before git runs` | `StepRefused("check_ref needs a non-empty ref, got '  '")` → `StepRefused("x")` |
| `test_run_git.py` | `git exiting 0 answers its whole stdout with the trailing newline kept` | `GitRan("main\n")` → `GitRan("main")` |
| `test_run_git.py` | `git exiting 1 is a git failure carrying exit code 1` | `GitFailed(str(NO_HEAD), 1)` → `GitFailed(str(NO_HEAD), 128)` |
| `test_run_git.py` | `no git argument is refused before git runs` | the `StepRefused(...)` text → `StepRefused("x")` |
| `test_explain_flow.py` | `test_a_named_flow_is_task_explained_as_its_task` | `(True, ...)` → `(False, ...)` |
| `test_explain_flow.py` | `an unknown flow of a profile with none` | `UnknownFlow("nope", ())` → `UnknownFlow("nope", ("task",))` |
| `test_explain_flow.py` | `a refused flow keys its problems as the profile names them` | `"workflow.task.step.fix"` → `"workflow.task.step.fixx"` |

Run after each flip: `uv run pytest -q tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py`
Expected: exactly the flipped test FAILS, its diff showing the real result (not a `LookupError` from `FakeGitPort`). Put the value back. A row that still passes with its outcome flipped is fixed in its `given` before going on.

- [ ] **Step 6: Run the three files green**

Run: `uv run pytest -q --durations=10 tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py`
Expected: `21 passed`, no test over 1 s.

Run: `uv run ruff check tests/modules/workflow/application/`
Expected: `All checks passed!`

Run: `git diff --stat`
Expected: only the three files changed (`git status` also shows the untracked spec/plan, which are not yours to add).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py
git commit -m "tests(workflow): check_ref, run_git, explain_flow run the real code" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
(If the run engine requires a `Plan-Hash` trailer on card branches, add the one it names; the workflow's own commit carries it otherwise.)

---

### Task 2: verify_suite and measure_merge on real folders and real files

**Files:**
- Modify: `tests/modules/workflow/application/test_verify_suite.py` (whole file)
- Modify: `tests/modules/workflow/application/test_measure_merge.py` (whole file)

**Interfaces:**
- Consumes: `wired.REPO: Path`, `wired.WT: Path`, `wired(git=..., files=..., folders=..., commands=...) -> Wired`, `Wired.fakes.commands.calls`, `integrate_answers.MARKED`, `PLAIN`, `finished(worktree: str)`, `in_progress(worktree: str)`, `status(worktree: str)`.
- Produces: nothing new; the 12 ids (8 + 3 + 1) are unchanged.

- [ ] **Step 1: Check the tier**

Run:
```bash
uv run xarch where tests/modules/workflow/application/test_verify_suite.py
uv run xarch where tests/modules/workflow/application/test_measure_merge.py
```
Expected: both "test, integration tier".

- [ ] **Step 2: Rewrite `test_verify_suite.py`**

Replace the whole file with (`CWD` is the `str` form `FakeCommandRunner` records; `MISSING` is never made):

```python
"""Integration: a verification suite judged in a worktree, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO, WT, wired
from unlit.modules.workflow.contract import (
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    VerifySuite,
)
from unlit.modules.workflow.domain.command_result import CommandResult

CWD = str(WT)
MISSING = REPO / "missing"
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
CALLER_EMPTY = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)

ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], CWD), (["pytest"], CWD)], id="a green suite is verified"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(WT, ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], CWD), (["pytest"], CWD)],
                 id="a red command fails with the suite's detail"),
    pytest.param([(["pytest"], RED)], VerifySuite(WT, ("pytest",), True),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["pytest"], CWD)],
                 id="an opt-out does not skip a given suite"),
    pytest.param([], VerifySuite(WT, (), False), SuiteMissing(CALLER_EMPTY), [],
                 id="an empty suite not allowed is missing and runs nothing"),
    pytest.param([], VerifySuite(WT, (), True), SuiteVerified(), [],
                 id="an empty suite allowed is verified and runs nothing"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope"))],
                 VerifySuite(WT, ("nope",), False),
                 SuiteUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], CWD)], id="a command that cannot start is unrunnable naming it"),
    pytest.param([], VerifySuite(MISSING, ("pytest",), False),
                 StepRefused(f"verify.run_suite needs an existing absolute worktree directory, got {MISSING!r}"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], VerifySuite(Path("wt"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
]


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_verify_suite(given, when, then, ran):
    w = wired(commands=given, folders=[WT])

    result = w.workflow.verify_suite(when)

    assert (result, [(argv, cwd) for argv, cwd, _env in w.fakes.commands.calls]) == (then, ran)
```

- [ ] **Step 3: Rewrite `test_measure_merge.py`**

Replace the whole file with (no `FakeFiles`, no `helpers`, no `worktree_answers.WT`; the touched files are real files under `WT`; the unreadable file is a real `0o000` file whose mode is restored in `finally`):

```python
"""Integration: measuring the merge in a worktree, answered as a result through the controller."""

import pytest

from tests.modules.workflow.application.services.integrate_answers import MARKED, PLAIN, finished, in_progress
from tests.modules.workflow.application.services.integrate_answers import status as merge_status
from tests.modules.workflow.application.wired import WT, wired
from unlit.modules.workflow.contract import GitFailed, MeasureMerge, MergeMeasured
from unlit.modules.workflow.domain.errors import GitError

STATUS_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git",
                        argv=list(merge_status(str(WT))), exit_code=128)

MEASURES = [
    pytest.param((in_progress(str(WT)), {"a.js": MARKED}), MeasureMerge(WT), MergeMeasured(True, "UU a.js\n", ("a.js",)),
                 id="a merge in progress is measured with its marked file"),
    pytest.param((finished(str(WT)), {"a.js": PLAIN}), MeasureMerge(WT), MergeMeasured(False, "", ()),
                 id="a finished merge leaves nothing to report"),
    pytest.param(({**finished(str(WT)), merge_status(str(WT)): STATUS_BROKE}, {"a.js": PLAIN}), MeasureMerge(WT),
                 GitFailed(str(STATUS_BROKE), 128),
                 id="a failing status is a git failure"),
]


@pytest.mark.parametrize("given, when, then", MEASURES)
def test_measure_merge(given, when, then):
    answers, touched = given
    w = wired(git=answers, files={WT / name: body for name, body in touched.items()})

    assert w.workflow.measure_merge(when) == then


def test_measure_merge_lets_an_unreadable_touched_file_propagate():
    unreadable = WT / "a.js"
    w = wired(git=in_progress(str(WT)), files={unreadable: MARKED})
    unreadable.chmod(0o000)
    try:
        with pytest.raises(PermissionError):
            w.workflow.measure_merge(MeasureMerge(WT))
    finally:
        unreadable.chmod(0o644)
```

- [ ] **Step 4: Run the two files**

Run: `uv run pytest -q --durations=10 tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py`
Expected: `12 passed`, none over 1 s.

- [ ] **Step 5: Check the imports left**

Run: `grep -nE "helpers|FakeFiles|FakeCommandRunner|walk_parts|step_parts|worktree_answers" tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py`
Expected: no output.

- [ ] **Step 6: Flip one outcome per `Result` variant and see it fail (RED proof)**

One at a time; run, see the real outcome in the failure, put it back:

| File | Row id | Flip |
|---|---|---|
| `test_verify_suite.py` | `a green suite is verified` | `SuiteVerified()` → `SuiteMissing("x")` |
| `test_verify_suite.py` | `a red command fails with the suite's detail` | `"... 1 failed"` → `"... 2 failed"` |
| `test_verify_suite.py` | `an empty suite not allowed is missing and runs nothing` | `SuiteMissing(CALLER_EMPTY)` → `SuiteVerified()` |
| `test_verify_suite.py` | `a command that cannot start is unrunnable naming it` | `SuiteUnrunnable(...)` text → `SuiteUnrunnable("x")` |
| `test_verify_suite.py` | `a worktree that does not exist is refused` | add `MISSING` to the test's `folders` (`wired(commands=given, folders=[WT, MISSING])`) and see the row fail with `AssertionError: no scripted answer for ['pytest']` from `FakeCommandRunner` (the row scripts no command, so once the folder exists the suite reaches the runner) instead of `StepRefused` — this proves the refusal comes from the real missing folder |
| `test_measure_merge.py` | `a merge in progress is measured with its marked file` | `MergeMeasured(True, "UU a.js\n", ("a.js",))` → `MergeMeasured(True, "UU a.js\n", ())` |
| `test_measure_merge.py` | `a finished merge leaves nothing to report` | `MergeMeasured(False, "", ())` → `MergeMeasured(True, "", ())` |
| `test_measure_merge.py` | `a failing status is a git failure` | `GitFailed(str(STATUS_BROKE), 128)` → `GitFailed(str(STATUS_BROKE), 1)` |
| `test_measure_merge.py` | `test_measure_merge_lets_an_unreadable_touched_file_propagate` | change `unreadable.chmod(0o000)` to `unreadable.chmod(0o644)` and see `Failed: DID NOT RAISE <class 'PermissionError'>` |

Run after each flip: `uv run pytest -q tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py`
Expected: only the flipped test FAILS. Put the value back. A row that passes with its outcome flipped is fixed in its `given`.

- [ ] **Step 7: Ids unchanged, architecture meta-tests, durations**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py > /tmp/after.txt
diff /tmp/before.txt /tmp/after.txt && echo SAME
uv run pytest -q --durations=10 tests/modules/workflow/application/test_check_ref.py tests/modules/workflow/application/test_run_git.py tests/modules/workflow/application/test_explain_flow.py tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py
uv run pytest -q tests/architecture
```
Expected: `SAME` (33 ids; if `/tmp/before.txt` is gone, check instead that `git diff HEAD~2 -- <the five files> | grep 'id='` shows no `id=` string changed); `33 passed`, none over 1 s; architecture `passed` (the map rows in `docs/project/engine-test-map/test_bases.md:143` and `test_integration.md:68` still name real ids).

- [ ] **Step 8: The three gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass (exit 0).

- [ ] **Step 9: Commit**

```bash
git add tests/modules/workflow/application/test_verify_suite.py tests/modules/workflow/application/test_measure_merge.py
git commit -m "tests(workflow): check_ref, run_git, explain_flow, verify_suite, measure_merge run the real code" \
  -m "verify_suite runs over real folders in the sandbox and measure_merge reads real files, an unreadable one included. The four lock files (refresh_repository, ensure_worktree, merge_tip, set_card_status) wait for the card that gives wired a busy lock." \
  -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```
No `Dropped:` list: no id is gone.

---

## Self-review against the spec

- §1 goal: five files on `wired`/`controller` — Tasks 1 and 2; no `helpers`/`FakeFiles`/`FakeCommandRunner` import — Task 2 Step 5; nothing in `unlit/` — no task touches it.
- §4.1 — Task 1 Steps 2-3 (relative and blank rows keep their paths and texts). §4.2 — Task 1 Step 4. §4.3 — Task 2 Step 2 (`WT` via `folders`, `MISSING = REPO / "missing"`, `cwd` as `str`, relative row keeps `PosixPath('wt')`). §4.4 — Task 2 Step 3 (answers over `str(WT)`, real files, `0o000` with `finally`).
- §6 recipe steps 1, 4, 7, 8, 9 — Task 1 Step 1, Task 1 Step 5 / Task 2 Step 6, Global Constraints (nothing deleted), Task 2 Step 7, Task 2 Steps 8-9.
- §7 out of scope — Global Constraints.
- Commits: the spec's recipe step 9 asks for one commit; the plan's per-task commits make two. Task 2's commit carries the spec's message and body, so the branch tip reads as the spec asks; the executor may squash the two if the card needs exactly one.
- The code in Tasks 1 and 2 was run once by the planner against this tree: 33 passed in 0.11 s, `ruff check` and `xarch check --strict` clean, `tests/architecture` 147 passed; then reverted.
<!-- task-pipeline: validated -->
