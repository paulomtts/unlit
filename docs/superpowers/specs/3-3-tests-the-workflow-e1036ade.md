# 3.3 tests: the workflow steps adapter's suite, check and board steps: design

Card `e1036ade` (Plan-Key `bootstrap-untangle/steps-rows`, kind refactor). Parent spec:
`docs/superpowers/specs/2026-12-27-bootstrap-untangle-design.md`, called **BU** below; parent plan:
`docs/superpowers/plans/2026-12-27-bootstrap-untangle.md`, called **PLAN**. Neither is in this checkout's tree: read
them with `git show docs/bootstrap-untangle-spec:<path>`. Where the card and PLAN differ, the card is right.

## 1. Goal

`unlit/modules/runs/adapters/workflow_controller_steps.py` (`WorkflowControllerSteps`) has nine methods. Card 3.2 wrote
the unit tests of the five git methods (`run_git`, `ref_exists`, `resolve_ref`, `ensure_worktree`, `merge_tip`) in
`tests/modules/runs/adapters/test_workflow_controller_steps.py`. This card adds the unit tests of the other five
methods (`verify_suite`, `check`, `refresh_repository`, `set_card_status`, `workflow_digests`) to the same file. After
this card, every `case` arm of every `match` in the adapter has a test row (BU `R-TESTS`, BU line 49).

No product code changes. Only one file changes: `tests/modules/runs/adapters/test_workflow_controller_steps.py`.

## 2. Inherited constraints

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

## 3. Behavior the tests pin

The values below are the adapter's observable contract (adapter lines 138-189). Each row of section 4 proves one arm.

### 3.1 `verify_suite(worktree, commands, allow_no_verification, stop=None) -> SuiteVerdict`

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

### 3.2 `check(worktree, checks: CheckConfig) -> CheckVerdict`

Sends exactly one `CheckWorktree(worktree, tuple(checks.commands), tuple(checks.protected))`. The commands and the
protected paths arrive as **tuples**, in the order given (the `CheckConfig` holds lists).

| Workflow answers | Adapter answers or raises |
|---|---|
| `WorktreeChecked(report)`, `report["clean"]` true | `CheckVerdict("clean", report)`, detail `""` |
| `WorktreeChecked(report)`, `report["clean"]` false | `CheckVerdict("findings", report)`, detail `""` |
| `CheckUnrunnable(message)` | `CheckVerdict("broken", None, message)`; never an error |
| `StepRefused(message)` | raises `ValueError(message)` |

The report used in the rows has the five keys the contract names: `clean`, `count`, `findings`, `detail`, `protected`.

### 3.3 `refresh_repository(repo) -> bool`

Sends exactly one `RefreshRepository(repo)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `RepositoryRefreshed(True)` | `True` |
| `RepositoryRefreshed(False)` | `False` |
| `RepositoryBusy(where, message)` | raises `RepositoryBusyError` with `repo == where` and the message |
| `GitFailed(message, code)` | raises exactly `WorkflowStepError(message)` |
| `StepRefused(message)` | raises `ValueError(message)` |

### 3.4 `set_card_status(repo, card_id, status) -> None`

Sends exactly one `SetCardStatus(repo, card_id, status)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `CardStatusSet(card_id, status)` | `None` |
| `BoardFailed(message)` (the one of `unlit.modules.workflow.contract`, single field) | raises `CardStatusError(message)`, no other fields |
| `StepRefused(message)` | raises `ValueError(message)` |

### 3.5 `workflow_digests(max_fixes, task_edits) -> Mapping[str, str]`

Sends exactly one `DescribeWorkflows(max_fixes, task_edits)`.

| Workflow answers | Adapter answers or raises |
|---|---|
| `WorkflowsDescribed((WorkflowDescription(name, digest, phases), ...))` | `{name: digest, ...}` for every workflow |
| `TaskEditsRefused((DeclarationProblem(key, message), ...))` | raises `InvalidWorkflowError` with `problems` the `(key, message)` pairs as a tuple, in the order given; message each pair as `<key>: <message>` (`<message>` alone for key `""`) joined by `; ` |

`describe_workflows` has no `StepRefused` arm (its `Result` union has none: `WorkflowsDescribed | TaskEditsRefused`),
so `workflow_digests` has no refused row.

## 4. Tests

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

### 4.1 Changes to the existing scaffolding (no existing test or assertion changes)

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

### 4.2 Error paths and inputs a reviewer should check

1. A `WorktreeChecked` report whose `clean` is false must give `findings`, not `clean`: T3's two rows differ only in
   `clean` (and `count`), so a swapped branch fails one row.
2. `CheckUnrunnable` must not raise: T4 calls without `pytest.raises` and asserts the verdict.
3. `SuiteUnrunnable` and `GitFailed` must raise exactly `WorkflowStepError`, not `RepositoryBusyError`: the `type`
   in `_raised` is compared by equality.
4. `InvalidWorkflowError.problems` keeps the order given and is a tuple: T11 uses two problems not in alphabetical
   order of key and compares to a tuple.
5. `workflow_digests` with two workflows answers both names: a mapping built from only the first or last would fail.

## 5. Size

About 140 added lines (card estimate), one file. Stop and say so if `git diff -M --numstat` passes 300 changed lines.

## 6. Out of scope

- Any change to `unlit/modules/runs/adapters/workflow_controller_steps.py` or any other product code.
- The tests of the five git methods (`run_git`, `ref_exists`, `resolve_ref`, `ensure_worktree`, `merge_tip`): card 3.2,
  done; their tests are not edited.
- Integration tables of `workflow`'s `Result`s and the other adapters' unit tests of BU 5.3: sibling cards.
- `tests/fakes/`, `architecture/unlit/unlit.yaml`, `tests/architecture/`, `ruff.toml`, `pyproject.toml`,
  `tests/recordings/`: not touched.
