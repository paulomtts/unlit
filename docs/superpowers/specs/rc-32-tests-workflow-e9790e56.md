# RC.32 tests(workflow): five step files run the real code; four wait for the real lock

Card `e9790e56`, story "SF Workflow onto real code", milestone M09 Real-code tests. Plan: Story F, Task 32, and "The
migration recipe".

Parent documents (on the branch `docs/real-code-tests-spec`, commit `f649c345`):

- design spec `docs/superpowers/specs/2026-12-09-real-code-tests-design.md`, cited as **D §n (line)**;
- plan `docs/superpowers/plans/2026-12-09-real-code-tests.md`, cited as **P (line)**;
- the RC.31 spec `docs/superpowers/specs/rc-31-tests-workflow-8ef7ec69.md` (this tree), cited as **RC.31 §n**.

## 0. The split this card needs (read first)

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

## 1. Goal

After this card the five files of section 0 build the real `WorkflowController` through `wired(...)` /
`controller(...)` of `tests/modules/workflow/application/wired.py` (RC.31), keep every path, function name and row id,
and assert only on a `Result`, a raised error, or what an edge fake recorded (`FakeGitPort.calls`,
`FakeCommandRunner.calls`). No file of the five imports `helpers.py`, `FakeFiles` or `FakeCommandRunner` directly any
more. Nothing in `unlit/` changes.

## 2. Inherited constraints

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

## 3. Files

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

## 4. Observable behavior, file by file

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

## 5. Error paths

The only error paths are the ones the files already prove: a git failure scripted on `FakeGitPort` (§4.1, §4.4), a
command that cannot start scripted on `FakeCommandRunner` (§4.3), a missing or relative folder (§4.3, real sandbox
condition), and an unreadable file (§4.4, real sandbox condition). No case is fake-only; nothing is dropped.

## 6. Tests that prove it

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

## 7. Out of scope

- `test_refresh_repository.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_set_card_status.py`: left on the
  old rig, untouched, for the follow-up card (section 0, section 8).
- `busy` in `wired.py`; any change in `unlit/` (`bootstrap/`, `process_lock.py`).
- Editing `services/worktree_answers.py` or `services/integrate_answers.py` (later cards use their defaults).
- Deleting any fake, helper, rig or port test; `LEGACY_*` tuples (Task 51).
- The other batches of Story F; every other module's tests; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
  `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; the profile;
  `pytest-xdist`.

## 8. What the follow-up card must settle (for whoever cuts it)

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

## 9. Handoff notes for the planner

- One task per file is too fine (Task Right-Sizing): two tasks suit — (A) `check_ref`, `run_git`, `explain_flow`
  (mechanical path and wiring swap); (B) `verify_suite`, `measure_merge` (folders, real files, the unreadable file).
- `wired`'s `folders` both makes the folder and tells `FakeCommandRunner` it exists (`wired.py:84`); there is no need to
  pass `directories=` by hand.
- Read `FakeCommandRunner.calls`' tuple shape (`tests/fakes/fake_command_runner.py`) before writing the `ran` column.
- A file mode of `0o000` blocks `fresh_sandbox()` only for folders, not files, but restore it anyway in `finally`.
- Run `uv run xarch where` on every file before editing, and `uv run xarch check --strict` before the commit. The commit
  is made by the executing engineer, never by the spec or plan step.
