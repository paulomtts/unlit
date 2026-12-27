# 3.3 tests: the workflow steps adapter's suite, check and board steps Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the five untested methods of `WorkflowControllerSteps` (`verify_suite`, `check`, `refresh_repository`,
`set_card_status`, `workflow_digests`) a unit-test row for every `case` arm, so every arm of the adapter's ten `match`
statements has a row.

**Architecture:** Tests only. The file `tests/modules/runs/adapters/test_workflow_controller_steps.py` already holds a
private stub `_Answering` that records each command and answers a fixed `Result`; it gains five methods, and each new
test builds the adapter over it, calls one method and asserts one tuple `(answer or raised error, commands sent)`. The
adapter `unlit/modules/runs/adapters/workflow_controller_steps.py` is not changed.

**Tech Stack:** Python 3.13, pytest (parametrized tables), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/3-3-tests-the-workflow-e1036ade.md` (copied in full in the `## Spec` section below).

## Global Constraints

- Only one file changes: `tests/modules/runs/adapters/test_workflow_controller_steps.py`. No product code changes.
- No change to `unlit/modules/runs/adapters/workflow_controller_steps.py`; a mutation made to prove a test can fail is
  reverted before the commit (`git diff --exit-code -- unlit/` prints nothing).
- Unit tier: may import the runs module's `adapters/`, `application/ports/`, `domain/`, `kernel/`, any module's
  `contract/`; may not import fakes, `bootstrap/` or another module's controller. Nothing is added to `tests/fakes/`.
- The existing tests of the five git methods and their assertions are not edited; an existing assertion that turns red
  is a mistake to find, never a test to change.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`, `tests/recordings/`,
  `tests/fakes/` are not touched.
- Gates, green after each task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`. In the
  task steps, run only the one test file; the run's verify step runs the whole suite.
- Size: at most about 300 changed lines (`git diff -M --numstat`); stop and say so if it passes 300. Expect about 250 (126 after Task 1).
- Line length 140 (`ruff.toml`). Parametrize names as one comma-separated string, rows as a list (ruff `PT`).
- No temporary files are written by these tests.

## Review Focus

Inputs the spec implies but its tests T1-T11 do not exercise, most likely to bite first. Each has a test in the task
that owns it.

1. `verify_suite` called without a `stop` (the default `None`) and with an empty suite not allowed to be skipped: the
   command must carry `stop=None`, `commands=()` and `allow_no_verification=False` exactly as given, and `SuiteMissing`
   answers `missing` — Task 1, `test_verify_suite_without_a_stop_sends_none_and_the_empty_suite_as_given`.
2. `check` with a `CheckConfig` that has no `protected` (its default `[]`): the command must carry `()`, not `[]` —
   Task 1, `test_check_sends_the_commands_in_order_and_no_protected_paths_as_an_empty_tuple`.
3. `check` with a repeated, unsorted command list (`["ruff", "pytest", "ruff"]`): sent in the given order with the
   repeat kept, neither sorted nor deduplicated — Task 1, same test as line 2.
4. `workflow_digests` with no cap and no edits (`None`, `None`) and a workflow answering no workflows: the command
   carries `None` twice and the answer is `{}` — Task 2,
   `test_workflow_digests_with_no_cap_no_edits_and_no_workflows_answers_an_empty_mapping`.
5. `refresh_repository` when git could not start at all (`GitFailed(message, None)`, no exit code): still exactly
   `WorkflowStepError` with the message — Task 2, an extra row of
   `test_refresh_repository_raises_on_a_busy_repository_a_failed_git_or_a_refusal`.

---

## Spec

### 3.3 tests: the workflow steps adapter's suite, check and board steps: design

Card `e1036ade` (Plan-Key `bootstrap-untangle/steps-rows`, kind refactor). Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below; parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>`. Where the card and PLAN differ, the card is right.

#### 1. Goal

`unlit/modules/runs/adapters/workflow_controller_steps.py` (`WorkflowControllerSteps`) has nine methods. Card 3.2 wrote
the unit tests of the five git methods (`run_git`, `ref_exists`, `resolve_ref`, `ensure_worktree`, `merge_tip`) in
`tests/modules/runs/adapters/test_workflow_controller_steps.py`. This card adds the unit tests of the other five
methods (`verify_suite`, `check`, `refresh_repository`, `set_card_status`, `workflow_digests`) to the same file. After
this card, every `case` arm of every `match` in the adapter has a test row (BU `R-TESTS`, BU line 49).

No product code changes. Only one file changes: `tests/modules/runs/adapters/test_workflow_controller_steps.py`.

#### 2. Inherited constraints

- BU `R-TESTS` (line 49): every moved adapter has a unit test in `tests/modules/runs/adapters/` with a row for every
  variant of every `Result` it matches.
- BU D5 (lines 241-253): the test gives the adapter a small private class, written in the test file, that answers a
  `Result` of the provider's contract and keeps the commands it was sent. A unit test may import neither `bootstrap/`
  nor another module's controller. Nothing is added to `tests/fakes/`.
- BU 5.3 (lines 325-326): one case for every variant of every `Result` the adapter matches. The case asserts the port's
  answer, or the raised error with its fields, and the command sent.
- BU 8 (lines 426-444): nothing a user or program can observe changes; `architecture/unlit/unlit.yaml`,
  `tests/architecture/`, `ruff.toml`, `pyproject.toml` are touched by no task.
- PLAN "Rules that bind every task" (lines 66-79): new tests first; no behaviour change; an existing assertion that
  turns red is a mistake to find, never a test to change; no `#` comments; contract-only docstrings;
  `tests/recordings/` not touched; the three gates green on the card alone; a stop condition stops the task.
- `CLAUDE.md`: gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; at most about 300
  changed lines; temporary files only through `tempfile` or `tmp_path` (this card writes none).
- `uv run xarch where tests/modules/runs/adapters/test_workflow_controller_steps.py`: **unit tier**; may import the runs
  module's `adapters/`, `application/ports/` and `domain/`, `kernel/`, any module's `contract/`; may not import fakes;
  test code only from `tests/modules/runs/`. So the imports are: `unlit.modules.runs.adapters.workflow_controller_steps`,
  `unlit.modules.runs.domain.errors`, `unlit.modules.runs.domain.steps`, `unlit.modules.runs.contract` (`CheckConfig`),
  `unlit.modules.workflow.contract`, `unlit.kernel.stop` (`StopSignal`).

#### 3. Behavior the tests pin

The values below are the adapter's observable contract (adapter lines 138-189). Each row of section 4 proves one arm.

##### 3.1 `verify_suite(worktree, commands, allow_no_verification, stop=None) -> SuiteVerdict`

Sends exactly one `VerifySuite(worktree, commands, allow_no_verification, stop)`, every field as given, the same
`StopSignal` object included.

| Workflow answers | Adapter answers or raises |
|---|---|
| `SuiteVerified()` | `SuiteVerdict("verified")`, detail `""` |
| `SuiteMissing(detail)` | `SuiteVerdict("missing", detail)` |
| `SuiteFailed(detail)` | `SuiteVerdict("failed", detail)` |
| `SuiteStopped(detail)` | `SuiteVerdict("stopped", detail)` |
| `SuiteUnrunnable(message)` | raises exactly `WorkflowStepError(message)`, no other fields |
| `StepRefused(message)` | raises `ValueError(message)` |

##### 3.2 `check(worktree, checks: CheckConfig) -> CheckVerdict`

Sends exactly one `CheckWorktree(worktree, tuple(checks.commands), tuple(checks.protected))`. The commands and the
protected paths arrive as **tuples**, in the order given (the `CheckConfig` holds lists).

| Workflow answers | Adapter answers or raises |
|---|---|
| `WorktreeChecked(report)`, `report["clean"]` true | `CheckVerdict("clean", report)`, detail `""` |
| `WorktreeChecked(report)`, `report["clean"]` false | `CheckVerdict("findings", report)`, detail `""` |
| `CheckUnrunnable(message)` | `CheckVerdict("broken", None, message)`; never an error |
| `StepRefused(message)` | raises `ValueError(message)` |

The report used in the rows has the five keys the contract names: `clean`, `count`, `findings`, `detail`, `protected`.

##### 3.3 `refresh_repository(repo) -> bool`

Sends exactly one `RefreshRepository(repo)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `RepositoryRefreshed(True)` | `True` |
| `RepositoryRefreshed(False)` | `False` |
| `RepositoryBusy(where, message)` | raises `RepositoryBusyError` with `repo == where` and the message |
| `GitFailed(message, code)` | raises exactly `WorkflowStepError(message)` |
| `StepRefused(message)` | raises `ValueError(message)` |

##### 3.4 `set_card_status(repo, card_id, status) -> None`

Sends exactly one `SetCardStatus(repo, card_id, status)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `CardStatusSet(card_id, status)` | `None` |
| `BoardFailed(message)` (the one of `unlit.modules.workflow.contract`, single field) | raises `CardStatusError(message)`, no other fields |
| `StepRefused(message)` | raises `ValueError(message)` |

##### 3.5 `workflow_digests(max_fixes, task_edits) -> Mapping[str, str]`

Sends exactly one `DescribeWorkflows(max_fixes, task_edits)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `WorkflowsDescribed((WorkflowDescription(name, digest, phases), ...))` | `{name: digest, ...}` for every workflow |
| `TaskEditsRefused((DeclarationProblem(key, message), ...))` | raises `InvalidWorkflowError` with `problems` the `(key, message)` pairs as a tuple, in the order given; message each pair as `<key>: <message>` (`<message>` alone for key `""`) joined by `; ` |

`describe_workflows` has no `StepRefused` arm (its `Result` union has none: `WorkflowsDescribed | TaskEditsRefused`),
so `workflow_digests` has no refused row.

#### 4. Tests

All in `tests/modules/runs/adapters/test_workflow_controller_steps.py`, **unit tier**: each builds the adapter over the
private stub `_Answering`, calls one method, and checks what it translates; no port, no I/O, no fake (the BU D5 shape
and the `xarch where` litmus "handing an adapter a stub client and checking what it translates").

Each case asserts one tuple, in the shape the file already uses: `(answer, workflow.asked) == (expected, [CMD])`, or
`(_raised(excinfo), workflow.asked) == (error, [CMD])` where `_raised` gives `(type, str, vars)`. `vars` pins the
error's fields: `{}` for `ValueError`, `WorkflowStepError` and `CardStatusError`; `{"repo": "/repo"}` for
`RepositoryBusyError`; `{"problems": (...)}` for `InvalidWorkflowError`. `type(...)` equal to the expected class pins
"exactly `WorkflowStepError`", not a subclass.

| # | Test (parametrized rows) | Rows | Proves |
|---|---|---|---|
| T1 | `test_verify_suite_answers_the_verdict_and_sends_the_stop` | verified, missing, failed, stopped | 3.1 rows 1-4; the command carries the `StopSignal` the caller passed (dataclass equality of `VerifySuite` compares `stop` by identity, since `StopSignal` has no `__eq__`) and `allow_no_verification=True` |
| T2 | `test_verify_suite_raises_on_an_unrunnable_suite_or_a_refusal` | unrunnable → `(WorkflowStepError, msg, {})`, refused → `AS_REFUSED` | 3.1 rows 5-6 |
| T3 | `test_check_answers_clean_or_findings_with_the_workflows_report` | clean, findings | 3.2 rows 1-2; command fields are tuples (`type(asked[0].commands) is tuple` and the same for `protected`, plus equality with `CheckWorktree(WORKTREE, ("pytest", "ruff"), ("docs",))`) |
| T4 | `test_an_unrunnable_checker_is_the_verdict_broken_never_an_error` | single case | 3.2 row 3 |
| T5 | `test_a_refused_check_raises_value_error` | single case | 3.2 row 4 |
| T6 | `test_refresh_repository_answers_whether_origin_was_fetched` | `True`, `False` | 3.3 rows 1-2; `type(answer) is bool` |
| T7 | `test_refresh_repository_raises_on_a_busy_repository_a_failed_git_or_a_refusal` | `BUSY`→`AS_BUSY`, `FAILED`→`AS_FAILED`, `REFUSED`→`AS_REFUSED` | 3.3 rows 3-5 |
| T8 | `test_a_set_card_status_answers_nothing` | single case | 3.4 row 1 |
| T9 | `test_set_card_status_raises_on_a_failed_board_or_a_refusal` | board failed → `(CardStatusError, msg, {})`, refused | 3.4 rows 2-3 |
| T10 | `test_workflow_digests_answers_each_digest_by_workflow_name` | single case, two workflows | 3.5 row 1; `max_fixes` and `task_edits` sent as given (e.g. `2` and `{"steps": {}}`) |
| T11 | `test_a_refused_flow_raises_invalid_workflow_error_with_the_problems_in_order` | single case, two problems, one with key `""` | 3.5 row 2: `problems == (("gates[1]", "..."), ("", "..."))`, message `"gates[1]: ...; ..."` |

That is 20 rows over the 19 arms (`RepositoryRefreshed` gets two, one per value). With T1-T11 added, every `case` of the
adapter's nine `match` statements has a row; the planner's last task reads the adapter's `match` statements against
the file and names any arm with no row.

##### 4.1 Changes to the existing scaffolding (no existing test or assertion changes)

- `_Answering` gains `verify_suite`, `check_worktree`, `refresh_repository`, `set_card_status` and
  `describe_workflows`, each appending the command to `self.asked` and returning `self.result`, the same shape as its
  four existing methods.
- `_Result` widens to include the new `Result` variants; the annotation of `asked` widens to include the five new
  command types. These are type annotations only.
- The module docstring is extended to state the five methods' translations (section 3), contract only.
- New module constants for the new commands (for example `VERIFY`, `CHECK_WORKTREE`, `REFRESH`, `SET_STATUS`,
  `DESCRIBE`) in the style of `LOG`, `CHECK`, `ENSURE`, `MERGE`. `VERIFY` needs the stop: build one `StopSignal()` as a
  module constant `STOP` and use it both in the call and in `VERIFY`. The existing constants `REFUSED`, `FAILED`,
  `BUSY`, `AS_REFUSED`, `AS_FAILED`, `AS_BUSY` are reused, not copied. The existing name `CHECK` (a `CheckRef`) stays;
  the new one must not shadow it.

##### 4.2 Error paths and inputs a reviewer should check

1. A `WorktreeChecked` report whose `clean` is false must give `findings`, not `clean`: T3's two rows differ only in
   `clean` (and `count`), so a swapped branch fails one row.
2. `CheckUnrunnable` must not raise: T4 calls without `pytest.raises` and asserts the verdict.
3. `SuiteUnrunnable` and `GitFailed` must raise exactly `WorkflowStepError`, not `RepositoryBusyError`: the `type`
   in `_raised` is compared by equality.
4. `InvalidWorkflowError.problems` keeps the order given and is a tuple: T11 uses two problems not in alphabetical
   order of key and compares to a tuple.
5. `workflow_digests` with two workflows answers both names: a mapping built from only the first or last would fail.

#### 5. Size

About 140 added lines (card estimate), one file. Stop and say so if `git diff -M --numstat` passes 300 changed lines.

#### 6. Out of scope

- Any change to `unlit/modules/runs/adapters/workflow_controller_steps.py` or any other product code.
- The tests of the five git methods (`run_git`, `ref_exists`, `resolve_ref`, `ensure_worktree`, `merge_tip`): card 3.2,
  done; their tests are not edited.
- Integration tables of `workflow`'s `Result`s and the other adapters' unit tests of BU 5.3: sibling cards.
- `tests/fakes/`, `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `tests/recordings/`: not touched.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/runs/adapters/test_workflow_controller_steps.py` | Modify: lines 1-69 (module docstring, imports, `_Result`, constants, `_Answering`) are replaced in each task; new tests are appended at the end of the file. Lines 72-192 (`_raised` and the eleven existing tests) are not edited. | Unit tests of `WorkflowControllerSteps`: one row per `case` arm of every `match` |
| `unlit/modules/runs/adapters/workflow_controller_steps.py` | Read only (mutated briefly in a "prove it can fail" step, then reverted) | The adapter under test |

Facts the tasks rely on (read from the code at `ac5810be`):

- The adapter (`unlit/modules/runs/adapters/workflow_controller_steps.py:138-189`) builds `VerifySuite(worktree,
  commands, allow_no_verification, stop)`, `CheckWorktree(worktree, tuple(checks.commands), tuple(checks.protected))`,
  `RefreshRepository(repo)`, `SetCardStatus(repo, card_id, status)`, `DescribeWorkflows(max_fixes, task_edits)` and
  calls `self._workflow.verify_suite`, `.check_worktree`, `.refresh_repository`, `.set_card_status`,
  `.describe_workflows` with them.
- All commands and results are frozen dataclasses in `unlit.modules.workflow.contract`, equal by value. A dataclass
  `__eq__` compares field tuples, and `StopSignal` (`unlit/kernel/stop.py`) has no `__eq__`, so two `VerifySuite`s are
  equal only when they carry the same `StopSignal` object. A list is never equal to a tuple, so equality with a
  `CheckWorktree` built from tuples already fails if the adapter sent lists.
- `SuiteVerdict(kind, detail="")` and `CheckVerdict(kind, report=None, detail="")` live in
  `unlit.modules.runs.domain.steps`.
- `CheckConfig(commands=[...], max_fixes=2, protected=[])` is a frozen pydantic model exported by
  `unlit.modules.runs.contract`; `commands` needs at least one non-empty string.
- `WorkflowDescription(name, digest, agent_phases)`, `WorkflowsDescribed(workflows)`, `TaskEditsRefused(problems)`
  and `DeclarationProblem(key, message)` are exported by `unlit.modules.workflow.contract`.
- `WorkflowStepError(message)`, `CardStatusError(message)` have no fields (`vars(...) == {}`);
  `RepositoryBusyError(repo, message)` has `repo`; `InvalidWorkflowError(problems)` has `problems` (a tuple of
  `(key, message)` pairs) and the message `"; ".join(f"{key}: {message}" if key else message ...)`
  (`unlit/modules/runs/domain/errors.py:157-250`).
- `RepositoryBusyError` is a subclass of `WorkflowStepError`; `_raised` compares `type(excinfo.value)` by equality,
  so a row expecting `WorkflowStepError` fails if a `RepositoryBusyError` is raised.

---

### Task 1: `verify_suite` and `check` rows

**Files:**
- Modify: `tests/modules/runs/adapters/test_workflow_controller_steps.py:1-69` (replace), and append tests at the end
- Read only: `unlit/modules/runs/adapters/workflow_controller_steps.py:138-162`

**Interfaces:**
- Consumes (existing, unchanged, in the test file): `_raised(excinfo) -> tuple[type, str, dict[str, object]]`,
  constants `REPO`, `WORKTREE`, `INTEGRATION`, `REFUSED`, `FAILED`, `BUSY`, `AS_REFUSED`, `AS_FAILED`, `AS_BUSY`,
  `LOG`, `CHECK` (a `CheckRef`), `REV_PARSE`, `ENSURE`, `MERGE`.
- Produces (for Task 2): `_Answering.verify_suite(cmd: VerifySuite) -> _Result`,
  `_Answering.check_worktree(cmd: CheckWorktree) -> _Result`; module names `_Result`, `_Command` (type aliases),
  `STOP: StopSignal`, `VERIFY: VerifySuite`, `CHECKS: CheckConfig`, `CHECK_WORKTREE: CheckWorktree`,
  `CLEAN_REPORT: dict[str, object]`, `FINDINGS_REPORT: dict[str, object]`.

- [ ] **Step 1: Replace the scaffolding (lines 1-69) of the test file**

Lines 1-69 are everything above `def _raised(`. Replace them with exactly this block (the existing constants and the
four existing `_Answering` methods are kept as they were; `_Result` and the `asked` annotation are widened; two stub
methods and the new constants are added):

```python
"""Unit: `WorkflowControllerSteps` sends one `workflow` command per call, every field as given, and translates the
`Result`: `run_git` answers git's output untouched, `None` when git failed; `ref_exists` whether the ref resolves;
`resolve_ref` the stripped commit, `None` on git's exit 1; `ensure_worktree` nothing; `merge_tip` the conflict, whether
the tip was already merged and the unmerged files; `verify_suite` the suite's verdict with its detail, the caller's stop
sent along; `check` `clean` or `findings` by the report's `clean`, with the report, and `broken` with the message when a
checker could not run, its commands and protected paths sent as tuples in the order given. A refusal raises
`ValueError`, any other failed git or a suite that could not start exactly `WorkflowStepError`, a lock wait that ran
out `RepositoryBusyError` with the repository, and a merge in progress `UnfinishedMergeError` with the worktree, each
with the workflow's message."""
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.contract import CheckConfig
from unlit.modules.runs.domain.errors import RepositoryBusyError, UnfinishedMergeError, WorkflowStepError
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
from unlit.modules.workflow.contract import (
    CheckRef,
    CheckUnrunnable,
    CheckWorktree,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RepositoryBusy,
    RunGit,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteStopped,
    SuiteUnrunnable,
    SuiteVerified,
    TipMerged,
    VerifySuite,
    WorktreeChecked,
    WorktreeEnsured,
)

_Result = (
    GitRan | GitFailed | StepRefused | RefChecked | WorktreeEnsured | RepositoryBusy | TipMerged | MergeInProgress
    | SuiteVerified | SuiteMissing | SuiteFailed | SuiteStopped | SuiteUnrunnable | WorktreeChecked | CheckUnrunnable
)
_Command = RunGit | CheckRef | EnsureWorktree | MergeTip | VerifySuite | CheckWorktree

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

STOP = StopSignal()
VERIFY = VerifySuite(WORKTREE, ("pytest -q",), True, STOP)
CHECKS = CheckConfig(commands=["pytest", "ruff"], protected=["docs"])
CHECK_WORKTREE = CheckWorktree(WORKTREE, ("pytest", "ruff"), ("docs",))
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {}}
FINDINGS_REPORT = {"clean": False, "count": 1, "findings": [{"rule": "E501"}], "detail": "1 finding", "protected": {}}


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[_Command] = []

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

    def verify_suite(self, cmd: VerifySuite) -> _Result:
        self.asked.append(cmd)
        return self.result

    def check_worktree(self, cmd: CheckWorktree) -> _Result:
        self.asked.append(cmd)
        return self.result
```

Leave two blank lines between the end of `_Answering` and `def _raised(` (the file's existing spacing).

- [ ] **Step 2: Append the `verify_suite` and `check` tests at the end of the file**

Append exactly this after the last existing test
(`test_merge_tip_raises_on_a_merge_in_progress_a_refusal_a_failed_git_or_a_busy_repository`), with two blank lines
before it:

```python
@pytest.mark.parametrize("result, expected", [
    (SuiteVerified(), SuiteVerdict("verified")),
    (SuiteMissing("no suite: pass --verify"), SuiteVerdict("missing", "no suite: pass --verify")),
    (SuiteFailed("pytest -q exited 1"), SuiteVerdict("failed", "pytest -q exited 1")),
    (SuiteStopped("stop asked while waiting"), SuiteVerdict("stopped", "stop asked while waiting")),
])
def test_verify_suite_answers_the_verdict_and_sends_the_stop(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).verify_suite(WORKTREE, ("pytest -q",), True, STOP)

    assert (answer, workflow.asked) == (expected, [VERIFY])


@pytest.mark.parametrize("result, error", [
    (SuiteUnrunnable("pytest: not found"), (WorkflowStepError, "pytest: not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_verify_suite_raises_on_an_unrunnable_suite_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).verify_suite(WORKTREE, ("pytest -q",), True, STOP)

    assert (_raised(excinfo), workflow.asked) == (error, [VERIFY])


def test_verify_suite_without_a_stop_sends_none_and_the_empty_suite_as_given():
    workflow = _Answering(SuiteMissing("no suite: pass --verify"))

    answer = WorkflowControllerSteps(workflow).verify_suite(WORKTREE, (), False)

    assert (answer, workflow.asked) == (
        SuiteVerdict("missing", "no suite: pass --verify"),
        [VerifySuite(WORKTREE, (), False, None)],
    )


@pytest.mark.parametrize("report, kind", [
    (CLEAN_REPORT, "clean"),
    (FINDINGS_REPORT, "findings"),
])
def test_check_answers_clean_or_findings_with_the_workflows_report(report, kind):
    workflow = _Answering(WorktreeChecked(report))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    sent_types = [(type(sent.commands), type(sent.protected)) for sent in workflow.asked]
    assert (answer, workflow.asked, sent_types) == (CheckVerdict(kind, report), [CHECK_WORKTREE], [(tuple, tuple)])


def test_check_sends_the_commands_in_order_and_no_protected_paths_as_an_empty_tuple():
    workflow = _Answering(WorktreeChecked(CLEAN_REPORT))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CheckConfig(commands=["ruff", "pytest", "ruff"]))

    assert (answer, workflow.asked) == (
        CheckVerdict("clean", CLEAN_REPORT),
        [CheckWorktree(WORKTREE, ("ruff", "pytest", "ruff"), ())],
    )


def test_an_unrunnable_checker_is_the_verdict_broken_never_an_error():
    workflow = _Answering(CheckUnrunnable("ruff: not found"))

    answer = WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    assert (answer, workflow.asked) == (CheckVerdict("broken", None, "ruff: not found"), [CHECK_WORKTREE])


def test_a_refused_check_raises_value_error():
    workflow = _Answering(REFUSED)

    with pytest.raises(AS_REFUSED[0]) as excinfo:
        WorkflowControllerSteps(workflow).check(WORKTREE, CHECKS)

    assert (_raised(excinfo), workflow.asked) == (AS_REFUSED, [CHECK_WORKTREE])
```

- [ ] **Step 3: Run the file; the new rows pass against the existing adapter**

The adapter already exists, so these are characterization tests: they pass at once. Step 4 is the RED proof.

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`
Expected: `33 passed` (21 existing rows + 12 new: 4 + 2 + 1 + 2 + 1 + 1 + 1). A failure in an existing test means
Step 1 broke a kept constant or stub method: compare with `git diff` and restore it; never edit an existing test.

- [ ] **Step 4: Prove the rows can fail (RED), then revert the adapter**

Swap the `clean`/`findings` branch and drop the tuple conversion of `protected`, run, and revert:

```bash
sed -i 's/"clean" if report\["clean"\] else "findings"/"findings" if report["clean"] else "clean"/; s/tuple(checks.protected)/checks.protected/' unlit/modules/runs/adapters/workflow_controller_steps.py
timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py -k check
git checkout -- unlit/modules/runs/adapters/workflow_controller_steps.py
git diff --exit-code -- unlit/
```

Expected: the pytest run shows `5 failed` (both rows of `test_check_answers_clean_or_findings_with_the_workflows_report`,
`test_check_sends_the_commands_in_order_and_no_protected_paths_as_an_empty_tuple`,
`test_an_unrunnable_checker_is_the_verdict_broken_never_an_error` and `test_a_refused_check_raises_value_error`, all
because the sent `protected` is a list, the two report rows also because the verdict is swapped); `-k check` selects
exactly these five, no existing test has `check` in its name. After the checkout, `git diff --exit-code -- unlit/` prints nothing and exits 0. If it does not, run the checkout
again before going on.

- [ ] **Step 5: Run the file again and the two static gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py && uv run ruff check && uv run xarch check --strict`
Expected: `33 passed`; `All checks passed!` from ruff; `xarch check --strict` exits 0 with no violation. If ruff
reports `I001` (import order), run `uv run ruff check --fix tests/modules/runs/adapters/test_workflow_controller_steps.py`
and re-run; if it reports `E501`, wrap the long line inside its brackets.

- [ ] **Step 6: Check the size and that only the test file changed**

Run: `git status --short && git diff -M --numstat`
Expected: only `tests/modules/runs/adapters/test_workflow_controller_steps.py` changed (the untracked spec and plan
under `docs/superpowers/` may also show; leave them), with about 126 changed lines (119 added, 7 removed).

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/adapters/test_workflow_controller_steps.py
git commit -m "test(runs): the workflow steps adapter's verify_suite and check rows"
```

The commit message must end with the trailers this run asks for (the `Plan-Hash` trailer of the card branch and the
`Co-Authored-By` line), if the executing harness gives them.

---

### Task 2: `refresh_repository`, `set_card_status` and `workflow_digests` rows, and the arm check

**Files:**
- Modify: `tests/modules/runs/adapters/test_workflow_controller_steps.py`: the scaffolding block written in Task 1
  Step 1 (from the module docstring down to the end of `_Answering`) is replaced; tests are appended at the end
- Read only: `unlit/modules/runs/adapters/workflow_controller_steps.py:164-189`

**Interfaces:**
- Consumes (from Task 1 and the existing file): `_raised`, `_Answering` with `run_git`, `check_ref`,
  `ensure_worktree`, `merge_tip`, `verify_suite`, `check_worktree`; constants `REPO`, `REFUSED`, `FAILED`, `BUSY`,
  `AS_REFUSED`, `AS_FAILED`, `AS_BUSY`, `STOP`, `VERIFY`, `CHECKS`, `CHECK_WORKTREE`, `CLEAN_REPORT`,
  `FINDINGS_REPORT`.
- Produces: `_Answering.refresh_repository(cmd: RefreshRepository) -> _Result`,
  `_Answering.set_card_status(cmd: SetCardStatus) -> _Result`,
  `_Answering.describe_workflows(cmd: DescribeWorkflows) -> _Result`; constants `REFRESH: RefreshRepository`,
  `SET_STATUS: SetCardStatus`, `DESCRIBE: DescribeWorkflows`. Nothing later depends on them.

- [ ] **Step 1: Replace the scaffolding block written in Task 1 Step 1**

Replace everything above `def _raised(` with exactly this block (Task 1's block plus: a wider docstring, the imports
`CardStatusError`, `InvalidWorkflowError`, `BoardFailed`, `CardStatusSet`, `DeclarationProblem`, `DescribeWorkflows`,
`RefreshRepository`, `RepositoryRefreshed`, `SetCardStatus`, `TaskEditsRefused`, `WorkflowDescription`,
`WorkflowsDescribed`; five more `_Result` variants; three more `_Command` types; three constants; three stub methods):

```python
"""Unit: `WorkflowControllerSteps` sends one `workflow` command per call, every field as given, and translates the
`Result`: `run_git` answers git's output untouched, `None` when git failed; `ref_exists` whether the ref resolves;
`resolve_ref` the stripped commit, `None` on git's exit 1; `ensure_worktree` nothing; `merge_tip` the conflict, whether
the tip was already merged and the unmerged files; `verify_suite` the suite's verdict with its detail, the caller's stop
sent along; `check` `clean` or `findings` by the report's `clean`, with the report, and `broken` with the message when a
checker could not run, its commands and protected paths sent as tuples in the order given; `refresh_repository` whether
`origin` was fetched; `set_card_status` nothing; `workflow_digests` each workflow's digest by its name. A refusal raises
`ValueError`, any other failed git or a suite that could not start exactly `WorkflowStepError`, a lock wait that ran
out `RepositoryBusyError` with the repository, a merge in progress `UnfinishedMergeError` with the worktree and a failed
board `CardStatusError`, each with the workflow's message; a refused flow raises `InvalidWorkflowError` with its
problems in the order given."""
from pathlib import Path

import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.adapters.workflow_controller_steps import WorkflowControllerSteps
from unlit.modules.runs.contract import CheckConfig
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    InvalidWorkflowError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckRef,
    CheckUnrunnable,
    CheckWorktree,
    DeclarationProblem,
    DescribeWorkflows,
    EnsureWorktree,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    RefChecked,
    RefreshRepository,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    SetCardStatus,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteStopped,
    SuiteUnrunnable,
    SuiteVerified,
    TaskEditsRefused,
    TipMerged,
    VerifySuite,
    WorkflowDescription,
    WorkflowsDescribed,
    WorktreeChecked,
    WorktreeEnsured,
)

_Result = (
    GitRan | GitFailed | StepRefused | RefChecked | WorktreeEnsured | RepositoryBusy | TipMerged | MergeInProgress
    | SuiteVerified | SuiteMissing | SuiteFailed | SuiteStopped | SuiteUnrunnable | WorktreeChecked | CheckUnrunnable
    | RepositoryRefreshed | CardStatusSet | BoardFailed | WorkflowsDescribed | TaskEditsRefused
)
_Command = (
    RunGit | CheckRef | EnsureWorktree | MergeTip | VerifySuite | CheckWorktree | RefreshRepository | SetCardStatus
    | DescribeWorkflows
)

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

STOP = StopSignal()
VERIFY = VerifySuite(WORKTREE, ("pytest -q",), True, STOP)
CHECKS = CheckConfig(commands=["pytest", "ruff"], protected=["docs"])
CHECK_WORKTREE = CheckWorktree(WORKTREE, ("pytest", "ruff"), ("docs",))
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {}}
FINDINGS_REPORT = {"clean": False, "count": 1, "findings": [{"rule": "E501"}], "detail": "1 finding", "protected": {}}

REFRESH = RefreshRepository(REPO)
SET_STATUS = SetCardStatus(REPO, "card-1", "done")
DESCRIBE = DescribeWorkflows(2, {"steps": {}})


class _Answering:
    def __init__(self, result: _Result) -> None:
        self.result = result
        self.asked: list[_Command] = []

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

    def verify_suite(self, cmd: VerifySuite) -> _Result:
        self.asked.append(cmd)
        return self.result

    def check_worktree(self, cmd: CheckWorktree) -> _Result:
        self.asked.append(cmd)
        return self.result

    def refresh_repository(self, cmd: RefreshRepository) -> _Result:
        self.asked.append(cmd)
        return self.result

    def set_card_status(self, cmd: SetCardStatus) -> _Result:
        self.asked.append(cmd)
        return self.result

    def describe_workflows(self, cmd: DescribeWorkflows) -> _Result:
        self.asked.append(cmd)
        return self.result
```

Keep two blank lines between the end of `_Answering` and `def _raised(`.

- [ ] **Step 2: Append the `refresh_repository`, `set_card_status` and `workflow_digests` tests at the end of the file**

Append exactly this after `test_a_refused_check_raises_value_error` (the last test of Task 1), with two blank lines
before it:

```python
@pytest.mark.parametrize("result, expected", [
    (RepositoryRefreshed(True), True),
    (RepositoryRefreshed(False), False),
])
def test_refresh_repository_answers_whether_origin_was_fetched(result, expected):
    workflow = _Answering(result)

    answer = WorkflowControllerSteps(workflow).refresh_repository(REPO)

    assert (answer, type(answer), workflow.asked) == (expected, bool, [REFRESH])


@pytest.mark.parametrize("result, error", [
    (BUSY, AS_BUSY),
    (FAILED, AS_FAILED),
    (GitFailed("git not found", None), (WorkflowStepError, "git not found", {})),
    (REFUSED, AS_REFUSED),
])
def test_refresh_repository_raises_on_a_busy_repository_a_failed_git_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).refresh_repository(REPO)

    assert (_raised(excinfo), workflow.asked) == (error, [REFRESH])


def test_a_set_card_status_answers_nothing():
    workflow = _Answering(CardStatusSet("card-1", "done"))

    answer = WorkflowControllerSteps(workflow).set_card_status(REPO, "card-1", "done")

    assert (answer, workflow.asked) == (None, [SET_STATUS])


@pytest.mark.parametrize("result, error", [
    (BoardFailed("board is locked"), (CardStatusError, "board is locked", {})),
    (REFUSED, AS_REFUSED),
])
def test_set_card_status_raises_on_a_failed_board_or_a_refusal(result, error):
    workflow = _Answering(result)

    with pytest.raises(error[0]) as excinfo:
        WorkflowControllerSteps(workflow).set_card_status(REPO, "card-1", "done")

    assert (_raised(excinfo), workflow.asked) == (error, [SET_STATUS])


def test_workflow_digests_answers_each_digest_by_workflow_name():
    workflow = _Answering(WorkflowsDescribed((
        WorkflowDescription("task", "digest-task", ("plan", "implement")),
        WorkflowDescription("integrate", "digest-integrate", ()),
    )))

    answer = WorkflowControllerSteps(workflow).workflow_digests(2, {"steps": {}})

    assert (answer, workflow.asked) == ({"task": "digest-task", "integrate": "digest-integrate"}, [DESCRIBE])


def test_workflow_digests_with_no_cap_no_edits_and_no_workflows_answers_an_empty_mapping():
    workflow = _Answering(WorkflowsDescribed(()))

    answer = WorkflowControllerSteps(workflow).workflow_digests(None, None)

    assert (answer, workflow.asked) == ({}, [DescribeWorkflows(None, None)])


def test_a_refused_flow_raises_invalid_workflow_error_with_the_problems_in_order():
    workflow = _Answering(TaskEditsRefused((
        DeclarationProblem("gates[1]", "is empty"),
        DeclarationProblem("", "the flow has no task"),
    )))

    with pytest.raises(InvalidWorkflowError) as excinfo:
        WorkflowControllerSteps(workflow).workflow_digests(2, {"steps": {}})

    problems = (("gates[1]", "is empty"), ("", "the flow has no task"))
    expected = (InvalidWorkflowError, "gates[1]: is empty; the flow has no task", {"problems": problems})
    assert (_raised(excinfo), workflow.asked) == (expected, [DESCRIBE])
```

- [ ] **Step 3: Run the file; the new rows pass against the existing adapter**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py`
Expected: `45 passed` (33 after Task 1 + 12 new: 2 + 4 + 1 + 2 + 1 + 1 + 1). A failure in a Task 1 or older test
means Step 1 dropped or changed a kept line: compare with `git diff HEAD` and restore it.

- [ ] **Step 4: Prove the rows can fail (RED), then revert the adapter**

Make `refresh_repository` always answer `True` and reverse the problems' order, run, and revert:

```bash
sed -i 's/                return fetched/                return True/; s/for each in problems\]/for each in reversed(problems)]/' unlit/modules/runs/adapters/workflow_controller_steps.py
timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py -k "refresh or refused_flow"
git checkout -- unlit/modules/runs/adapters/workflow_controller_steps.py
git diff --exit-code -- unlit/
```

Expected: the pytest run shows `2 failed` (the `False` row of `test_refresh_repository_answers_whether_origin_was_fetched`
and `test_a_refused_flow_raises_invalid_workflow_error_with_the_problems_in_order`) and `5 passed`. After the checkout,
`git diff --exit-code -- unlit/` prints nothing and exits 0. If it does not, run the checkout again before going on.

- [ ] **Step 5: Check every `case` arm of the adapter has a row**

Run: `grep -n "^            case " unlit/modules/runs/adapters/workflow_controller_steps.py | wc -l`
Expected: `37`. Then confirm each arm below against the file (all 37 must be covered; if the grep count is not 37,
the adapter changed since `ac5810be`: stop and report it, do not edit the adapter):

| Method (`match` at line) | Arm | Row (test, row) |
|---|---|---|
| `run_git` (86) | `GitRan` | `test_run_git_answers_the_output_untouched_or_none_when_git_failed` row 1 |
| | `GitFailed` | same test, row 2 |
| | `StepRefused` | `test_a_refused_run_git_raises_value_error` |
| `ref_exists` (95) | `RefChecked` | `test_ref_exists_answers_whether_the_ref_resolves` (2 rows) |
| | `GitFailed` | `test_ref_exists_raises_on_a_failed_git_or_a_refusal` row 1 |
| | `StepRefused` | same test, row 2 |
| `resolve_ref` (104) | `GitRan` | `test_resolve_ref_answers_the_stripped_commit_or_none_on_exit_1` row 1 |
| | `GitFailed(_, 1)` | same test, row 2 |
| | `GitFailed` (other) | `test_resolve_ref_raises_on_any_other_failed_git_or_a_refusal` rows 1-2 |
| | `StepRefused` | same test, row 3 |
| `ensure_worktree` (115) | `WorktreeEnsured` | `test_an_ensured_worktree_answers_nothing` |
| | `StepRefused`, `GitFailed`, `RepositoryBusy` | `test_ensure_worktree_raises_on_a_refusal_a_failed_git_or_a_busy_repository` rows 1-3 |
| `merge_tip` (126) | `TipMerged` | `test_a_merged_tip_answers_the_conflict_the_already_merged_flag_and_the_files` |
| | `MergeInProgress`, `StepRefused`, `GitFailed`, `RepositoryBusy` | `test_merge_tip_raises_on_a_merge_in_progress_a_refusal_a_failed_git_or_a_busy_repository` rows 1-4 |
| `verify_suite` (141) | `SuiteVerified`, `SuiteMissing`, `SuiteFailed`, `SuiteStopped` | `test_verify_suite_answers_the_verdict_and_sends_the_stop` rows 1-4 |
| | `SuiteUnrunnable`, `StepRefused` | `test_verify_suite_raises_on_an_unrunnable_suite_or_a_refusal` rows 1-2 |
| `check` (156) | `WorktreeChecked` | `test_check_answers_clean_or_findings_with_the_workflows_report` (clean, findings) |
| | `CheckUnrunnable` | `test_an_unrunnable_checker_is_the_verdict_broken_never_an_error` |
| | `StepRefused` | `test_a_refused_check_raises_value_error` |
| `refresh_repository` (165) | `RepositoryRefreshed` | `test_refresh_repository_answers_whether_origin_was_fetched` (True, False) |
| | `RepositoryBusy`, `GitFailed`, `StepRefused` | `test_refresh_repository_raises_on_a_busy_repository_a_failed_git_or_a_refusal` rows 1, 2-3, 4 |
| `set_card_status` (176) | `CardStatusSet` | `test_a_set_card_status_answers_nothing` |
| | `BoardFailed`, `StepRefused` | `test_set_card_status_raises_on_a_failed_board_or_a_refusal` rows 1-2 |
| `workflow_digests` (185) | `WorkflowsDescribed` | `test_workflow_digests_answers_each_digest_by_workflow_name` |
| | `TaskEditsRefused` | `test_a_refused_flow_raises_invalid_workflow_error_with_the_problems_in_order` |

Arm count: 3 + 3 + 4 + 4 + 5 + 6 + 3 + 4 + 3 + 2 = 37. No arm is without a row. (The spec says "nine `match`
statements"; the adapter has ten methods with one `match` each. All ten are covered.)

- [ ] **Step 6: Run the file again and the two static gates**

Run: `timeout 300 uv run pytest -q tests/modules/runs/adapters/test_workflow_controller_steps.py && uv run ruff check && uv run xarch check --strict`
Expected: `45 passed`; `All checks passed!` from ruff; `xarch check --strict` exits 0. On `I001`, run
`uv run ruff check --fix tests/modules/runs/adapters/test_workflow_controller_steps.py` and re-run.

- [ ] **Step 7: Check the size and that only the test file changed**

Run: `git status --short && git diff -M --numstat ac5810be -- tests unlit`
Expected: only `tests/modules/runs/adapters/test_workflow_controller_steps.py` changed against `ac5810be`, about 250
changed lines in total for the card (239 added, 8 removed; under 300). If the total passes 300, stop and report it.

- [ ] **Step 8: Commit**

```bash
git add tests/modules/runs/adapters/test_workflow_controller_steps.py
git commit -m "test(runs): the workflow steps adapter's refresh, card status and workflow digest rows"
```

The commit message must end with the trailers this run asks for (the `Plan-Hash` trailer of the card branch and the
`Co-Authored-By` line), if the executing harness gives them.

---

## Self-review against the spec

1. **Spec coverage.** Section 3.1 → Task 1 T1 (4 rows), T2 (2 rows); 3.2 → T3 (2 rows, tuple types checked), T4, T5;
   3.3 → Task 2 T6 (2 rows, `type(answer) is bool`), T7 (`BUSY`, `FAILED`, `REFUSED`, plus a `GitFailed(..., None)`
   row); 3.4 → T8, T9; 3.5 → T10 (two workflows, `2` and `{"steps": {}}` sent), T11 (two problems, key `""` second,
   tuple compared, message `"gates[1]: is empty; the flow has no task"`). Section 4.1: `_Answering` gains the five
   methods; `_Result` and `asked` widened (as the alias `_Command`); docstring extended, contract only; constants
   `STOP`, `VERIFY`, `CHECK_WORKTREE`, `REFRESH`, `SET_STATUS`, `DESCRIBE` added, existing `REFUSED`, `FAILED`,
   `BUSY`, `AS_*` reused, `CHECK` kept unshadowed. Section 4.2: (1) T3's rows differ in `clean`; (2) T4 has no
   `pytest.raises`; (3) `type` compared by equality in `_raised`; (4) T11 order and tuple; (5) T10 two names. The
   last-task arm check is Task 2 Step 5. Section 5 size: Task 1 Step 6, Task 2 Step 7. Section 6: no other file
   touched, adapter reverted after each mutation step.
2. **Placeholder scan.** No "TBD", "similar to", or prose-only code steps; both scaffolding blocks are given in full.
3. **Type consistency.** `_Answering` method names match the adapter's `_Workflow` protocol (`verify_suite`,
   `check_worktree`, `refresh_repository`, `set_card_status`, `describe_workflows`); constants used in Task 2's tests
   (`REFRESH`, `SET_STATUS`, `DESCRIBE`, `BUSY`, `FAILED`, `REFUSED`, `AS_*`) are defined in its Step 1 block; the
   card id `"card-1"` and status `"done"` match between `SET_STATUS` and the calls; `DESCRIBE` is
   `DescribeWorkflows(2, {"steps": {}})`, matching the calls `workflow_digests(2, {"steps": {}})`.
4. **Review Focus.** Five lines, each with a test: lines 1 → Task 1 `test_verify_suite_without_a_stop_sends_none_and_the_empty_suite_as_given`;
   2-3 → Task 1 `test_check_sends_the_commands_in_order_and_no_protected_paths_as_an_empty_tuple`; 4 → Task 2
   `test_workflow_digests_with_no_cap_no_edits_and_no_workflows_answers_an_empty_mapping`; 5 → Task 2 the
   `GitFailed("git not found", None)` row.
<!-- task-pipeline: validated -->
<!-- task-pipeline: card-text 2cee1b3f -->
