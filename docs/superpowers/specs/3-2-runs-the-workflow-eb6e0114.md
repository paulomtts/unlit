# 3.2 runs: the workflow steps adapter, its git steps tested — design spec

Card `eb6e0114`, plan key `bootstrap-untangle/steps-move`. Kind: refactor. Blocked by `3e091c7c` (3.1, the isolation
probe and the detacher, done on this branch: commits `59df9ec0`, `f5047383`).

Parent design spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `steps` (lines 206-213) and
"Rules that bind every task" (lines 66-79). Where this spec and the plan differ, the card is right: the plan's task
`steps` covers all ten methods (about 38 rows); this card covers the five git methods only and leaves the other five
to the next card.

## 1. Goal

`WorkflowControllerSteps`, the adapter that implements `runs`' port `WorkflowSteps` over the `workflow` controller,
lives in `unlit/modules/runs/adapters/`, unchanged, and its five git methods (`run_git`, `ref_exists`, `resolve_ref`,
`ensure_worktree`, `merge_tip`) have a unit test in `tests/modules/runs/adapters/test_workflow_controller_steps.py`.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| `R-MOVED`: `WorkflowControllerSteps` lives in `unlit/modules/runs/adapters/`, unchanged but for its imports. | parent spec §2, line 46 |
| `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it matches (for this card: the `Result`s of the five git methods). | parent spec §2, line 49; card |
| The file moves with `git mv` under the same name; the class name does not change; only `bootstrap/app.py`'s import changes with it. | parent spec §5.3, lines 318-320 |
| Test file `tests/modules/runs/adapters/test_<file>.py`; one case per variant of every matched `Result`, asserting the port's answer, or the raised error with its fields, and the command sent. | parent spec §5.3, lines 322-323 |
| D5: a small private class in the test file answers a `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`. | parent spec D5, lines 241-253 |
| `runs`' ports keep every method and docstring; workflow digests and commands do not change. | parent spec §8, lines 426-441 |
| New tests are written first; a moved file changes only its imports; no behaviour change; an existing assertion that turns red is a mistake to find, never a test to change. | parent plan lines 69-74 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only. | `CLAUDE.md` "Rules for every card"; parent plan line 75 |
| `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/` are not touched. | parent plan lines 76-77; card |
| Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. | `CLAUDE.md` "Gates"; parent plan line 78 |
| At most about 300 changed lines (`git diff -M --numstat`); stop and say so rather than work around it. | `CLAUDE.md` "Cutting cards"; card |
| Run `uv run xarch where <path>` before creating or moving a file. | `AGENTS.md`; parent plan line 68 |
| Temporary files only through `tempfile` or `tmp_path` (this card needs none). | `CLAUDE.md` "Rules for every card" |

## 3. Observable behaviour

### 3.1 The move

- `unlit/bootstrap/workflow_controller_steps.py` → `unlit/modules/runs/adapters/workflow_controller_steps.py` with
  `git mv`. Content byte-for-byte unchanged (189 lines). It imports only `unlit.kernel.stop`,
  `unlit.modules.runs.contract`, `unlit.modules.runs.domain.errors`, `unlit.modules.runs.domain.steps` and
  `unlit.modules.workflow.contract`, which `xarch where` allows for `adapters/` of `runs`.
- `unlit/bootstrap/app.py` line 26, `from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps`,
  is removed, and `from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps` is added
  in isort order among the `unlit.modules.runs.adapters.*` imports: after
  `unlit.modules.runs.adapters.runstore_run_records` (line 120), before `unlit.modules.runs.application.controller`.
  The use `steps=WorkflowControllerSteps(workflow)` (about line 777) stays as it is. Nothing else in `app.py` changes.
- After the move, `git grep unlit.bootstrap.workflow_controller_steps` finds nothing.

Every answer, error and command of the adapter, all ten methods, stays as it is. `tests/acceptance/test_composition.py`
and the integration tests of `runs` run the class over the real `workflow` controller and are not edited.

### 3.2 What the five git methods do (pinned by the new tests, not changed)

Each call sends exactly one command to the controller. Commands and results are those of
`unlit.modules.workflow.contract`; errors are those of `unlit.modules.runs.domain.errors`.

| Call | Command sent | Result → answer |
|---|---|---|
| `run_git(repo, argv)` | `run_git(RunGit(repo, argv))` | `GitRan(stdout)` → `stdout` untouched (trailing newline kept); `GitFailed(...)` → `None`; `StepRefused(message)` → `ValueError(message)` |
| `ref_exists(repo, ref)` | `check_ref(CheckRef(repo, ref))` | `RefChecked(exists)` → `exists` (`True` or `False`); `GitFailed(message, _)` → `WorkflowStepError(message)`; `StepRefused(message)` → `ValueError(message)` |
| `resolve_ref(repo, ref)` | `run_git(RunGit(repo, ("rev-parse", "--verify", "--quiet", ref)))` | `GitRan(stdout)` → `stdout.strip()`; `GitFailed(_, 1)` → `None`; `GitFailed(message, code)` with any other code, `None` included → `WorkflowStepError(message)`; `StepRefused(message)` → `ValueError(message)` |
| `ensure_worktree(branch, base, worktree, repo_dir)` | `ensure_worktree(EnsureWorktree(branch, base, worktree, repo_dir))` (so `fast_forward` is its default, `False`) | `WorktreeEnsured(...)` → `None`; `StepRefused(message)` → `ValueError(message)`; `GitFailed(message, _)` → `WorkflowStepError(message)`; `RepositoryBusy(repo, message)` → `RepositoryBusyError` with `.repo == repo`, `str(error) == message` |
| `merge_tip(repo_dir, worktree, integration_branch, base_branch, tip)` | `merge_tip(MergeTip(repo_dir, worktree, integration_branch, base_branch, tip))` | `TipMerged(created, conflict, files, merged, already_merged, detail)` → `TipMerge(conflict=conflict, already_merged=already_merged, files=files)`; `MergeInProgress(where, message)` → `UnfinishedMergeError` with `.worktree == str(where)`, `str(error) == message`; `StepRefused(message)` → `ValueError(message)`; `GitFailed(message, _)` → `WorkflowStepError(message)`; `RepositoryBusy(repo, message)` → `RepositoryBusyError` with `.repo`, message |

`RepositoryBusyError` subclasses `WorkflowStepError`. A test that expects `WorkflowStepError` from a `GitFailed`
therefore asserts the exact type (`type(excinfo.value) is WorkflowStepError`), so a `GitFailed` mistranslated as
`RepositoryBusyError` would turn it red.

## 4. Tests

All new tests are **unit tier**: they hand the adapter a stub of the `workflow` controller and check what it
translates, which is the unit tier's litmus for an adapter (parent spec D5, lines 248-250). A unit test may import
neither `bootstrap/` nor another module's controller, so the integration tier (real controller) is not the place; the
real controller path stays covered by the existing integration and acceptance tests (section 4.2). The test imports
only the adapter under test, `unlit.modules.runs.domain.errors`, `unlit.modules.runs.domain.steps` and
`unlit.modules.workflow.contract`. No process, no git, no filesystem: paths are `Path` literals such as
`Path("/repo")`, never resolved or created.

Shape (copy `tests/modules/runs/adapters/test_harness_run_detacher.py`, itself in the shape of
`tests/modules/resources/adapters/test_runstore_step_costs.py`): a module docstring `"""Unit: ..."""` stating the
contract of section 3.2; a private class `_Answering` built with the one `Result` to give back, with an `asked` list
and the four controller methods this card needs (`run_git`, `check_ref`, `ensure_worktree`, `merge_tip`), each
appending its command and returning the result; `pytest.mark.parametrize` tables, one per method (a separate table
for the raising rows is fine); each case asserts `(answer, workflow.asked) == (expected, [Command(...)])`, or uses
`pytest.raises(...) as excinfo` and asserts the error's type, fields, `str(...)` and `workflow.asked` in one tuple.
No comments. The stub implements only those four methods; the adapter's private `_Workflow` Protocol lists nine, but no
type-check gate runs, and the next card adds the other five to the same stub.

### 4.1 `tests/modules/runs/adapters/test_workflow_controller_steps.py` (written first, about 21 rows)

`run_git` (3 rows), command `RunGit(Path("/repo"), ("log", "-1"))`:

| Case | Result given | Asserted |
|---|---|---|
| ran | `GitRan("abc\n")` | answer `"abc\n"` (not stripped) |
| failed | `GitFailed("fatal: bad", 128)` | answer `None` |
| refused | `StepRefused("repo is not absolute")` | `ValueError`, `str == "repo is not absolute"` |

`ref_exists` (4 rows), command `CheckRef(Path("/repo"), "main")`:

| Case | Result given | Asserted |
|---|---|---|
| exists | `RefChecked(True)` | answer `True` |
| missing | `RefChecked(False)` | answer `False` |
| git failed | `GitFailed("fatal: bad", 128)` | exactly `WorkflowStepError`, `str == "fatal: bad"` |
| refused | `StepRefused(...)` | `ValueError` with the message |

`resolve_ref` (5 rows), command `RunGit(Path("/repo"), ("rev-parse", "--verify", "--quiet", "main"))`:

| Case | Result given | Asserted |
|---|---|---|
| resolved | `GitRan("0123abc\n")` | answer `"0123abc"` (stripped) |
| no such ref | `GitFailed("exit 1", 1)` | answer `None` |
| git failed | `GitFailed("fatal: bad", 128)` | exactly `WorkflowStepError`, `str == "fatal: bad"` |
| git did not start | `GitFailed("git not found", None)` | exactly `WorkflowStepError`, `str == "git not found"` |
| refused | `StepRefused(...)` | `ValueError` with the message |

`ensure_worktree` (4 rows), command `EnsureWorktree("ub/x", "dev", Path("/wt/x"), Path("/repo"))`:

| Case | Result given | Asserted |
|---|---|---|
| ensured | `WorktreeEnsured("ub/x", "/wt/x", False, False, True, 0, False)` | answer `None` |
| refused | `StepRefused(...)` | `ValueError` with the message |
| git failed | `GitFailed("fatal: bad", 128)` | exactly `WorkflowStepError`, `str == "fatal: bad"` |
| busy | `RepositoryBusy("/repo", "lock wait ran out")` | `RepositoryBusyError`, `.repo == "/repo"`, `str == "lock wait ran out"` |

`merge_tip` (5 rows), command `MergeTip(Path("/repo"), Path("/wt/int"), "integrate", "dev", "ub/x")`:

| Case | Result given | Asserted |
|---|---|---|
| merged | `TipMerged(created=True, conflict=True, files=("a.py", "b.py"), merged=None, already_merged=True, detail="CONFLICT")` | answer `TipMerge(conflict=True, already_merged=True, files=("a.py", "b.py"))`: the three fields carried over, each not its "nothing happened" value so a dropped or swapped field shows |
| merge in progress | `MergeInProgress("/wt/int", "finish the merge")` | `UnfinishedMergeError`, `.worktree == "/wt/int"`, `str == "finish the merge"` |
| refused | `StepRefused(...)` | `ValueError` with the message |
| git failed | `GitFailed("fatal: bad", 128)` | exactly `WorkflowStepError`, `str == "fatal: bad"` |
| busy | `RepositoryBusy("/repo", "lock wait ran out")` | `RepositoryBusyError`, `.repo == "/repo"`, `str == "lock wait ran out"` |

Every row also asserts `workflow.asked == [<the command above>]`: exactly one command, with every field as given.

### 4.2 Existing tests

No existing test is edited. `tests/acceptance/test_composition.py` (including
`test_the_steps_adapter_answers_the_two_bundled_digests`) and the integration tests of `runs` reach the class through
`bootstrap/app.py` over the real `workflow` controller; they are what proves the `app.py` import change wires the same
class.

## 5. Error paths

The adapter's error paths for the five git methods are listed in 3.2, each pinned by a row in 4.1. The move adds none:
an import left pointing at `unlit.bootstrap.workflow_controller_steps` fails collection (`ModuleNotFoundError`), which
the gate catches. `xarch check --strict` must stay clean, which needs a test that reaches the moved file
(`guards.dead-code.untested`, parent spec D5 line 252); the new test does.

## 6. Out of scope

- Tests of `verify_suite`, `check`, `refresh_repository`, `set_card_status` and `workflow_digests`: the next card adds
  them to the same test file.
- Any new method of the adapter or of `WorkflowSteps` (parent §5 D4's new method belongs to the `agent-phases` task).
- `WorkflowSubtaskWalker` (sibling card `walker`), the harness adapters (3.1, done), the run store adapters (S2).
- Parent §5.4 and every other section of the parent spec.
- Any change to the adapter's code, docstrings or names, to `workflow`, or to `runs`' domain.
- `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/`.

## 7. Size

About 180 new test lines plus 2 changed import lines in `app.py`; the 189 moved lines are not counted (`git diff -M`
shows a rename with 0 changes). Under the 300-line limit and the 10-file limit (non-test files: the move and
`app.py`). If the test passes 300 changed lines, stop and say so.

## 8. Notes for the planner

- One task: the test first (it fails on `ModuleNotFoundError` for
  `unlit.modules.runs.adapters.workflow_controller_steps`), then the `git mv`, then the `app.py` import; then the
  test passes. A reviewer could not reject the move while approving its test, so they belong together.
- Run `uv run xarch where unlit/modules/runs/adapters/workflow_controller_steps.py` and
  `uv run xarch where tests/modules/runs/adapters/test_workflow_controller_steps.py` first.
- Verify with `uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`,
  `uv run pytest -q tests/acceptance/test_composition.py`, `uv run ruff check` and `uv run xarch check --strict`; the
  whole suite runs at the verify step.
- Commits on card branches carry the `Plan-Hash` trailer the workflow gives.
