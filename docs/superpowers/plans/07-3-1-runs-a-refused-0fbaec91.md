# 07.3.1 A refused declaration refuses the run before it starts — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `RunFlagsService.settle` checks a profile's flow (`task_edits`) through a new `WorkflowSteps.workflow_digests` port method and refuses a flow the workflow refuses as `InvalidProfileError` at `<root>/unlit.toml`, before the isolation probe and before any git.

**Architecture:** A new domain error `InvalidWorkflowError` carries the workflow's `(key, message)` problems. The `WorkflowSteps` port gains `workflow_digests`; the `bootstrap/` adapter `WorkflowControllerSteps` answers it from the workflow controller's `DescribeWorkflows`, and the test fake answers it from a script. `settle` calls it only when the settings carry `task_edits`, and maps its refusal onto `InvalidProfileError` with every key under `workflow.task`.

**Tech Stack:** Python 3.13, pytest, ruff, xarch; `uv run` for everything.

**Spec:** `docs/superpowers/specs/07-3-1-runs-a-refused-0fbaec91.md` (prepended below, verbatim, under "The spec").

## Global Constraints

- Gates, every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green.
- Before any test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted).
- Docstrings state the contract only (what a caller can rely on); no history, no implementation, no comparison with `am`.
- No new file anywhere; nothing new in `unlit/bootstrap/` beyond the one method `WorkflowControllerSteps.workflow_digests` and the one argument `workflows=steps`.
- No declaration, no difference: with `task_edits` `None`, `settle` never calls `workflow_digests` and answers exactly what it answers today.
- The prefix `"workflow.task"` appears once in the service code, as a single expression.
- Never edit `tests/scenario/`, any bundle under `unlit/modules/workflow/adapters/bundles/`, `docs/project/engine-deviations.md`, this repository's `unlit.toml`, or the `digests`/`task_digest` closures, `MilestoneEngineService` or `TaskResumeService` in `unlit/bootstrap/app.py`.
- No `unlit run` / `unlit resume` against the real board.
- Never loosen the xarch profile, a guard, a gate or an existing test. No existing assertion changes; any other red test is a stop.
- The bundled digests with `(None, None)`: `task` = `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` = `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (checked against the current code while writing this plan).

## Review Focus

1. A problem with the key `""` is shown as `workflow.task`, never `workflow.task.` — pinned in Task 4 (`test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git`, second problem).
2. A dry run with a refused flow is refused the same way, nothing probed, no git — pinned by the `dry_run` parametrization of that same Task 4 test.
3. A profile with a checker but no flow makes no `workflow_digests` call — pinned in Task 4 (`test_a_profile_with_no_edits_asks_the_workflow_nothing`, `checker` row).
4. The problems' order survives both translations — fake → service (Task 4, two problems in order) and controller → adapter (Task 3, the real controller's refusal kept as given; Task 1 pins the error keeps order).
5. A refusal earlier in `settle` (flag, locate, profile) still wins and the workflow is never asked — the existing tests in `test_run_flags_service.py` build the service with `workflows=` through `Rig.flags()`; the fake raises `LookupError` on an unscripted `workflow_digests`, so a call would turn them red. Task 4 adds one explicit row: a profile refusal with the workflow scripted to fail loudly (`test_a_profile_refusal_asks_the_workflow_nothing`).

## The spec

## 07.3.1 runs: a refused declaration refuses the run before it starts

Card `0fbaec91`, subtask of story S3 (`2f457abf`). Implements the first half of Task 9 of the M07 plan
(`m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`, lines 630-706): the error, the port
method, the fake, the adapter method and `settle`. The other half (the engine and the task resume on the port, 06's
closures deleted) is card 07.3.2.

Sources, cited below as:

- **first spec**: `m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`;
- **first plan**: `m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`;
- **revised spec**: `2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`;
- **revised plan**: `2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`.

The revised plan says this card stands (revised plan, lines 525-528): `settle` prefixes a problem's key with
`workflow.task`; card 07.3.6 later makes the prefix follow the flow's name (revised plan, line 545). The edits
document is now the revised design's **flow** (`steps`, `remove`, `verify`, `step` tables), not the first design's
`remove`/`add`; nothing in this card reads it, it only carries it.

### 1. What exists, read in the code

- `DescribeWorkflows(max_fixes: int | None = None, task_edits: Mapping[str, object] | None = None)`
  (`unlit/modules/workflow/contract/commands.py:146`), answered by `WorkflowController.describe_workflows`
  (`unlit/modules/workflow/application/controller.py:103`) with `WorkflowsDescribed(workflows)` (each a
  `WorkflowDescription` with `.name` and `.digest`) or `TaskEditsRefused(problems)` (each a `DeclarationProblem` with
  `.key` and `.message`, `unlit/modules/workflow/domain/declaration.py:32`). All exported from
  `unlit.modules.workflow.contract`.
- `RecordedSettings.check: CheckConfig | None` and `RecordedSettings.task_edits: dict[str, Any] | None`
  (`unlit/modules/runs/domain/settings.py:96-99`); `ProfileValues.check` and `ProfileValues.task_edits` (lines 39-40).
  `CheckConfig.max_fixes` is 1 to 5 (`unlit/modules/runs/domain/models.py:128`). This is 06's cap **[06]**: the landed
  name is `check` / `CheckConfig.max_fixes`.
- `InvalidProfileError(path, problems)` (`unlit/modules/runs/domain/errors.py:141`), already mapped by the CLI to the
  `SettleRefused("InvalidProfileError", …)` envelope.
- `RunFlagsService` (`unlit/modules/runs/application/services/run_flags_service.py`), built in two places only:
  `unlit/bootstrap/app.py:731-734` and `tests/modules/runs/application/services/story_rig.py:245-249` (`Rig.flags()`).
- `WorkflowControllerSteps` (`unlit/bootstrap/workflow_controller_steps.py`), built once in `_runs`
  (`unlit/bootstrap/app.py:665`, `steps = WorkflowControllerSteps(workflow)`).

Where the plan's text and this code differ, the code wins (card rules); no difference matters to this card.

### 2. Observable behavior

#### 2.1 `InvalidWorkflowError`

A new error in `unlit/modules/runs/domain/errors.py` (first plan, Task 9, "Produces", lines 647-649; first spec 9.2,
line 349):

- `class InvalidWorkflowError(RuntimeError)`, constructed as `InvalidWorkflowError(problems)` with
  `problems: Sequence[tuple[str, str]]`.
- `.problems` is a `tuple` of the pairs in the order given.
- `str(error)` is each pair rendered `"<key>: <message>"`, or `"<message>"` alone when the key is `""`, joined by
  `"; "`. Example: `[("steps[0]", "names no step"), ("", "phase 'x': bad")]` →
  `"steps[0]: names no step; phase 'x': bad"`.
- Docstring: the contract above, nothing else.

#### 2.2 The port method `WorkflowSteps.workflow_digests`

Added to the `WorkflowSteps` protocol (`unlit/modules/runs/application/ports/workflow_steps.py`), signature and
docstring from the first spec 9.2 (lines 342-348):

```python
def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
    """The digest of every workflow a run with these settings walks, by name: `task`, `integrate`, and `repair`
    when `max_fixes` is not `None`. Raises `InvalidWorkflowError`, carrying the `(key, message)` problems in order,
    when `task_edits` is refused."""
```

The protocol's class docstring today says every method but `run_git` raises `ValueError` for a refused input and
`WorkflowStepError` for a failed step. That sentence must be reworded so it stays true: `workflow_digests` is excepted
from both (it runs no step); its refusal is `InvalidWorkflowError` only. The method's docstring is the one above;
`InvalidWorkflowError` is imported into the port module from `unlit.modules.runs.domain.errors`, `Mapping` from
`collections.abc`.

#### 2.3 The fake

`tests/fakes/fake_workflow_steps.py`, `FakeWorkflowSteps` (first plan, Task 9, lines 652-653):

- The constructor gains the keyword `digests: Mapping[str, str] | Exception | None = None`, kept as `self.digests`.
- `workflow_digests(max_fixes, task_edits)` first appends `("workflow_digests", max_fixes, task_edits)` to `journal`,
  then answers `digests` (raising it when it is an exception). With `digests` left `None`, the call raises
  `LookupError("no digests scripted")`, the fake's convention for an unscripted answer (a bug of the test, never a
  refusal), after the call is journalled.
- The class docstring's list of each method's answer gains this one.

#### 2.4 The adapter method

`WorkflowControllerSteps.workflow_digests` in `unlit/bootstrap/workflow_controller_steps.py`: a method on the existing
class; no new file, no new class (card; revised plan, Global Constraints; first spec 9.3, lines 366-373).

- Sends `DescribeWorkflows(max_fixes, task_edits)` to the workflow controller.
- `WorkflowsDescribed(workflows)` → `{each.name: each.digest for each in workflows}`, in the controller's order.
- `TaskEditsRefused(problems)` → raises `InvalidWorkflowError([(p.key, p.message) for p in problems])`, the order kept.
- The module's private `_Workflow` protocol gains `describe_workflows(self, cmd: DescribeWorkflows) ->
  DescribeWorkflowsResult`. The class docstring gains the method's behavior.
- With `(None, None)` over the real wiring it answers exactly
  `{"task": "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62",
  "integrate": "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"}` (revised spec section 11; first
  plan Global Constraints).

#### 2.5 `RunFlagsService.settle`

(First spec 6.2, the `unlit run` row, line 246; first spec 9.2, lines 351-353; first plan Task 9 "Changes",
lines 654-658.)

- `RunFlagsService.__init__` gains the keyword-only argument `workflows: WorkflowSteps`, stored; construction still
  does nothing.
- In `settle`, directly after `self._settings.resolve(...)` and before the isolation probe and the base branch,
  **only when `resolved.task_edits is not None`**, the service calls
  `self._workflows.workflow_digests(cap, resolved.task_edits)` exactly once, where `cap` is
  `resolved.check.max_fixes` when `resolved.check` is not `None`, else `None` **[06]**. Its answer is discarded.
- An `InvalidWorkflowError` from that call is raised as
  `InvalidProfileError(root / "unlit.toml", [(prefixed(key), message), ...])`, chained `from` the original, the
  problems in the same order, where `prefixed(key)` is `"workflow.task." + key` for a non-empty key and
  `"workflow.task"` for `""`. The prefix `"workflow.task"` appears once in the code, as a single expression, so card
  07.3.6 can make it follow the flow's name.
- On that refusal: the isolation probe is not asked, no git runs (the base branch is not resolved), with or without
  `--dry-run`. Nothing is recorded (settle records nothing anyway).
- Any other exception of `workflow_digests` propagates unchanged.
- With `resolved.task_edits` `None` (no `[workflow]` table), `workflow_digests` is never called, and `settle` answers
  exactly what it answers today (revised spec section 11, "No declaration, no difference"; first spec 10, line 383).
- With accepted edits, `settle` answers what it would answer without the call: the same `RunSettled`.
- The order paragraph of `settle`'s docstring gains the step: after the settings are resolved and before the
  isolation, when the settings carry a flow, the flow is checked through `WorkflowSteps.workflow_digests`, a refused
  one raising `InvalidProfileError` at `<root>/unlit.toml` with each key under `workflow.task`.

#### 2.6 Wiring

`_runs` in `unlit/bootstrap/app.py`: the `RunFlagsService(...)` call (lines 731-734) gains `workflows=steps`. That
line only (card; revised plan, Global Constraints). The `digests` and `task_digest` closures (lines 675-679),
`MilestoneEngineService` and `TaskResumeService` are not touched.

### 3. Error paths, summarized

| Condition | Answer |
|---|---|
| profile has no flow (`task_edits is None`) | as today; `workflow_digests` not called |
| flow accepted | as today; `workflow_digests` called once with `(cap or None, edits)` |
| flow refused, CLI run with or without `--dry-run` | `InvalidProfileError(<root>/unlit.toml, [("workflow.task.<key>" or "workflow.task", message), …])`; no probe, no git |
| a flag refusal, a locate refusal, a profile refusal | unchanged, and they come first: `workflow_digests` not called |
| `workflow_digests` raises anything else | propagates |

### 4. Tests

Tests first: every refusal's test is written, run red for the right reason, then the code. Tiers per
`docs/project/testing.md` section 1: a domain value is **unit**; a service through `tests/fakes/` is **integration**; the
real wiring through `bootstrap/` is **acceptance**. No new test file; every test goes into an existing file.

#### 4.1 unit: `tests/modules/runs/domain/test_errors.py`

- `test_an_invalid_workflow_lists_each_problem_and_a_whole_workflow_problem_alone` — parametrized:
  `[("steps[0]", "names no step"), ("", "phase 'x': bad")]` → text `"steps[0]: names no step; phase 'x': bad"`;
  a single keyed problem; asserts `.problems` is the tuple of the pairs in order and that it is a `RuntimeError`.
  Unit: a domain error's text, no collaborator.

#### 4.2 unit (the fake's own test): `tests/modules/runs/application/ports/test_workflow_steps.py`

- `test_a_digest_lookup_is_journalled_and_answers_its_script` — `FakeWorkflowSteps(digests={"task": "a"},
  journal=journal)` as `WorkflowSteps`; `workflow_digests(3, {"steps": []})` answers `{"task": "a"}` and the journal is
  `[("workflow_digests", 3, {"steps": []})]`.
- `test_a_scripted_digest_refusal_is_raised_after_the_call_is_journalled` — `digests=InvalidWorkflowError([...])`:
  raised, the call journalled first. (May be a row of the existing `test_a_scripted_exception_is_raised_after_the_call_is_journalled` table instead.)
- `test_unscripted_digests_are_a_bug_of_the_test` — `FakeWorkflowSteps().workflow_digests(None, None)` raises
  `LookupError`, the call journalled. (May be a row of `test_an_unscripted_ref_or_tip_is_a_bug_of_the_test`.)

Tier: the fake is test code that the port's tests already prove in this file; it lives where the existing fake tests
live.

#### 4.3 integration: `tests/modules/runs/application/services/test_run_flags_service.py`

Named by the card; use `a_settle_rig`, `ROOT`, `FOLDER` and the file's shapes. `Rig.flags()` in `story_rig.py` passes
`workflows=self.steps` (the turn this card names). The file gains a module constant `EDITS = {"steps": ["nope"]}` (a
value the fake never inspects) and the imports `CheckConfig` (from `unlit.modules.runs.domain.models`) and
`InvalidWorkflowError`; the refused-declaration test's profile is `ProfileValues(task_edits=EDITS)`. `rig.journal` is the
very list `rig.steps` journals into (`story_rig.py:350`), so it holds the `workflow_digests` entries.

- `test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git` — parametrized over
  `dry_run` in `(False, True)` (a dry run uses `SettleRun(FOLDER, card="c", dry_run=True)` or whatever target the file
  already uses for a dry run). Rig: `a_settle_rig(ProfileValues(task_edits={"steps": ["nope"]}))`, then
  `rig.steps.digests = InvalidWorkflowError([("steps[0]", "names no step"), ("", "phase 'x': bad")])`. Asserts:
  `InvalidProfileError`; `.path == ROOT / "unlit.toml"`; `.problems ==
  (("workflow.task.steps[0]", "names no step"), ("workflow.task", "phase 'x': bad"))`; `__cause__` is the
  `InvalidWorkflowError`; `rig.isolation.asked == []`; `rig.steps.calls == []`.
- `test_a_profile_with_no_edits_asks_the_workflow_nothing` — parametrized over a silent profile and `PROFILE` with a
  checker (`ProfileValues(check=CheckConfig(commands=["chk"], max_fixes=3))`): settle succeeds and no journal entry
  of `rig.journal` is led by `"workflow_digests"`; `rig.steps.digests` left unscripted, so a call would also fail
  loudly.
- `test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap` — parametrized: with a checker
  (`max_fixes=3`) → the journal's `workflow_digests` entries are exactly `[("workflow_digests", 3, EDITS)]`; with no
  checker → `[("workflow_digests", None, EDITS)]`. `rig.steps.digests = {"task": "t", "integrate": "i"}`. Also
  asserts the `RunSettled` equals the one `settle` answers for the same profile's settings, i.e. its `settings`
  carry `task_edits == EDITS` and its base branch and launcher are what `test_with_a_silent_profile_the_defaults_apply`
  shows (`"main"`, `"bwrap"`).

Integration: the service is driven through its ports' fakes (`tests/fakes/`), as every test in this file.

#### 4.4 acceptance: `tests/acceptance/test_composition.py`

Beside `test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error` (line ~648), `app, _ =
an_app(tmp_path)`:

- `test_the_steps_adapter_answers_the_two_bundled_digests` —
  `WorkflowControllerSteps(app.workflow).workflow_digests(None, None)` equals the two literals of section 2.4.
- `test_the_steps_adapter_raises_what_workflow_refuses_of_a_declaration` —
  `workflow_digests(None, {"steps": ["worktree"]})` raises `InvalidWorkflowError` whose `.problems ==
  (("steps[0]", "'worktree' is placed by the engine and is not written"),)` (the refusal pinned in
  `tests/modules/workflow/application/test_describe_workflows.py:90`).

Acceptance: it proves the `bootstrap/` adapter against the real `workflow` controller; `bootstrap/` has no tier of its
own (testing.md section 1).

#### 4.5 What turns

Only `Rig.flags()` in `story_rig.py` (the constructor argument) and the `FakeWorkflowSteps` docstring/constructor.
No existing assertion changes. Any other red test is a stop.

### 5. Out of scope

- Card 07.3.2: `MilestoneEngineService` and `TaskResumeService` on `workflow_digests`, the `CheckpointMismatchError`
  for recorded edits that no longer resolve, deleting 06's `digests` / `task_digest` closures in `app.py`.
- Card 07.3.3: `unlit profile check` judging the flow.
- Card 07.3.6: the prefix following the flow's name; a run choosing its flow.
- Any CLI, envelope, exit code or event change; `InvalidProfileError`'s existing mapping is reused as is.
- `docs/project/engine-deviations.md` (the milestone's docs card), anything under `tests/scenario/`, any bundle under
  `unlit/modules/workflow/adapters/bundles/`, and a `[workflow]` table in this repository's `unlit.toml`.
- No new file anywhere, and nothing new in `unlit/bootstrap/` beyond the one method and the one argument.

### 6. Constraints inherited

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (CLAUDE.md; revised plan Global
  Constraints, line 42).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (revised plan line 44).
- No declaration, no difference: with no flow, `settle` makes no call of `workflow_digests` (first spec 10,
  line 383; revised spec 11).
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; no `unlit run`/`unlit resume` against the real board
  (revised plan lines 54-55).

### 7. Plan hand-off: Review Focus for the planner

1. A problem with the key `""`: shown as `workflow.task`, never `workflow.task.` (pinned in 4.3, first test).
2. A dry run with a refused flow: refused the same way, no probe (pinned by the `dry_run` parametrization).
3. A profile with a checker but no flow: no call (pinned in 4.3, second test).
4. The problems' order survives both translations (fake → service, controller → adapter; pinned in 4.3 and 4.4).
5. A refusal earlier in `settle` (flag, locate, profile) still wins and the workflow is never asked: covered by the
   existing tests, which now build the service with `workflows=` and would fail loudly through the fake's
   `LookupError` if it were asked.

---

## File map

| File | Change | Task |
|---|---|---|
| `unlit/modules/runs/domain/errors.py` | add `InvalidWorkflowError` after `InvalidProfileError` | 1 |
| `tests/modules/runs/domain/test_errors.py` | one parametrized unit test | 1 |
| `unlit/modules/runs/application/ports/workflow_steps.py` | `workflow_digests` on the protocol; class docstring reworded | 2 |
| `tests/fakes/fake_workflow_steps.py` | `digests` keyword, `workflow_digests` method, docstring | 2 |
| `tests/modules/runs/application/ports/test_workflow_steps.py` | three fake tests | 2 |
| `unlit/bootstrap/workflow_controller_steps.py` | `_Workflow.describe_workflows`, `WorkflowControllerSteps.workflow_digests`, docstring | 3 |
| `tests/acceptance/test_composition.py` | two adapter tests | 3 |
| `unlit/modules/runs/application/services/run_flags_service.py` | `workflows` argument, the flow check in `settle`, docstring | 4 |
| `tests/modules/runs/application/services/story_rig.py` | `Rig.flags()` passes `workflows=self.steps` | 4 |
| `unlit/bootstrap/app.py` | `RunFlagsService(...)` gains `workflows=steps` | 4 |
| `tests/modules/runs/application/services/test_run_flags_service.py` | four integration tests | 4 |

---

### Task 1: `InvalidWorkflowError`

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (insert after `InvalidProfileError`, which ends at line 152)
- Test: `tests/modules/runs/domain/test_errors.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `class InvalidWorkflowError(RuntimeError)` in `unlit.modules.runs.domain.errors`; `InvalidWorkflowError(problems: Sequence[tuple[str, str]])`; attribute `.problems: tuple[tuple[str, str], ...]`; `str(error)` is each pair as `"<key>: <message>"` (or `"<message>"` when key is `""`), joined by `"; "`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/domain/test_errors.py`, add `InvalidWorkflowError,` to the `from unlit.modules.runs.domain.errors import (...)` block, alphabetically right after `InvalidProfileError,`. Then add this test directly after `test_an_invalid_profile_lists_every_problem_in_order` (which ends at line 176):

```python
@pytest.mark.parametrize("problems, message", [
    pytest.param([("steps[0]", "names no step"), ("", "phase 'x': bad")], "steps[0]: names no step; phase 'x': bad",
                 id="a-keyed-problem-then-a-whole-workflow-problem"),
    pytest.param([("step.audit.after", "names no step 'nope'")], "step.audit.after: names no step 'nope'",
                 id="one-keyed-problem"),
])
def test_an_invalid_workflow_lists_each_problem_and_a_whole_workflow_problem_alone(problems, message):
    error = InvalidWorkflowError(problems)

    assert (str(error), error.problems, isinstance(error, RuntimeError), isinstance(error, ValueError)) == (
        message, tuple(problems), True, False,
    )
```

- [ ] **Step 2: Run test to verify it fails**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/domain/test_errors.py`
Expected: collection ERROR, `ImportError: cannot import name 'InvalidWorkflowError'`.

- [ ] **Step 3: Write minimal implementation**

In `unlit/modules/runs/domain/errors.py`, insert after the `InvalidProfileError` class (after its `super().__init__(...)` line, keeping two blank lines between classes):

```python
class InvalidWorkflowError(RuntimeError):
    """The workflow refuses a run's flow.

    `problems` are the workflow's `(key, message)` pairs, kept as a tuple in the order given; a key of `""` is a
    problem of the whole workflow. The message is each pair as `<key>: <message>`, or `<message>` alone when the key is
    `""`, joined by `; `.
    """

    def __init__(self, problems: Sequence[tuple[str, str]]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(f"{key}: {message}" if key else message for key, message in self.problems))
```

- [ ] **Step 4: Run test to verify it passes**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/domain/test_errors.py`
Expected: all PASS.

- [ ] **Step 5: Gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py
git commit -m "runs: InvalidWorkflowError carries the workflow's refusal of a flow"
```

---

### Task 2: The port method `WorkflowSteps.workflow_digests` and the fake

**Files:**
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py` (imports at lines 1-5; class docstring lines 9-14; new method after `set_card_status`, end of file)
- Modify: `tests/fakes/fake_workflow_steps.py` (docstring lines 9-20; constructor lines 22-49; new method after `set_card_status`)
- Test: `tests/modules/runs/application/ports/test_workflow_steps.py`

**Interfaces:**
- Consumes: `InvalidWorkflowError(problems)` from Task 1.
- Produces: `WorkflowSteps.workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]`; `FakeWorkflowSteps(..., digests: Mapping[str, str] | Exception | None = None)`, attribute `self.digests` (assignable after construction, Task 4 does `rig.steps.digests = ...`); a fake call journals `("workflow_digests", max_fixes, task_edits)`; unscripted raises `LookupError("no digests scripted")`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/ports/test_workflow_steps.py`, change the errors import line to:

```python
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    InvalidWorkflowError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
```

Append at the end of the file:

```python
def test_a_digest_lookup_is_journalled_and_answers_its_script():
    journal: list[tuple] = []
    port: WorkflowSteps = FakeWorkflowSteps(digests={"task": "a"}, journal=journal)

    assert (port.workflow_digests(3, {"steps": []}), journal) == (
        {"task": "a"}, [("workflow_digests", 3, {"steps": []})],
    )


def test_a_scripted_digest_refusal_is_raised_after_the_call_is_journalled():
    refused = InvalidWorkflowError([("steps[0]", "names no step"), ("", "phase 'x': bad")])
    fake = FakeWorkflowSteps(digests=refused)
    port: WorkflowSteps = fake

    with pytest.raises(InvalidWorkflowError) as raised:
        port.workflow_digests(None, {"steps": ["nope"]})

    assert (raised.value is refused, fake.journal) == (True, [("workflow_digests", None, {"steps": ["nope"]})])


def test_unscripted_digests_are_a_bug_of_the_test():
    fake = FakeWorkflowSteps()
    port: WorkflowSteps = fake

    with pytest.raises(LookupError) as raised:
        port.workflow_digests(None, None)

    assert (str(raised.value), fake.journal) == ("no digests scripted", [("workflow_digests", None, None)])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/application/ports/test_workflow_steps.py`
Expected: the first two FAIL with `TypeError: FakeWorkflowSteps.__init__() got an unexpected keyword argument 'digests'`; the third FAILS with `AttributeError: 'FakeWorkflowSteps' object has no attribute 'workflow_digests'`.

- [ ] **Step 3: Add the method to the port**

In `unlit/modules/runs/application/ports/workflow_steps.py`, replace the imports (lines 1-5) with:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
```

Replace the class docstring (lines 9-14) with:

```python
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` and `workflow_digests` raises `ValueError`, its message the workflow's refusal, for an
    input the workflow refuses before anything runs. Every method but `run_git`, `check` and `workflow_digests` raises
    `WorkflowStepError`, its message the workflow's, when a step failed; `check` answers a checker that could not run
    with the verdict `broken` instead. `workflow_digests` runs no step: its only refusal is `InvalidWorkflowError`.
    """
```

Append at the end of the class (after `set_card_status`'s `...`):

```python

    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        """The digest of every workflow a run with these settings walks, by name: `task`, `integrate`, and `repair`
        when `max_fixes` is not `None`. Raises `InvalidWorkflowError`, carrying the `(key, message)` problems in order,
        when `task_edits` is refused."""
        ...
```

`InvalidWorkflowError` is named only in the docstring, so it is not imported: ruff's `F401` (selected in `ruff.toml`) would report an import used by no code, and no `# noqa` is added for it. The spec's sentence asking for the import yields to the gate.

- [ ] **Step 4: Add the method to the fake**

In `tests/fakes/fake_workflow_steps.py`, replace the class docstring with:

```python
    """`WorkflowSteps` answering from scripts.

    `run_git` answers git from `answers`, keyed by `argv`: a `str` or `None` answer is returned on every call with that
    `argv`, whatever the `repo`, and `calls` holds every `(repo, argv)` in order, an unscripted one included. Every
    other method first appends its call to `journal` (the list given, kept as that very object, else a new list) as a
    tuple led by the method's name and followed by its arguments in order, then answers: `ref_exists` from `refs` and
    `resolve_ref` from `resolved`, each keyed by the ref (a ref absent from `refs` that has a scripted merge exists);
    `merge_tip` from `merges`, keyed by the tip; `ensure_worktree` with `None`, or by raising `ensured` when it is set;
    `verify_suite` with `verdict`; `check` with `checked`; `refresh_repository` with `refreshed`; `set_card_status` by
    raising `status_failures[card_id]` when the card has one, else with `None`; `workflow_digests` with `digests`,
    whatever its arguments. A scripted exception is raised instead of answered. An unscripted `argv`, ref, tip or
    `digests` raises `LookupError`, a bug of the test and never a git failure or a refusal, except that with
    `no_other_refs` an unscripted ref is answered as absent.
    """
```

In `__init__`'s signature, add after `status_failures: Mapping[str, Exception] | None = None,`:

```python
        digests: Mapping[str, str] | Exception | None = None,
```

In `__init__`'s body, add after `self.status_failures: dict[str, Exception] = dict(status_failures or {})`:

```python
        self.digests = digests
```

After `set_card_status` (before the module-level `_answer`), add:

```python
    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        self.journal.append(("workflow_digests", max_fixes, task_edits))
        if self.digests is None:
            raise LookupError("no digests scripted")
        return _answer(self.digests)
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/application/ports/test_workflow_steps.py`
Expected: all PASS.

- [ ] **Step 6: Gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `WorkflowControllerSteps` does not yet have `workflow_digests`; nothing type-checks the protocol at runtime, so the suite stays green.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py tests/fakes/fake_workflow_steps.py tests/modules/runs/application/ports/test_workflow_steps.py
git commit -m "runs: WorkflowSteps answers the digests of a run's workflows, the fake from a script"
```

---

### Task 3: The adapter method `WorkflowControllerSteps.workflow_digests`

**Files:**
- Modify: `unlit/bootstrap/workflow_controller_steps.py` (imports lines 1-47; `_Workflow` lines 50-65; class docstring lines 69-71; new method at the end of the class)
- Test: `tests/acceptance/test_composition.py` (add after `test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error`, which ends at line 652)

**Interfaces:**
- Consumes: `InvalidWorkflowError` (Task 1); the port signature (Task 2); `DescribeWorkflows(max_fixes, task_edits)`, `WorkflowsDescribed(workflows)` (each `.name`, `.digest`), `TaskEditsRefused(problems)` (each `.key`, `.message`), `DescribeWorkflowsResult`, all from `unlit.modules.workflow.contract`.
- Produces: `WorkflowControllerSteps.workflow_digests(max_fixes, task_edits) -> Mapping[str, str]`, a `dict` in the controller's order.

The acceptance tier may import only `bootstrap/` (`architecture/unlit/unlit.yaml`, `acceptance.imports.may: [parts.bootstrap]`), so these tests cannot import `InvalidWorkflowError`; they catch `RuntimeError` and pin the class by name and its `.problems`.

- [ ] **Step 1: Write the failing tests**

Add to `tests/acceptance/test_composition.py`, directly after `test_the_runs_steps_adapter_raises_what_workflow_refuses_as_a_value_error`:

```python
def test_the_steps_adapter_answers_the_two_bundled_digests(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    assert WorkflowControllerSteps(app.workflow).workflow_digests(None, None) == {
        "task": "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62",
        "integrate": "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1",
    }


def test_the_steps_adapter_raises_what_workflow_refuses_of_a_declaration(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    with pytest.raises(RuntimeError) as caught:
        WorkflowControllerSteps(app.workflow).workflow_digests(None, {"steps": ["worktree"]})

    assert (type(caught.value).__name__, caught.value.problems) == (
        "InvalidWorkflowError", (("steps[0]", "'worktree' is placed by the engine and is not written"),),
    )
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/acceptance/test_composition.py -k "bundled_digests or refuses_of_a_declaration"`
Expected: both FAIL with `AttributeError: 'WorkflowControllerSteps' object has no attribute 'workflow_digests'`.

- [ ] **Step 3: Write the implementation**

In `unlit/bootstrap/workflow_controller_steps.py`:

Replace the first two import lines (`from pathlib import Path` / `from typing import Protocol`) with:

```python
from collections.abc import Mapping
from pathlib import Path
from typing import Protocol
```

Replace the `unlit.modules.runs.domain.errors` import with:

```python
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    InvalidWorkflowError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
```

In the `unlit.modules.workflow.contract` import list, add these four names in alphabetical position: `DescribeWorkflows,` and `DescribeWorkflowsResult,` (after `CheckWorktreeResult,`), `TaskEditsRefused,` (after `SuiteVerified,`), `WorkflowsDescribed,` (after `WorktreeEnsured,` — keep the list sorted as ruff's isort orders it; run `uv run ruff check --fix` on this file if ruff reports `I001`).

In `_Workflow`, add after `def set_card_status(...)`:

```python

    def describe_workflows(self, cmd: DescribeWorkflows) -> DescribeWorkflowsResult: ...
```

Replace the class docstring of `WorkflowControllerSteps` with:

```python
    """`WorkflowSteps` over the `workflow` module's controller, called in-process: a refusal before anything runs is a
    `ValueError`, a failed step a `WorkflowStepError` (`RepositoryBusyError` for a lock wait that ran out), each with
    the workflow's message; a checker that could not run is the verdict `broken`, never an error. `workflow_digests`
    answers each described workflow's digest by name, in the controller's order, and a refused flow is an
    `InvalidWorkflowError` carrying the workflow's `(key, message)` problems in its order."""
```

Append at the end of the class (after `set_card_status`):

```python

    def workflow_digests(self, max_fixes: int | None, task_edits: Mapping[str, object] | None) -> Mapping[str, str]:
        match self._workflow.describe_workflows(DescribeWorkflows(max_fixes, task_edits)):
            case WorkflowsDescribed(workflows):
                return {each.name: each.digest for each in workflows}
            case TaskEditsRefused(problems):
                raise InvalidWorkflowError([(each.key, each.message) for each in problems])
```

- [ ] **Step 4: Run tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/acceptance/test_composition.py -k "steps_adapter"`
Expected: all PASS.

- [ ] **Step 5: Gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/bootstrap/workflow_controller_steps.py tests/acceptance/test_composition.py
git commit -m "bootstrap: the steps adapter answers the workflows' digests and raises a refused flow"
```

---

### Task 4: `settle` checks the flow; the service is wired with the workflow

**Files:**
- Modify: `unlit/modules/runs/application/services/run_flags_service.py` (imports lines 1-13; `__init__` lines 21-33; `settle` docstring lines 47-62 and body lines 63-86)
- Modify: `tests/modules/runs/application/services/story_rig.py:245-249` (`Rig.flags()`)
- Modify: `unlit/bootstrap/app.py:731-734` (the `RunFlagsService(...)` call)
- Test: `tests/modules/runs/application/services/test_run_flags_service.py`

**Interfaces:**
- Consumes: `InvalidWorkflowError` (Task 1); `WorkflowSteps.workflow_digests` and `FakeWorkflowSteps.digests` (Task 2); the adapter (Task 3) through `steps` in `_runs`.
- Produces: `RunFlagsService(records, settings, phases, *, isolation: IsolationProbe, base: BaseBranchService, workflows: WorkflowSteps)`.

Facts the tests rely on (checked while writing the plan): `a_settle_rig` builds its rig on `a_bare_rig()`, whose `rig.steps` is `FakeWorkflowSteps(journal=journal)` with `rig.journal` the very same list; `rig.steps.calls` holds only `run_git` calls (the base-branch probes). `settle(SettleRun(FOLDER, board=True))` with `ProfileValues(task_edits=EDITS)` answers `RunSettled(ROOT, RecordedSettings(task_edits=EDITS), "main", "bwrap")`, and with `check=CHECKER` added, `RecordedSettings(check=CHECKER, task_edits=EDITS)`. A dry-run target in this file is `SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=True)` (a dry run with `--card` needs `--branch-prefix` too).

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/services/test_run_flags_service.py`:

Change the errors import to:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    InvalidProfileError,
    InvalidWorkflowError,
    IsolationUnavailableError,
    RecordsRefusedError,
    RunFlagError,
    UnreadableProfileError,
)
from unlit.modules.runs.domain.models import CheckConfig
```

(keep `from unlit.modules.runs.domain.settings import ProfileValues, RecordedSettings` after it, as today.)

After the `PROFILE = ProfileValues(...)` constant, add:

```python
EDITS = {"steps": ["nope"]}
CHECKER = CheckConfig(commands=["chk"], max_fixes=3)
```

Append at the end of the file:

```python
@pytest.mark.parametrize("dry_run", [pytest.param(False, id="run"), pytest.param(True, id="dry-run")])
def test_a_refused_declaration_is_an_invalid_profile_before_the_probe_and_git(dry_run):
    rig = a_settle_rig(ProfileValues(task_edits=EDITS))
    refused = InvalidWorkflowError([("steps[0]", "names no step"), ("", "phase 'x': bad")])
    rig.steps.digests = refused

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p", dry_run=dry_run))

    assert (
        caught.value.path, caught.value.problems, caught.value.__cause__ is refused, rig.isolation.asked, rig.steps.calls,
    ) == (
        ROOT / "unlit.toml",
        (("workflow.task.steps[0]", "names no step"), ("workflow.task", "phase 'x': bad")),
        True, [], [],
    )


@pytest.mark.parametrize("profile", [
    pytest.param(None, id="silent"),
    pytest.param(ProfileValues(check=CHECKER), id="checker"),
])
def test_a_profile_with_no_edits_asks_the_workflow_nothing(profile):
    rig = a_settle_rig(profile)

    rig.flags().settle(SettleRun(FOLDER, board=True))

    assert [entry for entry in rig.journal if entry[0] == "workflow_digests"] == []


@pytest.mark.parametrize("profile, asked, settings", [
    pytest.param(ProfileValues(check=CHECKER, task_edits=EDITS), [("workflow_digests", 3, EDITS)],
                 RecordedSettings(check=CHECKER, task_edits=EDITS), id="checker-caps"),
    pytest.param(ProfileValues(task_edits=EDITS), [("workflow_digests", None, EDITS)],
                 RecordedSettings(task_edits=EDITS), id="no-checker"),
])
def test_accepted_edits_settle_as_before_and_are_asked_once_with_the_cap(profile, asked, settings):
    rig = a_settle_rig(profile)
    rig.steps.digests = {"task": "t", "integrate": "i"}

    settled = rig.flags().settle(SettleRun(FOLDER, board=True))

    assert (settled, [entry for entry in rig.journal if entry[0] == "workflow_digests"]) == (
        RunSettled(ROOT, settings, "main", "bwrap"), asked,
    )


def test_a_profile_refusal_asks_the_workflow_nothing():
    refusal = InvalidProfileError(ROOT / "unlit.toml", [("run.max_concurrent", "must be at least 1")])
    rig = a_settle_rig(refusal)
    rig.steps.digests = RuntimeError("the workflow was asked")

    with pytest.raises(InvalidProfileError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value is refusal, [entry for entry in rig.journal if entry[0] == "workflow_digests"]) == (True, [])


def test_any_other_failure_of_the_flow_check_propagates():
    rig = a_settle_rig(ProfileValues(task_edits=EDITS))
    broke = RuntimeError("the workflow is down")
    rig.steps.digests = broke

    with pytest.raises(RuntimeError) as caught:
        rig.flags().settle(SettleRun(FOLDER, milestone="m", branch_prefix="p"))

    assert (caught.value is broke, rig.isolation.asked, rig.steps.calls) == (True, [], [])
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/application/services/test_run_flags_service.py`
Expected: `test_a_refused_declaration_...` FAILS (both rows) with `Failed: DID NOT RAISE <class '...InvalidProfileError'>`; `test_accepted_edits_...` FAILS (both rows) on the assertion, the journal list `[]` instead of `asked`; `test_any_other_failure_...` FAILS with `DID NOT RAISE`. `test_a_profile_with_no_edits_...` and `test_a_profile_refusal_asks_the_workflow_nothing` PASS already (they pin the "no difference" behavior). Every pre-existing test still PASSES.

- [ ] **Step 3: Give the rig and the app the new argument**

In `tests/modules/runs/application/services/story_rig.py`, replace `Rig.flags()` with:

```python
    def flags(self) -> RunFlagsService:
        return RunFlagsService(
            self.records, RunSettingsService(self.profiles), self.phases, isolation=self.isolation,
            base=BaseBranchService(self.steps), workflows=self.steps,
        )
```

In `unlit/bootstrap/app.py`, replace the `flags=RunFlagsService(...)` argument with:

```python
        flags=RunFlagsService(
            records, RunSettingsService(ProfileRunSettings(profile)), phases, isolation=isolation,
            base=BaseBranchService(steps), workflows=steps,
        ),
```

Touch nothing else in `app.py`.

- [ ] **Step 4: Implement the check in the service**

In `unlit/modules/runs/application/services/run_flags_service.py`:

Add to the imports (keeping ruff's order):

```python
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
```

(after `from unlit.modules.runs.application.ports.run_records import RunRecords`), and

```python
from unlit.modules.runs.domain.errors import InvalidProfileError, InvalidWorkflowError
```

(before `from unlit.modules.runs.domain.models import Launcher`).

Replace the class docstring and `__init__` with:

```python
class RunFlagsService:
    """Checks the flags `run` and `resume` are given before any run is touched, and settles what a new run starts
    with from `run`'s: its settings, the launcher its isolation gives and the branch it starts from. Construction does
    nothing."""

    def __init__(
        self,
        records: RunRecords,
        settings: RunSettingsService,
        phases: AgentPhases,
        *,
        isolation: IsolationProbe,
        base: BaseBranchService,
        workflows: WorkflowSteps,
    ) -> None:
        self._records = records
        self._settings = settings
        self._phases = phases
        self._isolation = isolation
        self._base = base
        self._workflows = workflows
```

Replace `settle`'s docstring with:

```python
        """The located repository, the settings a new run of `cmd`'s target starts with, the branch it starts from and
        the launcher its isolation gives.

        In this order, an earlier refusal winning and nothing after it running: the suite (`verify_commands`), the
        target combination (`check_run_targets`), the timeouts (against the task phases for a card or story target,
        the milestone phases otherwise), all three reading nothing and refusing with `RunFlagError`; then
        `cmd.repo_dir` located (`RecordsRefusedError` propagates, no profile read); then the settings resolved at the
        located root with one profile read, each the flag's when given, else the profile's, else the default, an empty
        suite not given (`InvalidProfileError`, `UnreadableProfileError` and `ValueError` propagate); then, only when
        the settings carry a flow (`task_edits`), the flow checked once through `WorkflowSteps.workflow_digests` with
        the checker's `max_fixes` (`None` with no checker), a refused flow raising `InvalidProfileError` at
        `<root>/unlit.toml` with each problem's key under `workflow.task` (the key `""` as `workflow.task` alone), in
        the workflow's order, and any other failure propagating; then, unless `cmd.dry_run`, the settled isolation
        resolved through `IsolationProbe` (`IsolationUnavailableError` propagates and no git runs), a dry run probing
        nothing and answering no launcher and no warning; last, the settled base branch resolved at the located root
        through `BaseBranchService`, reading git only (`BaseBranchError` propagates). `RunSettled.settings.base_branch`
        stays what was asked; `RunSettled.base_branch` is the branch that exists.
        """
```

In `settle`'s body, directly after the `resolved = self._settings.resolve(root, SettingFlags(...))` statement and before `launcher: Launcher | None = None`, insert:

```python
        if resolved.task_edits is not None:
            cap = resolved.check.max_fixes if resolved.check is not None else None
            try:
                self._workflows.workflow_digests(cap, resolved.task_edits)
            except InvalidWorkflowError as refused:
                prefix = "workflow.task"
                raise InvalidProfileError(root / "unlit.toml", [
                    (f"{prefix}.{key}" if key else prefix, message) for key, message in refused.problems
                ]) from refused
```

- [ ] **Step 5: Run tests to verify they pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/runs/application/services/test_run_flags_service.py`
Expected: all PASS.

- [ ] **Step 6: Gates**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. A red test outside this file is a stop: report it, do not change its assertion.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/run_flags_service.py tests/modules/runs/application/services/story_rig.py unlit/bootstrap/app.py tests/modules/runs/application/services/test_run_flags_service.py
git commit -m "runs: a refused flow refuses the run as an invalid profile before the probe and git"
```

---

## Self-review against the spec

- 2.1 `InvalidWorkflowError` → Task 1 (class, `.problems` tuple, text with the `""` key alone, `RuntimeError`).
- 2.2 port method, signature, docstring and reworded class docstring → Task 2 Step 3. The spec asks the port to import `InvalidWorkflowError`; it would be used only in a docstring and ruff's selected `F401` reports that, so the port does not import it (no `# noqa`) — the one place the plan departs from the spec's text, noted in Task 2.
- 2.3 fake (`digests` keyword, journal first, `LookupError("no digests scripted")`, docstring) → Task 2 Step 4; tests 4.2 → Task 2 Step 1.
- 2.4 adapter (`DescribeWorkflows`, both results, `_Workflow.describe_workflows`, docstring, the two literal digests) → Task 3; tests 4.4 → Task 3 Step 1, with the class pinned by name because the acceptance tier may import only `bootstrap/`.
- 2.5 `settle` (keyword `workflows`, call only with `task_edits`, the cap, the mapping with the single-expression prefix, chained `from`, order before the probe and the base branch, other exceptions propagating, docstring) → Task 4 Step 4; tests 4.3 → Task 4 Step 1, plus the propagation and profile-refusal rows.
- 2.6 wiring `workflows=steps` → Task 4 Step 3.
- 4.5 what turns: only `Rig.flags()` and the fake → Tasks 2 and 4; no existing assertion changes.
- Placeholders: none. Names are consistent across tasks: `InvalidWorkflowError`, `workflow_digests(max_fixes, task_edits)`, `FakeWorkflowSteps.digests`, `RunFlagsService(..., workflows=)`.
<!-- task-pipeline: validated -->
