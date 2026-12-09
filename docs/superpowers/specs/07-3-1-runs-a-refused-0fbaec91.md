# 07.3.1 runs: a refused declaration refuses the run before it starts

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

## 1. What exists, read in the code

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

## 2. Observable behavior

### 2.1 `InvalidWorkflowError`

A new error in `unlit/modules/runs/domain/errors.py` (first plan, Task 9, "Produces", lines 647-649; first spec 9.2,
line 349):

- `class InvalidWorkflowError(RuntimeError)`, constructed as `InvalidWorkflowError(problems)` with
  `problems: Sequence[tuple[str, str]]`.
- `.problems` is a `tuple` of the pairs in the order given.
- `str(error)` is each pair rendered `"<key>: <message>"`, or `"<message>"` alone when the key is `""`, joined by
  `"; "`. Example: `[("steps[0]", "names no step"), ("", "phase 'x': bad")]` →
  `"steps[0]: names no step; phase 'x': bad"`.
- Docstring: the contract above, nothing else.

### 2.2 The port method `WorkflowSteps.workflow_digests`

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

### 2.3 The fake

`tests/fakes/fake_workflow_steps.py`, `FakeWorkflowSteps` (first plan, Task 9, lines 652-653):

- The constructor gains the keyword `digests: Mapping[str, str] | Exception | None = None`, kept as `self.digests`.
- `workflow_digests(max_fixes, task_edits)` first appends `("workflow_digests", max_fixes, task_edits)` to `journal`,
  then answers `digests` (raising it when it is an exception). With `digests` left `None`, the call raises
  `LookupError("no digests scripted")`, the fake's convention for an unscripted answer (a bug of the test, never a
  refusal), after the call is journalled.
- The class docstring's list of each method's answer gains this one.

### 2.4 The adapter method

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

### 2.5 `RunFlagsService.settle`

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

### 2.6 Wiring

`_runs` in `unlit/bootstrap/app.py`: the `RunFlagsService(...)` call (lines 731-734) gains `workflows=steps`. That
line only (card; revised plan, Global Constraints). The `digests` and `task_digest` closures (lines 675-679),
`MilestoneEngineService` and `TaskResumeService` are not touched.

## 3. Error paths, summarized

| Condition | Answer |
|---|---|
| profile has no flow (`task_edits is None`) | as today; `workflow_digests` not called |
| flow accepted | as today; `workflow_digests` called once with `(cap or None, edits)` |
| flow refused, CLI run with or without `--dry-run` | `InvalidProfileError(<root>/unlit.toml, [("workflow.task.<key>" or "workflow.task", message), …])`; no probe, no git |
| a flag refusal, a locate refusal, a profile refusal | unchanged, and they come first: `workflow_digests` not called |
| `workflow_digests` raises anything else | propagates |

## 4. Tests

Tests first: every refusal's test is written, run red for the right reason, then the code. Tiers per
`docs/project/testing.md` section 1: a domain value is **unit**; a service through `tests/fakes/` is **integration**; the
real wiring through `bootstrap/` is **acceptance**. No new test file; every test goes into an existing file.

### 4.1 unit: `tests/modules/runs/domain/test_errors.py`

- `test_an_invalid_workflow_lists_each_problem_and_a_whole_workflow_problem_alone` — parametrized:
  `[("steps[0]", "names no step"), ("", "phase 'x': bad")]` → text `"steps[0]: names no step; phase 'x': bad"`;
  a single keyed problem; asserts `.problems` is the tuple of the pairs in order and that it is a `RuntimeError`.
  Unit: a domain error's text, no collaborator.

### 4.2 unit (the fake's own test): `tests/modules/runs/application/ports/test_workflow_steps.py`

- `test_a_digest_lookup_is_journalled_and_answers_its_script` — `FakeWorkflowSteps(digests={"task": "a"},
  journal=journal)` as `WorkflowSteps`; `workflow_digests(3, {"steps": []})` answers `{"task": "a"}` and the journal is
  `[("workflow_digests", 3, {"steps": []})]`.
- `test_a_scripted_digest_refusal_is_raised_after_the_call_is_journalled` — `digests=InvalidWorkflowError([...])`:
  raised, the call journalled first. (May be a row of the existing `test_a_scripted_exception_is_raised_after_the_call_is_journalled` table instead.)
- `test_unscripted_digests_are_a_bug_of_the_test` — `FakeWorkflowSteps().workflow_digests(None, None)` raises
  `LookupError`, the call journalled. (May be a row of `test_an_unscripted_ref_or_tip_is_a_bug_of_the_test`.)

Tier: the fake is test code that the port's tests already prove in this file; it lives where the existing fake tests
live.

### 4.3 integration: `tests/modules/runs/application/services/test_run_flags_service.py`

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

### 4.4 acceptance: `tests/acceptance/test_composition.py`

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

### 4.5 What turns

Only `Rig.flags()` in `story_rig.py` (the constructor argument) and the `FakeWorkflowSteps` docstring/constructor.
No existing assertion changes. Any other red test is a stop.

## 5. Out of scope

- Card 07.3.2: `MilestoneEngineService` and `TaskResumeService` on `workflow_digests`, the `CheckpointMismatchError`
  for recorded edits that no longer resolve, deleting 06's `digests` / `task_digest` closures in `app.py`.
- Card 07.3.3: `unlit profile check` judging the flow.
- Card 07.3.6: the prefix following the flow's name; a run choosing its flow.
- Any CLI, envelope, exit code or event change; `InvalidProfileError`'s existing mapping is reused as is.
- `docs/project/engine-deviations.md` (the milestone's docs card), anything under `tests/scenario/`, any bundle under
  `unlit/modules/workflow/adapters/bundles/`, and a `[workflow]` table in this repository's `unlit.toml`.
- No new file anywhere, and nothing new in `unlit/bootstrap/` beyond the one method and the one argument.

## 6. Constraints inherited

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (CLAUDE.md; revised plan Global
  Constraints, line 42).
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (revised plan line 44).
- No declaration, no difference: with no flow, `settle` makes no call of `workflow_digests` (first spec 10,
  line 383; revised spec 11).
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run; no `unlit run`/`unlit resume` against the real board
  (revised plan lines 54-55).

## 7. Plan hand-off: Review Focus for the planner

1. A problem with the key `""`: shown as `workflow.task`, never `workflow.task.` (pinned in 4.3, first test).
2. A dry run with a refused flow: refused the same way, no probe (pinned by the `dry_run` parametrization).
3. A profile with a checker but no flow: no call (pinned in 4.3, second test).
4. The problems' order survives both translations (fake → service, controller → adapter; pinned in 4.3 and 4.4).
5. A refusal earlier in `settle` (flag, locate, profile) still wins and the workflow is never asked: covered by the
   existing tests, which now build the service with `workflows=` and would fail loudly through the fake's
   `LookupError` if it were asked.
