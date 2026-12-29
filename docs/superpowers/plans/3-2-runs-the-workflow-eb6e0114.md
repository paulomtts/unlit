# 3.2 runs: the workflow steps adapter, its git steps tested Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Move `WorkflowControllerSteps` from `unlit/bootstrap/` to `unlit/modules/runs/adapters/` unchanged, with a new
unit test that pins its five git methods (`run_git`, `ref_exists`, `resolve_ref`, `ensure_worktree`, `merge_tip`).

**Architecture:** The adapter moves with `git mv` under the same name; its content does not change (its imports already
point at `unlit.kernel.stop`, `unlit.modules.runs.contract`, `unlit.modules.runs.domain.*` and
`unlit.modules.workflow.contract`). Only `unlit/bootstrap/app.py`'s import line for it changes. A unit test written
first hands the adapter a private stub of the `workflow` controller that answers one fixed `Result` and records the
commands it was sent.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140, isort rule `I`, `PT` rules), `xarch` architecture checker,
`uv`.

**Spec:** `docs/superpowers/specs/3-2-runs-the-workflow-eb6e0114.md` (copied in full in the next section, before the
tasks).

## Global Constraints

- `R-MOVED`: `WorkflowControllerSteps` lives in `unlit/modules/runs/adapters/`, unchanged but for its imports.
- `R-TESTS`: every moved adapter has a unit test in `tests/modules/runs/adapters/` with a row for every variant of every `Result` it matches (for this card: the `Result`s of the five git methods).
- The file moves with `git mv` under the same name; the class name does not change; only `bootstrap/app.py`'s import changes with it.
- Test file `tests/modules/runs/adapters/test_<file>.py`; one case per variant of every matched `Result`, asserting the port's answer, or the raised error with its fields, and the command sent.
- A small private class in the test file answers a `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/` nor another module's controller. Nothing is added to `tests/fakes/`.
- `runs`' ports keep every method and docstring; workflow digests and commands do not change.
- New tests are written first; a moved file changes only its imports; no behaviour change; an existing assertion that turns red is a mistake to find, never a test to change.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/` are not touched.
- Gates green with this card alone: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- At most about 300 changed lines (`git diff -M --numstat`); stop and say so rather than work around it.
- Run `uv run xarch where <path>` before creating or moving a file.
- The test writes no files and starts no processes: paths are `Path` literals such as `Path("/repo")`, never resolved or created.

## Review Focus

1. A `GitFailed` must raise exactly `WorkflowStepError`, never its subclass `RepositoryBusyError`: a caller that retries
   a busy repository would otherwise retry a real git failure. Pinned by every raising row: the error's exact
   `type(...)` is part of the compared tuple, so `pytest.raises(WorkflowStepError)` catching a subclass is not enough.
2. `resolve_ref` treats only exit code 1 as "no such ref"; any other code, and `None` (git did not start), must raise.
   A person whose `git` is missing expects an error, not a silent "ref absent" that makes a run cut a new branch.
   Pinned by the `GitFailed("git not found", None)` row of `test_resolve_ref_raises_on_any_other_failed_git_or_a_refusal`.
3. `run_git` returns git's output untouched (trailing newline kept) while `resolve_ref` strips it: swapping the two
   would corrupt diff output or produce a commit id with `\n` that never matches. Pinned by `"abc\n"` → `"abc\n"` and
   `"0123abc\n"` → `"0123abc"`.
4. `merge_tip` carries `conflict`, `already_merged` and `files` over without swapping or dropping one: a dropped
   `conflict` would integrate a half-merged tree. Pinned by the merged row, where each field differs from its
   "nothing happened" value.
5. A refused or busy error keeps the workflow's message and fields verbatim (`RepositoryBusyError.repo`,
   `UnfinishedMergeError.worktree`, which is `str(where)`): the CLI shows them to a person. Pinned by comparing
   `vars(excinfo.value)` and `str(excinfo.value)` in every raising row.

---

## Spec

### 3.2 runs: the workflow steps adapter, its git steps tested — design spec

Card `eb6e0114`, plan key `bootstrap-untangle/steps-move`. Kind: refactor. Blocked by `3e091c7c` (3.1, the isolation
probe and the detacher, done on this branch: commits `59df9ec0`, `f5047383`).

Parent design spec: `docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md` on the local branch
`docs/bootstrap-untangle-spec` (read it with `git show docs/bootstrap-untangle-spec:<path>`). Parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md` on the same branch, section `steps` (lines 206-213) and
"Rules that bind every task" (lines 66-79). Where this spec and the plan differ, the card is right: the plan's task
`steps` covers all ten methods (about 38 rows); this card covers the five git methods only and leaves the other five
to the next card.

#### 1. Goal

`WorkflowControllerSteps`, the adapter that implements `runs`' port `WorkflowSteps` over the `workflow` controller,
lives in `unlit/modules/runs/adapters/`, unchanged, and its five git methods (`run_git`, `ref_exists`, `resolve_ref`,
`ensure_worktree`, `merge_tip`) have a unit test in `tests/modules/runs/adapters/test_workflow_controller_steps.py`.

#### 2. Inherited constraints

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

#### 3. Observable behaviour

##### 3.1 The move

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

##### 3.2 What the five git methods do (pinned by the new tests, not changed)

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

#### 4. Tests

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

##### 4.1 `tests/modules/runs/adapters/test_workflow_controller_steps.py` (written first, about 21 rows)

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

##### 4.2 Existing tests

No existing test is edited. `tests/acceptance/test_composition.py` (including
`test_the_steps_adapter_answers_the_two_bundled_digests`) and the integration tests of `runs` reach the class through
`bootstrap/app.py` over the real `workflow` controller; they are what proves the `app.py` import change wires the same
class.

#### 5. Error paths

The adapter's error paths for the five git methods are listed in 3.2, each pinned by a row in 4.1. The move adds none:
an import left pointing at `unlit.bootstrap.workflow_controller_steps` fails collection (`ModuleNotFoundError`), which
the gate catches. `xarch check --strict` must stay clean, which needs a test that reaches the moved file
(`guards.dead-code.untested`, parent spec D5 line 252); the new test does.

#### 6. Out of scope

- Tests of `verify_suite`, `check`, `refresh_repository`, `set_card_status` and `workflow_digests`: the next card adds
  them to the same test file.
- Any new method of the adapter or of `WorkflowSteps` (parent §5 D4's new method belongs to the `agent-phases` task).
- `WorkflowSubtaskWalker` (sibling card `walker`), the harness adapters (3.1, done), the run store adapters (S2).
- Parent §5.4 and every other section of the parent spec.
- Any change to the adapter's code, docstrings or names, to `workflow`, or to `runs`' domain.
- `architecture/`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`, `tests/fakes/`.

#### 7. Size

About 180 new test lines plus 2 changed import lines in `app.py`; the 189 moved lines are not counted (`git diff -M`
shows a rename with 0 changes). Under the 300-line limit and the 10-file limit (non-test files: the move and
`app.py`). If the test passes 300 changed lines, stop and say so.

#### 8. Notes for the planner

- One task: the test first (it fails on `ModuleNotFoundError` for
  `unlit.modules.runs.adapters.workflow_controller_steps`), then the `git mv`, then the `app.py` import; then the
  test passes. A reviewer could not reject the move while approving its test, so they belong together.
- Run `uv run xarch where unlit/modules/runs/adapters/workflow_controller_steps.py` and
  `uv run xarch where tests/modules/runs/adapters/test_workflow_controller_steps.py` first.
- Verify with `uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`,
  `uv run pytest -q tests/acceptance/test_composition.py`, `uv run ruff check` and `uv run xarch check --strict`; the
  whole suite runs at the verify step.
- Commits on card branches carry the `Plan-Hash` trailer the workflow gives.

---

## File Structure

| Path | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/adapters/workflow_controller_steps.py` | moved from `unlit/bootstrap/` with `git mv`, content unchanged (189 lines) | `WorkflowSteps` over the `workflow` controller |
| `unlit/bootstrap/app.py` | line 26 removed, one import added after line 120 | wires the moved class |
| `tests/modules/runs/adapters/test_workflow_controller_steps.py` | new (about 190 lines) | unit test of the five git methods |

`tests/modules/runs/adapters/__init__.py` already exists. Nothing else changes.

---

### Task 1: The workflow steps adapter, its git methods tested

**Files:**
- Move: `unlit/bootstrap/workflow_controller_steps.py` → `unlit/modules/runs/adapters/workflow_controller_steps.py`
- Modify: `unlit/bootstrap/app.py:26` (remove) and after `unlit/bootstrap/app.py:120` (add)
- Test: `tests/modules/runs/adapters/test_workflow_controller_steps.py` (create)

**Interfaces:**
- Consumes (unchanged, already in the repository):
  - `unlit.modules.workflow.contract` commands: `RunGit(repo: Path, argv: tuple[str, ...])`, `CheckRef(repo: Path, ref: str)`,
    `EnsureWorktree(branch: str, base: str, worktree: Path, repo_dir: Path, fast_forward: bool = False)`,
    `MergeTip(repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str)`.
  - `unlit.modules.workflow.contract` results: `GitRan(stdout: str)`, `GitFailed(message: str, exit_code: int | None)`,
    `StepRefused(message: str)`, `RefChecked(exists: bool)`, `RepositoryBusy(repo: str, message: str)`,
    `MergeInProgress(worktree: str, message: str)`,
    `WorktreeEnsured(branch: str, worktree: str, branch_existed: bool, worktree_existed: bool, created: bool, commit_count: int, base_fast_forwarded: bool)`,
    `TipMerged(created: bool, conflict: bool, files: tuple[str, ...], merged: str | None, already_merged: bool, detail: str)`.
  - `unlit.modules.runs.domain.errors`: `WorkflowStepError(RuntimeError)`, `RepositoryBusyError(repo: str, message: str)`
    (a `WorkflowStepError`, with `.repo`), `UnfinishedMergeError(worktree: str, message: str)` (with `.worktree`).
  - `unlit.modules.runs.domain.steps.TipMerge(conflict: bool, already_merged: bool, files: tuple[str, ...])`.
- Produces: `unlit.modules.runs.adapters.workflow_controller_steps.WorkflowControllerSteps(workflow)` with, unchanged,
  `run_git(repo: Path, argv: tuple[str, ...]) -> str | None`, `ref_exists(repo: Path, ref: str) -> bool`,
  `resolve_ref(repo: Path, ref: str) -> str | None`, `ensure_worktree(branch: str, base: str, worktree: Path, repo_dir: Path) -> None`,
  `merge_tip(repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge`, and its
  other five methods. The test stub `_Answering` implements only `run_git`, `check_ref`, `ensure_worktree` and
  `merge_tip`; the next card adds the other five controller methods to the same stub.

- [ ] **Step 1: Ask `xarch` where the two files belong**

Run:
```bash
uv run xarch where unlit/modules/runs/adapters/workflow_controller_steps.py
uv run xarch where tests/modules/runs/adapters/test_workflow_controller_steps.py
```
Expected: the first prints `part: adapters/ in module 'runs'` and `tested by: unit tier: tests/modules/runs/adapters/test_workflow_controller_steps.py`;
the second prints `kind: test, unit tier` and `mirrors: adapters/ in module 'runs'`. If either says something else,
stop and report it.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/runs/adapters/test_workflow_controller_steps.py` with exactly this content:

```python
"""Unit: `WorkflowControllerSteps` sends one `workflow` command per git call, every field as given, and translates the
`Result`: `run_git` answers git's output untouched, `None` when git failed; `ref_exists` whether the ref resolves;
`resolve_ref` the stripped commit, `None` on git's exit 1; `ensure_worktree` nothing; `merge_tip` the conflict, whether
the tip was already merged and the unmerged files. A refusal raises `ValueError`, any other failed git exactly
`WorkflowStepError`, a lock wait that ran out `RepositoryBusyError` with the repository, and a merge in progress
`UnfinishedMergeError` with the worktree, each with the workflow's message."""
from pathlib import Path

import pytest

from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.domain.errors import RepositoryBusyError, UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.steps import TipMerge
from unlit.modules.workflow.contract import (
    CheckRef,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RepositoryBusy,
    RunGit,
    StepRefused,
    TipMerged,
    WorktreeEnsured,
)

_Result = GitRan | GitFailed | StepRefused | RefChecked | WorktreeEnsured | RepositoryBusy | TipMerged | MergeInProgress

REPO = Path("/repo")
WORKTREE = Path("/wt/x")
INTEGRATION = Path("/wt/int")

REFUSED = StepRefused("repo is not absolute")
FAILED = GitFailed("fatal: bad", 128)
BUSY = RepositoryBusy("/repo", "lock wait ran out")

AS_REFUSED = (ValueError, "repo is not absolute", {})
AS_FAILED = (WorkflowStepError, "fatal: bad", {})
AS_BUSY = (RepositoryBusyError, "lock wait ran out", {"repo": "/repo"})

LOG = RunGit(REPO, ("log", "-1"))
CHECK = CheckRef(REPO, "main")
REV_PARSE = RunGit(REPO, ("rev-parse", "--verify", "--quiet", "main"))
ENSURE = EnsureWorktree("ub/x", "dev", WORKTREE, REPO)
MERGE = MergeTip(REPO, INTEGRATION, "integrate", "dev", "ub/x")


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[RunGit | CheckRef | EnsureWorktree | MergeTip] = []

    def run_git(self, cmd: RunGit) -> _Result:
        self.asked.append(cmd)
        return self.result

    def check_ref(self, cmd: CheckRef) -> _Result:
        self.asked.append(cmd)
        return self.result

    def ensure_worktree(self, cmd: EnsureWorktree) -> _Result:
        self.asked.append(cmd)
        return self.result

    def merge_tip(self, cmd: MergeTip) -> _Result:
        self.asked.append(cmd)
        return self.result


def _raised(excinfo: pytest.ExceptionInfo[Exception]) -> tuple[type, str, dict[str, object]]:
    return type(excinfo.value), str(excinfo.value), vars(excinfo.value)


@pytest.mark.parametrize("result, expected", [
    (GitRan("abc\n"), "abc\n"),
    (FAILED, None),
])
def test_run_git_answers_the_output_untouched_or_none_when_git_failed(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).run_git(REPO, ("log", "-1"))

    assert (answer, workflow.asked) == (expected, [LOG])


def test_a_refused_run_git_raises_value_error():
    workflow = _Answering(REFUSED)

    with pytest.raises(AS_REFUSED[0]) as excinfo:
        WorkflowControllerSteps(workflow).run_git(REPO, ("log", "-1"))

    assert (_raised(excinfo), workflow.asked) == (AS_REFUSED, [LOG])


@pytest.mark.parametrize("result, expected", [
    (RefChecked(True), True),
    (RefChecked(False), False),
])
def test_ref_exists_answers_whether_the_ref_resolves(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).ref_exists(REPO, "main")

    assert (answer, type(answer), workflow.asked) == (expected, bool, [CHECK])


@pytest.mark.parametrize("result, error", [
    (FAILED, AS_FAILED),
    (REFUSED, AS_REFUSED),
])
def test_ref_exists_raises_on_a_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).ref_exists(REPO, "main")

    assert (_raised(excinfo), workflow.asked) == (error, [CHECK])


@pytest.mark.parametrize("result, expected", [
    (GitRan("0123abc\n"), "0123abc"),
    (GitFailed("exit 1", 1), None),
])
def test_resolve_ref_answers_the_stripped_commit_or_none_on_exit_1(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).resolve_ref(REPO, "main")

    assert (answer, workflow.asked) == (expected, [REV_PARSE])


@pytest.mark.parametrize("result, error", [
    (FAILED, AS_FAILED),
    (GitFailed("git not found", None), (WorkflowStepError, "git not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_resolve_ref_raises_on_any_other_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).resolve_ref(REPO, "main")

    assert (_raised(excinfo), workflow.asked) == (error, [REV_PARSE])


def test_an_ensured_worktree_answers_nothing():
    workflow = _Answering(WorktreeEnsured("ub/x", "/wt/x", False, False, True, 0, False))

    answer = WorkflowControllerSteps(workflow).ensure_worktree("ub/x", "dev", WORKTREE, REPO)

    assert (answer, workflow.asked) == (None, [ENSURE])


@pytest.mark.parametrize("result, error", [
    (REFUSED, AS_REFUSED),
    (FAILED, AS_FAILED),
    (BUSY, AS_BUSY),
])
def test_ensure_worktree_raises_on_a_refusal_a_failed_git_or_a_busy_repository(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).ensure_worktree("ub/x", "dev", WORKTREE, REPO)

    assert (_raised(excinfo), workflow.asked) == (error, [ENSURE])


def test_a_merged_tip_answers_the_conflict_the_already_merged_flag_and_the_files():
    workflow = _Answering(
        TipMerged(created=True, conflict=True, files=("a.py", "b.py"), merged=None, already_merged=True, detail="CONFLICT"),
    )

    answer = WorkflowControllerSteps(workflow).merge_tip(REPO, INTEGRATION, "integrate", "dev", "ub/x")

    assert (answer, workflow.asked) == (TipMerge(conflict=True, already_merged=True, files=("a.py", "b.py")), [MERGE])


@pytest.mark.parametrize("result, error", [
    (MergeInProgress("/wt/int", "finish the merge"), (UnfinishedMergeError, "finish the merge", {"worktree": "/wt/int"})),
    (REFUSED, AS_REFUSED),
    (FAILED, AS_FAILED),
    (BUSY, AS_BUSY),
])
def test_merge_tip_raises_on_a_merge_in_progress_a_refusal_a_failed_git_or_a_busy_repository(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).merge_tip(REPO, INTEGRATION, "integrate", "dev", "ub/x")

    assert (_raised(excinfo), workflow.asked) == (error, [MERGE])
```

Notes for the implementer, not to be copied into the file:
- `pytest.raises(error[0])` takes the type from the table on purpose: ruff's `PT011` rejects a bare
  `pytest.raises(ValueError)` without `match`, and the exact type is then checked again through `_raised`, so a
  `RepositoryBusyError` where `WorkflowStepError` is expected turns the row red.
- `vars(excinfo.value)` is the error's own fields: `{}` for `ValueError` and `WorkflowStepError`, `{"repo": ...}` for
  `RepositoryBusyError`, `{"worktree": ...}` for `UnfinishedMergeError`.
- No `#` comment anywhere in the file (the `no-comments` guard).

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.adapters.workflow_controller_steps'`.

- [ ] **Step 4: Move the adapter**

Run:
```bash
git mv unlit/bootstrap/workflow_controller_steps.py unlit/modules/runs/adapters/workflow_controller_steps.py
```
Do not edit the moved file: its imports (`unlit.kernel.stop`, `unlit.modules.runs.contract`,
`unlit.modules.runs.domain.errors`, `unlit.modules.runs.domain.steps`, `unlit.modules.workflow.contract`) are already
the ones `adapters/` of `runs` may use.

- [ ] **Step 5: Point `app.py` at the new place**

In `unlit/bootstrap/app.py` delete line 26:

```python
from unlit.bootstrap.workflow_controller_steps import WorkflowControllerSteps
```

and replace this block (lines 120-121 before the deletion):

```python
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.application.controller import RunsController
```

with:

```python
from unlit.modules.runs.adapters.runstore_run_records import RunstoreRunRecords
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.application.controller import RunsController
```

Nothing else in `app.py` changes; `steps=WorkflowControllerSteps(workflow),` near line 777 stays as it is.

- [ ] **Step 6: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`
Expected: `21 passed`.

- [ ] **Step 7: Run the composition test that wires the class through `app.py`**

Run: `timeout 600 uv run pytest -q tests/acceptance/test_composition.py`
Expected: all pass, with no edit to that file. A red test here is a wiring mistake in step 5 to find, never a test to
change.

- [ ] **Step 8: Check that no old import is left and the lint and architecture gates hold**

Run:
```bash
git grep -n "unlit.bootstrap.workflow_controller_steps" -- unlit tests
git diff -M --cached --stat HEAD
git diff -M --stat
uv run ruff check
uv run xarch check --strict
```
Expected: `git grep` prints nothing (exit 1); the diff stat shows the file as a rename with 0 changes
(`unlit/{bootstrap => modules/runs/adapters}/workflow_controller_steps.py | 0`) and `app.py` with 2 changed lines;
`ruff check` prints `All checks passed!`; `xarch check --strict` reports no violation. The changed lines are about 192
(test) + 2 (`app.py`), under 300. Do not run the whole pytest suite here; the verify step runs it.

- [ ] **Step 9: Commit**

Use the `Plan-Hash` trailer the workflow gives for this card in place of `<plan-hash>`.

```bash
git add tests/modules/runs/adapters/test_workflow_controller_steps.py unlit/modules/runs/adapters/workflow_controller_steps.py unlit/bootstrap/app.py
git commit -m "refactor(runs): the workflow steps adapter lives in runs' adapters, its git steps tested

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
Plan-Hash: <plan-hash>"
```

---

## Self-review against the spec

- §1 goal and §3.1 the move: steps 4-5 (`git mv`, unchanged content, `app.py` import in isort order after
  `runstore_run_records`, before `application.controller`); the `git grep` and rename check in step 8.
- §3.2 / §4.1 the 21 rows: `run_git` 2 answer + 1 raising, `ref_exists` 2 + 2, `resolve_ref` 2 + 3, `ensure_worktree`
  1 + 3, `merge_tip` 1 + 4; every row compares `workflow.asked` to the one exact command, and every raising row the
  exact type, `str(...)` and the fields. `ensure_worktree`'s command is built without `fast_forward`, so its default
  `False` is pinned.
- §3.2 the `RepositoryBusyError`-is-a-`WorkflowStepError` trap: exact `type(...)` in `_raised`.
- §4 shape: `"""Unit: ..."""` docstring, private `_Answering` with `asked` and the four methods, parametrize tables
  per method with separate raising tables; no comments; imports only the adapter, `runs.domain.errors`,
  `runs.domain.steps` and `workflow.contract`; no process, git or filesystem. The test content was run against the
  class at its current place (import switched to `unlit.bootstrap.workflow_controller_steps` in a scratch copy):
  21 passed; ruff passes on that copy.
- §4.2: no existing test is edited; step 7 runs `tests/acceptance/test_composition.py`.
- §5 error paths: covered by the raising rows; an import left at the old place fails collection.
- §6 out of scope: nothing outside the three files of the File Structure changes; the other five methods are left to
  the next card.
- §7 size: about 192 test lines plus 2 changed import lines.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 8a7f94ed -->
