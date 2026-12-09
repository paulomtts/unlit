# 06.3.2 runs: the ports that check a worktree and walk the repair

Card `ccc203e0-863a-4671-800f-9e67f847f70d`, subtask of story S3 (`49f241f5`). Blocked by 06.3.1 (`7d85767f`), which
is merged into this branch: `WorkflowSubtaskWalker` already holds the run's checker (`_check_commands`, `_max_fixes`,
`_protected`, `unlit/bootstrap/workflow_subtask_walker.py:50-53`) and hands it to every `task` walk.

Parent design spec: `m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (cited below as
"parent", by section and line). Parent plan: `m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`,
part "06.3.2" (lines 245-262).

## 1. What this card delivers

Two ports of `runs` each gain one method, the check after Integrate needs them, and each is implemented in its one
existing class in `unlit/bootstrap/` (parent §8, lines 308-312). Nothing in `runs` calls either method yet; card 06.3.3
on the board (the plan's "06.3.2" service part) wires `IntegrationService` to them.

1. A domain value `CheckVerdict` in `unlit/modules/runs/domain/steps.py`.
2. `WorkflowSteps.check(worktree, checks) -> CheckVerdict` on the port, the fake and `WorkflowControllerSteps`.
3. `SubtaskWalker.walk_repair(...) -> WalkEnd` on the port, the fake and `WorkflowSubtaskWalker`.

## 2. Where the card, the parent spec and the code disagree

- **No `CheckSettings`.** Parent §5.5 (lines 207-216) names a `CheckSettings` record and `WalkSubtask.checks`; the
  parent's amendment (lines 11-14) withdraws both and the code agrees: `WalkSubtask` has `check_commands`, `max_fixes`,
  `protected` (`unlit/modules/workflow/contract/commands.py:24-64`) and `CheckWorktree(worktree, commands,
  protected=())` (`commands.py:122-129`). The card's wording "`checks=<the run's, as card 06.3.1 builds it>`" is read
  as those three fields, built as 06.3.1 builds them. The record is not added back.
- **The plan's part "06.3.2" is wider than this card.** It also lists `logic/milestone_integration.py`,
  `integration_service.py` and `milestone_engine_service.py` (plan lines 252-256). The card excludes them; the board's
  card 06.3.3 does the service. The card wins on scope.
- **`stop` of `walk_repair`.** The card lists `stop` without a type. It is `StopSignal | None`, as on `walk_integrate`
  (`ports/subtask_walker.py:24`), because its future caller `IntegrationService.integrate` takes
  `stop: StopSignal | None = None`.
- **`checks` of `check`.** Parent §8 step 1 (line 293) writes `WorkflowSteps.check(worktree, checks)`; `checks` is the
  run's `CheckConfig` (`unlit/modules/runs/domain/models.py:128-141`, exported by `runs.contract`), the value
  `IntegrationService` will receive (parent §8, line 289).
- **The port's class docstring.** `WorkflowSteps` says every method but `run_git` raises `WorkflowStepError` when a
  step failed (`ports/workflow_steps.py:9-12`). `check` never does: a checker that cannot run is the verdict `broken`.
  The class docstring is reworded so it stays true; no other method's contract changes.

## 3. Observable behavior

### 3.1 `CheckVerdict`

A frozen dataclass beside `SuiteVerdict`, equal by value:

| Field | Type | Default | Meaning |
|---|---|---|---|
| `kind` | `Literal["clean", "findings", "broken"]` | required | what the check of a worktree found |
| `report` | `Mapping[str, object] \| None` | `None` | the check's report (parent §3.1, lines 93-102: `clean`, `count`, `findings`, `detail`, `protected`) for `clean` and `findings`; `None` for `broken` |
| `detail` | `str` | `""` | the message naming the command and why for `broken`; `""` otherwise |

The docstring states exactly the table's contract. Positional order is `kind, report, detail` (card).

### 3.2 `WorkflowSteps.check(worktree: Path, checks: CheckConfig) -> CheckVerdict`

Runs the run's checker commands `checks.commands`, in order, once, in `worktree`, with `checks.protected` fingerprinted,
writing nothing (no attempt folder). Parent §3 (lines 76-91) decides what each command's run means; parent §8 step 1
(lines 293-294) decides the three answers.

| The workflow answers (`CheckWorktree`, card 06.1.7) | `check` answers |
|---|---|
| `WorktreeChecked(report)`, `report["clean"]` true | `CheckVerdict("clean", report)` |
| `WorktreeChecked(report)`, `report["clean"]` false | `CheckVerdict("findings", report)` |
| `CheckUnrunnable(message)` | `CheckVerdict("broken", None, message)` |
| `StepRefused(message)` | raises `ValueError(message)` |

- `checks.max_fixes` plays no part in a check.
- A `worktree` that is not an existing absolute folder, relative or missing, is refused (`ValueError`, the check
  service's message: `check.run needs an existing absolute worktree directory, got …`); nothing runs.
- `check` never raises `WorkflowStepError`. Any other exception propagates.
- The `report` handed back is the workflow's report itself, key for key; `check` neither copies nor reorders its keys.

### 3.3 `SubtaskWalker.walk_repair(*, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands: tuple[str, ...], extra_context: Mapping[str, object], stop: StopSignal | None) -> WalkEnd`

Walks `subtask` of story `story_id` through the `repair` workflow (parent §5.4, lines 199-203: `fix`, then `recheck`,
capped at the run's `max_fixes`) to an end, from the first phase, and says how it ended.

- The walk is **never resumed**: there is no `resume_from` parameter and the walk is always handed `resume_from=None`
  (parent §8 step 4, lines 298-300).
- The walk carries the walker's run's checker, exactly as a `task` walk does after 06.3.1: `check_commands`,
  `max_fixes`, `protected` from `run.config.check`. With no checker on the run the workflow refuses the walk
  (`the repair workflow needs a checker, and the walk was given none`, `walk_service.py:40`), which surfaces as
  `SubtaskWalkError` with that message.
- `extra_context` is handed through untouched; the caller seeds the report under the key `check` (parent §5.4,
  line 202). No card and no parent story are passed.
- Answers `WalkEnd(status, failed_phase, detail)` from the walk's summary, as `walk_integrate` does.
- Raises `SubtaskWalkError`, its message the workflow's, when the workflow refused the walk; `RecordsRefusedError`
  with kind `StoreBusyError`, its message the store's, when a journal write gave up. `CheckpointMismatchError` is
  unreachable (never resumed) and is not part of the contract.

### 3.4 The fakes

- `FakeWorkflowSteps` gains a keyword `checked: CheckVerdict | Exception = CheckVerdict("clean")`. `check` first
  appends `("check", worktree, checks)` to `journal`, then answers `checked`, raising it when it is an exception. Its
  class docstring names `check` and `checked`.
- `FakeSubtaskWalker` gains a keyword `repairs: Sequence[WalkEnd | Exception] = ()` and a counter `walked_repairs`.
  `walk_repair` first appends `("walk_repair", story_id, subtask, repo_dir, commands, dict(extra_context), stop)` to
  `journal`, then answers the next of `repairs`, raising it when it is an exception. `repairs` is consumed apart from
  `ends` and `drives`. A repair walk past the last answer raises `LookupError("no walk end scripted for repair walk
  <n>")`, a bug of the test. Its class docstring names the method, the journal tuple and the third sequence.
- The subclasses `HeldMerge(FakeWorkflowSteps)` and `Resolving(FakeSubtaskWalker)` in
  `tests/modules/runs/application/services/test_milestone_engine_service.py` keep working unchanged.

### 3.5 What does not change

The first contract of the milestone (card; parent §9, lines 325-327): a run with no checker behaves exactly as today.
This card adds two methods nobody calls, so: no phase, digest, event, stored row, binding key, refusal text, help text,
envelope or exit code changes. The existing test
`test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none` keeps its three entries exactly; the
new repair entries go in a separate test (section 4), so no existing assertion is touched.

## 4. Tests (written before the code, each failing first for the right reason)

Tiers follow `docs/project/testing.md` and the parent's §10 (lines 340-355).

### Unit: `tests/modules/runs/domain/test_steps.py`

Domain value, no I/O, so unit.

- `test_each_step_value_is_frozen_and_compares_by_value`: one more param, `a check verdict`
  (`CheckVerdict(kind="findings", report={"clean": False}, detail="")` equals `CheckVerdict("findings", {"clean": False})`;
  assigning `kind` raises `FrozenInstanceError`). Growth of a parametrize list, nothing weakened.
- `test_a_check_verdict_s_defaults`: `CheckVerdict("clean").report is None` and `.detail == ""`.

### Integration: `tests/modules/runs/application/ports/test_workflow_steps.py`

The fake is the port's contract stand-in; this folder tests fakes against the port (integration tier, may import
`tests/fakes`).

- `test_check_answers_its_scripted_verdict_and_journals_its_call`: scripted `CheckVerdict("findings", REPORT)`; two
  calls answer it twice; `journal == [("check", WT, CHECKS), ("check", OTHER, CHECKS)]`.
- `test_check_answers_clean_when_nothing_is_scripted`: default answer `CheckVerdict("clean")`.
- `test_check_raises_a_scripted_refusal_after_journaling_it`: `checked=ValueError(...)` raises that very error and the
  journal holds the call.

### Integration: `tests/modules/runs/application/ports/test_subtask_walker.py`

- `test_repair_walks_answer_their_ends_in_order_and_are_journalled`: `repairs=[WalkEnd("done"), WalkEnd("escalated",
  "recheck", "1 finding(s) …")]`; two walks answer them in order; journal holds both `walk_repair` tuples with
  `dict(extra_context)` carrying `check`; `walked_repairs == 2`.
- `test_repair_walks_are_consumed_apart_from_integrate_walks_and_task_drives`: a fake with one of each of `ends`,
  `drives`, `repairs`; interleaved calls each get their own sequence's answer.
- `test_a_scripted_repair_exception_is_raised`: parametrized over `SubtaskWalkError` and
  `RecordsRefusedError("StoreBusyError", …)`; raised, journal length 1.
- `test_a_repair_walk_past_the_last_end_is_a_bug_of_the_test`: second walk with one end raises `LookupError("no walk end
  scripted for repair walk 2")`.

### Acceptance: `tests/acceptance/test_composition.py`

This is where the two `bootstrap/` classes are already tested against the real `workflow` module; acceptance because
the real wiring (`build_app`, the controller, `CheckService`, real processes) is crossed. No `tests/fakes` import.

`check`, in-process over `WorkflowControllerSteps(app.workflow)` with `a_repository(tmp_path)` and `an_app(tmp_path)`;
the checker is a small Python script written under `tmp_path` (outside the repository) and run as
`f"{sys.executable} {script} <mode>"` (commands are shlex-split and run without a shell):

- `test_the_runs_steps_adapter_checks_a_clean_worktree`: the script prints `{"findings": []}`, exits 0 →
  `kind == "clean"`, `detail == ""`, `report["clean"] is True`, `report["count"] == 0`.
- `test_the_runs_steps_adapter_answers_findings_with_the_report`: prints one finding (`message`, `file`, `line`),
  exits 1 → `kind == "findings"`, `report["count"] == 1`, `report["findings"][0]["message"]` the finding's,
  `detail == ""`, and `list(report) == ["clean", "count", "findings", "detail", "protected"]`.
- `test_the_runs_steps_adapter_answers_a_broken_checker_with_its_message`: prints `not json`, exits 0 →
  `kind == "broken"`, `report is None`, `detail` starts with `f"{command} printed no findings document"`.
- `test_the_runs_steps_adapter_refuses_a_worktree_that_is_not_there_as_a_value_error`: a missing absolute folder
  under `tmp_path` → `ValueError` matching `check.run needs an existing absolute worktree directory`.

`walk_repair`, in a child process as `_CHECKED_WALKS` does (a `Recording` workflow that answers `WalkRefused` and keeps
each `WalkSubtask`), as a new script `_REPAIR_WALKS` or by extending `_CHECKED_WALKS` with a `walk_repair` helper and a
separate printed key read only by the new test:

- `test_a_repair_walk_carries_the_run_s_checker_and_the_seeded_report_and_is_never_resumed`: with
  `CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])` and
  `extra_context={"check": {"clean": False, "count": 1}}`, the recorded command has `workflow == "repair"`,
  `check_commands == ("chk --all",)`, `max_fixes == 3`, `protected == ("architecture/",)`, `resume_from is None`,
  `card is None`, `parent_story is None`, `extra_context["check"]` the seeded report, `stop` the given one; the refusal
  surfaced as `SubtaskWalkError`.
- `test_a_repair_walk_walks_the_repair_workflow_from_the_seeded_report` (the card's "walks the `repair` workflow from
  a seeded report"): a child process over the real app, set up as `_WALK` is (held run; run, story and subtask rows
  recorded; the stand-in `claude` of `a_stand_in_path`, which exits 0 and writes no result), with
  `WorkflowSubtaskWalker(app.workflow, run, folder)` for a run whose `config` is
  `RunConfig(check=CheckConfig(commands=["chk"]))`, the subtask's `worktree_path` an existing checkout,
  `stop=None`, and `extra_context={"check": {"clean": False, "count": 1, "detail": "…", "protected": {},
  "findings": [{"message": <a marker text>}]}}`. `walk_repair` answers a `WalkEnd` with `status == "escalated"` and
  `failed_phase == "fix"`, and the `prompt.txt` files under the run folder hold the marker. No checker command runs:
  the walk ends before `recheck`.
- `test_a_repair_walk_of_a_run_with_no_checker_is_refused_by_the_workflow`: through the real app
  (`WorkflowSubtaskWalker(app.workflow, run, folder)` with `RunConfig()` and a held run as `_BUSY_WALK` sets one up),
  `walk_repair` raises `SubtaskWalkError` with message `the repair workflow needs a checker, and the walk was given
  none`. This proves the real `workflow` receives `workflow="repair"` and refuses on the run's (absent) checker.

The walk of `repair` to `done` over a stand-in fixer is not tested here: the workflow-level loop is already proven in
`tests/modules/workflow/application/test_walk_checked.py`, and the loop through the real wiring is a later card's
acceptance test (`tests/acceptance/test_checker_loop.py`, parent §10 line 353).

## 5. Error paths, in one place

| Method | Condition | Outcome |
|---|---|---|
| `check` | worktree relative or missing; every command blank; malformed commands or `protected` | `ValueError`, the workflow's message; nothing ran |
| `check` | a command cannot start / prints no findings document / exits non-zero with no finding | `CheckVerdict("broken", None, message)`; no later command ran |
| `check` | anything else raised | propagates |
| `walk_repair` | run has no checker | `SubtaskWalkError("the repair workflow needs a checker, and the walk was given none")` |
| `walk_repair` | workflow refuses otherwise (e.g. a reserved context key) | `SubtaskWalkError`, the workflow's message |
| `walk_repair` | journal write gave up | `RecordsRefusedError("StoreBusyError", <store's message>)` |
| fakes | unscripted repair end | `LookupError`, a bug of the test |

## 6. Files

- Modify `unlit/modules/runs/domain/steps.py`: `CheckVerdict`.
- Modify `unlit/modules/runs/application/ports/workflow_steps.py`: `check`, the class docstring.
- Modify `unlit/modules/runs/application/ports/subtask_walker.py`: `walk_repair`.
- Modify `unlit/bootstrap/workflow_controller_steps.py`: `check_worktree` on the `_Workflow` protocol, `check` on the
  class, its class docstring extended for the `broken` verdict. Imports `CheckWorktree`, `WorktreeChecked`,
  `CheckUnrunnable` from `unlit.modules.workflow.contract` and `CheckConfig` from `unlit.modules.runs.contract`.
- Modify `unlit/bootstrap/workflow_subtask_walker.py`: `walk_repair`; the class docstring says `task` and `repair` walks
  carry the run's checker and `integrate` walks none.
- Modify `tests/fakes/fake_workflow_steps.py`, `tests/fakes/fake_subtask_walker.py`.
- Modify the four test files of section 4.
- No new file anywhere; no new class in `unlit/bootstrap/`; `app.py` unchanged (it already builds `CheckService`).

Run `uv run xarch where <path>` before touching each file to confirm its placement.

## 7. Constraints inherited

- No checker, no difference (parent §9, lines 325-327; card). Both methods are additions with no caller.
- No new file and no new class in `bootstrap/`; the two classes gain the methods their ports gain (parent §8,
  lines 308-312; parent §12; card).
- The engine names no checker: `xarch` is written nowhere under `unlit/` (card).
- Envelope, exit codes, event line and its ten kinds untouched; no command, flag, exit code or event kind added
  (parent §9, lines 328-329; card).
- Nothing under `tests/scenario/` is touched (parent §9, line 330).
- Tests: tier by folder, no private name reached, nothing skipped or xfail, no wall-clock assertion, no `#` comments,
  docstrings state the contract only (card; `CLAUDE.md`).
- No existing test is expected to turn red. This card's growth is limited to new tests and one new parametrize entry
  in `test_steps.py`; any other red test means something is wrong and the work stops.
- If `uv run xarch check --strict` objects to a port method with no caller in `runs`, the work stops and says so; it
  is not worked around.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 8. Out of scope

- `IntegrationService`, `logic/milestone_integration.py`, `MilestoneEngineService` passing `config.check`, the
  escalation texts of parent §8 steps 3-4: card 06.3.3 (board).
- The acceptance test of the loop through the real wiring (`tests/acceptance/test_checker_loop.py`) and its stand-in
  checker and fixer: a later card of the story.
- README and `docs/project/engine-deviations.md`: the docs card (plan "06.3.4").
- Everything the milestone excludes (parent §§12-13): changes to `xarch`, a `[check]` table in this repository's
  `unlit.toml`, a `--check` flag, a report mode, a warn-only checker, severities, patterns in `check.protected`, a time
  limit for `fix`, checking the resolver's walks, phases 07-09, any move out of `bootstrap/`, `docs/roadmap.html`.

## 9. Review focus (for the planner)

1. A `findings` report whose `clean` key is present but falsy in an unusual form: `check` decides on
   `report["clean"]` truthiness exactly as the workflow set it (always a bool from `CheckService`).
2. A `walk_repair` caller passing `stop=None`: accepted and handed through as `None`.
3. `extra_context` carrying a reserved key: the workflow's refusal surfaces as `SubtaskWalkError`, not a crash.
4. A fake scripted for integrate walks only, asked for a repair walk: `LookupError` naming the repair walk, never an
   integrate end handed out.
5. A `CheckConfig` with `protected=[]`: `check` hands `protected=()` to `CheckWorktree` and is answered normally
   (the acceptance tests of section 4 use exactly this case).

---

# 06.3.2 runs: the ports that check a worktree and walk the repair — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give the `runs` ports `WorkflowSteps` and `SubtaskWalker` the methods `check` and `walk_repair`, with their
domain value `CheckVerdict`, their fakes and their one `bootstrap/` implementation each, called by nobody yet.

**Architecture:** `CheckVerdict` is a frozen domain value beside `SuiteVerdict` in `runs/domain/steps.py`.
`WorkflowSteps.check` is implemented by `WorkflowControllerSteps` over the workflow controller's existing
`check_worktree(CheckWorktree)`; `SubtaskWalker.walk_repair` is implemented by `WorkflowSubtaskWalker` as a
`WalkSubtask(workflow="repair", ...)` that carries the run's checker and never resumes. The fakes in `tests/fakes/` grow
the same methods so the next card (06.3.3, `IntegrationService`) can script them.

**Tech Stack:** Python 3.13, dataclasses, pydantic (`CheckConfig`), pytest, `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/06-3-2-runs-the-ports-ccc203e0.md` (prepended above, in full).

## Global Constraints

- No checker, no difference: both methods are additions with no caller; no phase, digest, event, stored row, binding
  key, refusal text, help text, envelope or exit code changes.
- No new file anywhere; no new class in `unlit/bootstrap/`; `unlit/bootstrap/app.py` unchanged.
- The engine names no checker: the string `xarch` is written nowhere under `unlit/`.
- Nothing under `tests/scenario/` is touched.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract only.
- Tests: tier by folder, no private name reached, nothing skipped or xfail, no wall-clock assertion.
- `tests/acceptance/` may import only `unlit.bootstrap.*` (profile `architecture/unlit/unlit.yaml`, tier `acceptance`,
  `imports: {may: [parts.bootstrap]}`); module names are imported only inside child-process script strings.
- No existing test may turn red and no existing assertion is edited; growth is new tests plus one new parametrize
  entry in `tests/modules/runs/domain/test_steps.py`. Any other red test stops the work.
- If `uv run xarch check --strict` objects to a port method with no caller in `runs`, stop and say so; do not work
  around it.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never run a process-killing command by pattern (`pkill -f`, `killall`); bound a stuck test with `timeout 600`.

## Review Focus

1. A report whose `clean` key is falsy: `check` answers `findings` exactly when `report["clean"]` is falsy, `clean`
   otherwise — pinned in Task 2 by the clean and findings acceptance tests over the real `CheckService`.
2. A `walk_repair` caller passing `stop=None`: accepted and handed through as `None` — pinned in Task 3 by the fake's
   journal test (second walk with `stop=None`) and by the real-app repair walk, which passes `stop=None`.
3. An `extra_context` carrying a reserved key (`branch`): the workflow's refusal surfaces as `SubtaskWalkError` with the
   workflow's message, never a crash — pinned in Task 3 by `test_a_repair_walk_given_a_reserved_key_is_refused_by_the_workflow`.
4. A fake scripted for integrate walks only, asked for a repair walk: `LookupError` naming the repair walk, and the
   integrate end is left for the integrate walk — pinned in Task 3 by
   `test_a_fake_scripted_for_integrate_walks_only_hands_a_repair_walk_no_integrate_end`.
5. A checker with `protected=[]`: `check` hands `protected=()` to `CheckWorktree` and is answered normally, the report's
   `protected` an empty mapping in a repository with no `unlit.toml` — pinned in Task 2 by the clean acceptance test.

## A note on the spec's acceptance tests for `check`

The spec runs the `check` acceptance tests in-process over `WorkflowControllerSteps(app.workflow)`. An acceptance test
may import only `unlit.bootstrap.*`, so it cannot import `CheckConfig` (`unlit.modules.runs.contract`). The tests stay
in-process and hand `check` a small frozen record of the test's own, `Checker`, with exactly the fields of `CheckConfig`
the adapter reads (`commands`, `max_fixes`, `protected`, all as `CheckConfig` holds them: lists and an int), the same
way `_WALK` hands the workflow a `Subtask` record of its own. The `walk_repair` acceptance tests run in child processes,
whose scripts build a real `CheckConfig`.

## File map

| File | Change | Task |
|---|---|---|
| `unlit/modules/runs/domain/steps.py` | add `CheckVerdict` | 1 |
| `tests/modules/runs/domain/test_steps.py` | one parametrize entry, one new test | 1 |
| `unlit/modules/runs/application/ports/workflow_steps.py` | add `check`, reword the class docstring | 2 |
| `tests/fakes/fake_workflow_steps.py` | `checked` keyword, `check` | 2 |
| `unlit/bootstrap/workflow_controller_steps.py` | `check_worktree` on `_Workflow`, `check`, class docstring | 2 |
| `tests/modules/runs/application/ports/test_workflow_steps.py` | three new tests | 2 |
| `tests/acceptance/test_composition.py` | `check` tests (Task 2), `walk_repair` tests (Task 3) | 2, 3 |
| `unlit/modules/runs/application/ports/subtask_walker.py` | add `walk_repair` | 3 |
| `tests/fakes/fake_subtask_walker.py` | `repairs` keyword, `walked_repairs`, `walk_repair` | 3 |
| `unlit/bootstrap/workflow_subtask_walker.py` | `walk_repair`, class docstring | 3 |
| `tests/modules/runs/application/ports/test_subtask_walker.py` | five new tests | 3 |

Before touching each file, run `uv run xarch where <path>` and confirm the part it names matches the table (all of them
exist; none moves).

---

### Task 1: the domain value `CheckVerdict`

**Files:**
- Modify: `unlit/modules/runs/domain/steps.py` (insert after `SuiteVerdict`, which ends at line 22)
- Test: `tests/modules/runs/domain/test_steps.py`

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.modules.runs.domain.steps.CheckVerdict`, a frozen dataclass
  `CheckVerdict(kind: Literal["clean", "findings", "broken"], report: Mapping[str, object] | None = None, detail: str = "")`,
  equal by value, positional order `kind, report, detail`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_steps.py`, change the import on line 5 to:

```python
from unlit.modules.runs.domain.steps import CheckVerdict, SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
```

Add one entry at the end of the parametrize list of `test_each_step_value_is_frozen_and_compares_by_value` (after the
`id="a subtask drive"` entry, before the closing `])`):

```python
    pytest.param(CheckVerdict(kind="findings", report={"clean": False}, detail=""), CheckVerdict("findings", {"clean": False}),
                 "kind", id="a check verdict"),
```

Append at the end of the file:

```python


def test_a_check_verdict_s_defaults():
    verdict = CheckVerdict("clean")

    assert (verdict.kind, verdict.report, verdict.detail) == ("clean", None, "")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_steps.py -q`
Expected: collection error, `ImportError: cannot import name 'CheckVerdict' from 'unlit.modules.runs.domain.steps'`.

- [ ] **Step 3: Write the value**

In `unlit/modules/runs/domain/steps.py`, insert between `SuiteVerdict` and `WalkEnd` (after line 22, keeping two blank
lines around it):

```python
@dataclass(frozen=True)
class CheckVerdict:
    """What checking a worktree found: `clean` (every checker command ran and found nothing), `findings` (every command
    ran and at least one finding was reported) or `broken` (a command could not run). `report` is the check's report
    (`clean`, `count`, `findings`, `detail`, `protected`) for `clean` and `findings`, `None` for `broken`; `detail` is
    the message naming the command and why for `broken`, `""` otherwise. Equal by value."""

    kind: Literal["clean", "findings", "broken"]
    report: Mapping[str, object] | None = None
    detail: str = ""
```

`Mapping` and `Literal` are already imported at the top of the file (lines 1 and 3).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_steps.py -q`
Expected: all pass (the parametrized test now has five cases).

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/steps.py tests/modules/runs/domain/test_steps.py
git commit -m "runs: the verdict of a worktree's check"
```

---

### Task 2: `WorkflowSteps.check`, its fake and `WorkflowControllerSteps.check`

**Files:**
- Modify: `unlit/modules/runs/application/ports/workflow_steps.py` (imports lines 1-4, class docstring lines 8-12, new
  method after `verify_suite`, which ends at line 62)
- Modify: `tests/fakes/fake_workflow_steps.py` (import line 4, docstring lines 8-20, `__init__` lines 22-46, new method
  after `verify_suite`, lines 81-83)
- Modify: `unlit/bootstrap/workflow_controller_steps.py` (imports lines 1-41, `_Workflow` lines 44-57, class docstring
  lines 61-63, new method after `verify_suite`, lines 121-132)
- Test: `tests/modules/runs/application/ports/test_workflow_steps.py` (append)
- Test: `tests/acceptance/test_composition.py` (new script constant, helper and four tests)

**Interfaces:**
- Consumes: `CheckVerdict` from Task 1 (`unlit.modules.runs.domain.steps`); `CheckConfig`
  (`unlit.modules.runs.domain.models`, re-exported by `unlit.modules.runs.contract`: `commands: list[str]`,
  `max_fixes: int`, `protected: list[str]`); from `unlit.modules.workflow.contract`: `CheckWorktree(worktree: Path,
  commands: tuple[str, ...], protected: tuple[str, ...] = ())`, `WorktreeChecked(report: Mapping[str, object])`,
  `CheckUnrunnable(message: str)`, `StepRefused(message: str)`, `CheckWorktreeResult`; the controller method
  `app.workflow.check_worktree(cmd: CheckWorktree) -> CheckWorktreeResult`.
- Produces: `WorkflowSteps.check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict`;
  `FakeWorkflowSteps(..., checked: CheckVerdict | Exception = CheckVerdict("clean"), ...)` whose `check` journals
  `("check", worktree, checks)`; `WorkflowControllerSteps.check(worktree, checks)`.

- [ ] **Step 1: Write the failing fake tests**

In `tests/modules/runs/application/ports/test_workflow_steps.py`, replace line 8 with:

```python
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
```

Append at the end of the file:

```python


CHECKS = CheckConfig(commands=["chk --all"], protected=["architecture/"])
FOUND = {
    "clean": False,
    "count": 1,
    "findings": [{"command": "chk --all", "message": "the shim is untested", "file": "shim.py", "line": 3, "rule": None,
                  "fix": None, "hint": None}],
    "detail": "1 finding(s) from the check:\n- shim.py:3: the shim is untested",
    "protected": {},
}


def test_check_answers_its_scripted_verdict_and_journals_its_call():
    verdict = CheckVerdict("findings", FOUND)
    fake = FakeWorkflowSteps(checked=verdict)
    port: WorkflowSteps = fake

    assert (port.check(WT, CHECKS), port.check(OTHER, CHECKS), fake.journal) == (
        verdict, verdict, [("check", WT, CHECKS), ("check", OTHER, CHECKS)],
    )


def test_check_answers_clean_when_nothing_is_scripted():
    port: WorkflowSteps = FakeWorkflowSteps()

    assert port.check(WT, CHECKS) == CheckVerdict("clean")


def test_check_raises_a_scripted_refusal_after_journaling_it():
    refused = ValueError("check.run needs an existing absolute worktree directory, got PosixPath('/nowhere')")
    fake = FakeWorkflowSteps(checked=refused)
    port: WorkflowSteps = fake

    with pytest.raises(ValueError, match="check.run needs an existing absolute worktree") as raised:
        port.check(Path("/nowhere"), CHECKS)

    assert (raised.value is refused, fake.journal) == (True, [("check", Path("/nowhere"), CHECKS)])
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_workflow_steps.py -q`
Expected: the three new tests FAIL with `TypeError: FakeWorkflowSteps.__init__() got an unexpected keyword argument
'checked'` (the first and third) and `AttributeError: 'FakeWorkflowSteps' object has no attribute 'check'` (the second);
every earlier test passes.

- [ ] **Step 3: Add `check` to the port**

In `unlit/modules/runs/application/ports/workflow_steps.py`, replace lines 1-12 with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge


class WorkflowSteps(Protocol):
    """What `runs` needs done in a repository by the workflow.

    Every method but `run_git` raises `ValueError`, its message the workflow's refusal, for an input the workflow
    refuses before anything runs. Every method but `run_git` and `check` raises `WorkflowStepError`, its message the
    workflow's, when a step failed; `check` answers a checker that could not run with the verdict `broken` instead.
    """
```

Then insert after `verify_suite` (after its `...` on line 62, with one blank line before and after):

```python
    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        """Run the checker commands `checks.commands` once, in order, in `worktree`, fingerprinting `unlit.toml` and
        `checks.protected`; nothing is written. `checks.max_fixes` plays no part.

        `clean` with the check's report, handed back as the workflow made it, when every command ran and the report
        says it is clean; `findings` with that report when every command ran and it is not; `broken` with no report and
        the message naming the command and why when a command could not start, printed no findings document, or exited
        non-zero with no finding: no later command ran. `ValueError`, its message the workflow's refusal, when `worktree`
        is not an existing absolute folder, every command is blank, or the commands or `checks.protected` are malformed:
        nothing ran. Never `WorkflowStepError`; any other exception propagates.
        """
        ...
```

- [ ] **Step 4: Add `check` to the fake**

In `tests/fakes/fake_workflow_steps.py`:

Replace line 4 with:

```python
from unlit.modules.runs.domain.models import CheckConfig
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
```

Replace the class docstring (lines 8-20) with:

```python
    """`WorkflowSteps` answering from scripts.

    `run_git` answers git from `answers`, keyed by `argv`: a `str` or `None` answer is returned on every call with that
    `argv`, whatever the `repo`, and `calls` holds every `(repo, argv)` in order, an unscripted one included. Every
    other method first appends its call to `journal` (the list given, kept as that very object, else a new list) as a
    tuple led by the method's name and followed by its arguments in order, then answers: `ref_exists` from `refs` and
    `resolve_ref` from `resolved`, each keyed by the ref (a ref absent from `refs` that has a scripted merge exists);
    `merge_tip` from `merges`, keyed by the tip; `ensure_worktree` with `None`, or by raising `ensured` when it is set;
    `verify_suite` with `verdict`; `check` with `checked`; `refresh_repository` with `refreshed`; `set_card_status` by
    raising `status_failures[card_id]` when the card has one, else with `None`. A scripted exception is raised instead
    of answered. An unscripted `argv`, ref or tip raises `LookupError`, a bug of the test and never a git failure, except
    that with `no_other_refs` an unscripted ref is answered as absent.
    """
```

In `__init__`, add the keyword after `verdict` (after line 30):

```python
        checked: CheckVerdict | Exception = CheckVerdict("clean"),
```

and the attribute after `self.verdict = verdict` (line 42):

```python
        self.checked = checked
```

Insert after `verify_suite` (after line 83, one blank line before and after):

```python
    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        self.journal.append(("check", worktree, checks))
        return _answer(self.checked)
```

- [ ] **Step 5: Run the fake tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/ports/test_workflow_steps.py -q`
Expected: all pass.

- [ ] **Step 6: Write the failing acceptance tests**

In `tests/acceptance/test_composition.py`:

Add `import shlex` to the standard-library imports (between `import os` and `import subprocess`), and add
`from dataclasses import dataclass, field` after `import threading`'s block, so the imports read:

```python
import json
import os
import shlex
import subprocess
import sys
import textwrap
import threading
from dataclasses import dataclass, field
from pathlib import Path
```

After the `_CHECKED_WALKS` constant (which ends at line 335), add:

```python


_CHECKER = textwrap.dedent(
    """
    import json
    import sys
    mode = sys.argv[1]
    if mode == "clean":
        print(json.dumps({"findings": []}))
    elif mode == "findings":
        print(json.dumps({"findings": [{"message": "the shim is untested", "file": "shim.py", "line": 3}]}))
        sys.exit(1)
    else:
        print("not json")
    """
)


@dataclass(frozen=True)
class Checker:
    """A run's checker as `CheckConfig` holds it: `commands` and `protected` lists, `max_fixes` an int."""

    commands: list[str]
    max_fixes: int = 2
    protected: list[str] = field(default_factory=list)
```

After `a_stand_in_path` (which ends at line 366), add:

```python


def a_checker(tmp_path: Path, mode: str) -> str:
    script = tmp_path / "checker.py"
    script.write_text(_CHECKER, encoding="utf-8")
    return f"{shlex.quote(sys.executable)} {shlex.quote(str(script))} {mode}"
```

Append at the end of the file:

```python


def test_the_runs_steps_adapter_checks_a_clean_worktree(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "clean")]))

    assert verdict.report is not None
    assert (verdict.kind, verdict.detail, verdict.report["clean"], verdict.report["count"], verdict.report["protected"]) == (
        "clean", "", True, 0, {},
    )


def test_the_runs_steps_adapter_answers_findings_with_the_report(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[a_checker(tmp_path, "findings")]))

    assert verdict.report is not None
    findings = verdict.report["findings"]
    assert isinstance(findings, list)
    assert (verdict.kind, verdict.detail, verdict.report["clean"], verdict.report["count"], findings[0]["message"]) == (
        "findings", "", False, 1, "the shim is untested",
    )
    assert list(verdict.report) == ["clean", "count", "findings", "detail", "protected"]


def test_the_runs_steps_adapter_answers_a_broken_checker_with_its_message(tmp_path: Path) -> None:
    repo = a_repository(tmp_path)
    app, _ = an_app(tmp_path)
    command = a_checker(tmp_path, "broken")

    verdict = WorkflowControllerSteps(app.workflow).check(repo, Checker(commands=[command]))

    assert (verdict.kind, verdict.report, verdict.detail.startswith(f"{command} printed no findings document")) == (
        "broken", None, True,
    ), verdict.detail


def test_the_runs_steps_adapter_refuses_a_worktree_that_is_not_there_as_a_value_error(tmp_path: Path) -> None:
    app, _ = an_app(tmp_path)

    with pytest.raises(ValueError, match="check.run needs an existing absolute worktree directory"):
        WorkflowControllerSteps(app.workflow).check(tmp_path / "nowhere", Checker(commands=[a_checker(tmp_path, "clean")]))
```

- [ ] **Step 7: Run them to verify they fail**

Run: `uv run pytest tests/acceptance/test_composition.py -q -k "runs_steps_adapter"`
Expected: the four new tests FAIL with `AttributeError: 'WorkflowControllerSteps' object has no attribute 'check'`;
the three existing `runs_steps_adapter` tests pass.

- [ ] **Step 8: Implement `WorkflowControllerSteps.check`**

In `unlit/bootstrap/workflow_controller_steps.py`:

Replace lines 1-10 (the imports before the `workflow.contract` import) with:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.contract import CheckConfig
from unlit.modules.runs.domain.errors import (
    CardStatusError,
    RepositoryBusyError,
    UnfinishedMergeError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge
```

In the `from unlit.modules.workflow.contract import (...)` block, add these names in alphabetical position:
`CheckUnrunnable` and `CheckWorktree` and `CheckWorktreeResult` after `CheckRefResult`, and `WorktreeChecked` after
`VerifySuiteResult` (before `WorktreeEnsured`), so the block reads:

```python
from unlit.modules.workflow.contract import (
    BoardFailed,
    CardStatusSet,
    CheckRef,
    CheckRefResult,
    CheckUnrunnable,
    CheckWorktree,
    CheckWorktreeResult,
    EnsureWorktree,
    EnsureWorktreeResult,
    GitFailed,
    GitRan,
    MergeInProgress,
    MergeTip,
    MergeTipResult,
    RefChecked,
    RefreshRepository,
    RefreshRepositoryResult,
    RepositoryBusy,
    RepositoryRefreshed,
    RunGit,
    RunGitResult,
    SetCardStatus,
    SetCardStatusResult,
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    TipMerged,
    VerifySuite,
    VerifySuiteResult,
    WorktreeChecked,
    WorktreeEnsured,
)
```

(If `ruff check` orders them differently, run `uv run ruff check --fix` on this file and keep its order.)

In `_Workflow`, add after `verify_suite` (one blank line before):

```python
    def check_worktree(self, cmd: CheckWorktree) -> CheckWorktreeResult: ...
```

Replace the class docstring of `WorkflowControllerSteps` with:

```python
    """`WorkflowSteps` over the `workflow` module's controller, called in-process: a refusal before anything runs is a
    `ValueError`, a failed step a `WorkflowStepError` (`RepositoryBusyError` for a lock wait that ran out), each with
    the workflow's message; a checker that could not run is the verdict `broken`, never an error."""
```

Insert after `verify_suite` (one blank line before and after):

```python
    def check(self, worktree: Path, checks: CheckConfig) -> CheckVerdict:
        match self._workflow.check_worktree(CheckWorktree(worktree, tuple(checks.commands), tuple(checks.protected))):
            case WorktreeChecked(report):
                return CheckVerdict("clean" if report["clean"] else "findings", report)
            case CheckUnrunnable(message):
                return CheckVerdict("broken", None, message)
            case StepRefused(message):
                raise ValueError(message)
```

- [ ] **Step 9: Run the acceptance tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_composition.py -q`
Expected: all pass.

- [ ] **Step 10: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports the new port method as having no caller in `runs`, stop and
report it (Global Constraints); do not add a caller.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/runs/application/ports/workflow_steps.py tests/fakes/fake_workflow_steps.py \
  unlit/bootstrap/workflow_controller_steps.py tests/modules/runs/application/ports/test_workflow_steps.py \
  tests/acceptance/test_composition.py
git commit -m "runs: the steps port checks a worktree"
```

---

### Task 3: `SubtaskWalker.walk_repair`, its fake and `WorkflowSubtaskWalker.walk_repair`

**Files:**
- Modify: `unlit/modules/runs/application/ports/subtask_walker.py` (new method after `walk_task`, which ends at line 60)
- Modify: `tests/fakes/fake_subtask_walker.py` (docstring lines 12-20, `__init__` lines 22-33, new method after
  `walk_task`, which ends at line 67)
- Modify: `unlit/bootstrap/workflow_subtask_walker.py` (class docstring lines 34-37, new method after `walk_task`, which
  ends at line 101)
- Test: `tests/modules/runs/application/ports/test_subtask_walker.py` (append)
- Test: `tests/acceptance/test_composition.py` (two new script constants and four tests)

**Interfaces:**
- Consumes: `WalkEnd` (`unlit.modules.runs.domain.steps`); `SubtaskRun` (`unlit.modules.runs.domain.models`);
  `StopSignal` (`unlit.kernel.stop`); `WorkflowSubtaskWalker._walked` and its `_check_commands`, `_max_fixes`,
  `_protected`, `_place`, `_agents` (already in the class since 06.3.1); `WalkSubtask(workflow="repair", ...)` of
  `unlit.modules.workflow.contract`.
- Produces: `SubtaskWalker.walk_repair(self, *, story_id: str, subtask: SubtaskRun, repo_dir: Path, commands:
  tuple[str, ...], extra_context: Mapping[str, object], stop: StopSignal | None) -> WalkEnd`;
  `FakeSubtaskWalker(ends=(), journal=None, *, drives=(), repairs: Sequence[WalkEnd | Exception] = ())` with counter
  `walked_repairs` and journal tuple `("walk_repair", story_id, subtask, repo_dir, commands, dict(extra_context), stop)`;
  `WorkflowSubtaskWalker.walk_repair(...)`.

- [ ] **Step 1: Write the failing fake tests**

Append to `tests/modules/runs/application/ports/test_subtask_walker.py`:

```python


SEEDED = {"clean": False, "count": 1, "findings": [{"message": "the shim is untested"}], "detail": "1 finding(s)",
          "protected": {}}
RESEEDED = {"clean": False, "count": 2, "findings": [], "detail": "2 finding(s)", "protected": {}}
CAPPED = WalkEnd("escalated", "recheck", "1 finding(s) from the check:\n- the shim is untested")


def walk_repair(port: SubtaskWalker, report: dict[str, object], stop: StopSignal | None = STOP) -> WalkEnd:
    return port.walk_repair(
        story_id="bases", subtask=SUBTASK, repo_dir=REPO, commands=("pytest",), extra_context={"check": report},
        stop=stop,
    )


def test_repair_walks_answer_their_ends_in_order_and_are_journalled():
    journal: list[tuple] = []
    port = FakeSubtaskWalker(journal=journal, repairs=[WalkEnd("done"), CAPPED])

    answers = (walk_repair(port, SEEDED), walk_repair(port, RESEEDED, None))

    assert (answers, journal, port.walked_repairs) == (
        (WalkEnd("done"), CAPPED),
        [
            ("walk_repair", "bases", SUBTASK, REPO, ("pytest",), {"check": SEEDED}, STOP),
            ("walk_repair", "bases", SUBTASK, REPO, ("pytest",), {"check": RESEEDED}, None),
        ],
        2,
    )


def test_repair_walks_are_consumed_apart_from_integrate_walks_and_task_drives():
    port = FakeSubtaskWalker([WalkEnd("escalated", "verify", "red")], drives=[SubtaskDrive("done")], repairs=[CAPPED])

    answers = (walk_repair(port, SEEDED), walk(port, "m7/b"), walk_task(port))

    assert (answers, port.walked, port.walked_tasks, port.walked_repairs) == (
        (CAPPED, WalkEnd("escalated", "verify", "red"), SubtaskDrive("done")), 1, 1, 1,
    )


@pytest.mark.parametrize("raised", [
    pytest.param(SubtaskWalkError("the repair workflow needs a checker, and the walk was given none"), id="a refused walk"),
    pytest.param(RecordsRefusedError("StoreBusyError", "record_attempt: the database stayed busy or locked"),
                 id="a busy journal"),
])
def test_a_scripted_repair_exception_is_raised(raised):
    port = FakeSubtaskWalker(repairs=[raised])

    with pytest.raises(type(raised)) as caught:
        walk_repair(port, SEEDED)

    assert (caught.value, len(port.journal)) == (raised, 1)


def test_a_repair_walk_past_the_last_end_is_a_bug_of_the_test():
    port = FakeSubtaskWalker(repairs=[WalkEnd("done")])
    walk_repair(port, SEEDED)

    with pytest.raises(LookupError) as raised:
        walk_repair(port, SEEDED)

    assert str(raised.value) == "no walk end scripted for repair walk 2"


def test_a_fake_scripted_for_integrate_walks_only_hands_a_repair_walk_no_integrate_end():
    port = FakeSubtaskWalker([WalkEnd("done")])

    with pytest.raises(LookupError) as raised:
        walk_repair(port, SEEDED)

    assert (str(raised.value), walk(port, "m7/b")) == ("no walk end scripted for repair walk 1", WalkEnd("done"))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_walker.py -q`
Expected: the six new test cases FAIL, with `TypeError: FakeSubtaskWalker.__init__() got an unexpected keyword
argument 'repairs'` or, for the last one, `AttributeError: 'FakeSubtaskWalker' object has no attribute 'walk_repair'`;
every earlier test passes.

- [ ] **Step 3: Add `walk_repair` to the port**

In `unlit/modules/runs/application/ports/subtask_walker.py`, insert after `walk_task` (after its `...` on line 60, one
blank line before):

```python

    def walk_repair(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
    ) -> WalkEnd:
        """Walk `subtask` of story `story_id` through the `repair` workflow (`fix`, then `recheck`, capped at the run's
        `max_fixes`) from its first phase to an end, and say how it ended. The walk is never resumed and carries the
        run's checker.

        `commands` are the verification commands; `extra_context` holds more binding keys, the report to repair from
        under `check`; `stop` is the walk's only stop, or `None`. Raises `SubtaskWalkError`, its message the workflow's,
        when the workflow refused the walk, a run with no checker among them; `RecordsRefusedError` with kind
        `StoreBusyError`, its message the store's, when a journal write gave up.
        """
        ...
```

- [ ] **Step 4: Add `walk_repair` to the fake**

In `tests/fakes/fake_subtask_walker.py`:

Replace the class docstring (lines 12-20) with:

```python
    """`SubtaskWalker` answering each integrate walk with the next of `ends`, each task walk with the next of `drives`
    and each repair walk with the next of `repairs`, raising the answer when it is an exception.

    Each `walk_integrate` first appends `("walk_integrate", story_id, subtask, repo_dir, commands, dict(extra_context),
    stop, resume_from)`, each `walk_task` `("walk_task", story_id, subtask, repo_dir, commands, card, parent_story,
    dict(extra_context), stop, resume_from)` and each `walk_repair` `("walk_repair", story_id, subtask, repo_dir,
    commands, dict(extra_context), stop)` to `journal` (the list given, kept as that very object, else a new list).
    The three sequences are consumed apart; `walked`, `walked_tasks` and `walked_repairs` count the walks of each kind.
    A walk past the last answer of its sequence raises `LookupError`, a bug of the test.
    """
```

Replace `__init__` (lines 22-33) with:

```python
    def __init__(
        self,
        ends: Sequence[WalkEnd | Exception] = (),
        journal: list[tuple] | None = None,
        *,
        drives: Sequence[SubtaskDrive | Exception] = (),
        repairs: Sequence[WalkEnd | Exception] = (),
    ) -> None:
        self.ends = list(ends)
        self.drives = list(drives)
        self.repairs = list(repairs)
        self.journal: list[tuple] = journal if journal is not None else []
        self.walked = 0
        self.walked_tasks = 0
        self.walked_repairs = 0
```

Insert after `walk_task` (after line 67, one blank line before, two blank lines before `def scripted`):

```python

    def walk_repair(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
    ) -> WalkEnd:
        self.journal.append(("walk_repair", story_id, subtask, repo_dir, commands, dict(extra_context), stop))
        self.walked_repairs += 1
        return scripted(self.repairs, self.walked_repairs, f"no walk end scripted for repair walk {self.walked_repairs}")
```

- [ ] **Step 5: Run the fake tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/ports/test_subtask_walker.py tests/modules/runs/application/services/test_milestone_engine_service.py -q`
Expected: all pass (the second file proves `HeldMerge` and `Resolving` still work).

- [ ] **Step 6: Write the failing acceptance tests**

In `tests/acceptance/test_composition.py`, after the `Checker` class added in Task 2, add the two scripts:

```python


_RECORDED_REPAIR = textwrap.dedent(
    """
    import json
    import sys
    from pathlib import Path
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.kernel.stop import StopSignal
    from unlit.modules.runs.contract import CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.workflow.contract import WalkRefused
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    repo = Path(sys.argv[1])


    class Recording:
        def __init__(self):
            self.commands = []

        def walk_subtask(self, cmd):
            self.commands.append(cmd)
            return WalkRefused(None, "recorded")


    run = Run(
        id="20261208T090000Z-c2c2c2c2", workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
        status="started", started_at="2026-12-08T09:00:00Z",
        config=RunConfig(check=CheckConfig(commands=["chk --all"], max_fixes=3, protected=["architecture/"])),
    )
    workflow, stop, seeded = Recording(), StopSignal(), {"clean": False, "count": 1}
    try:
        WorkflowSubtaskWalker(workflow, run, repo.parent / "run").walk_repair(
            story_id=STORY,
            subtask=SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=repo.parent / "wt"),
            repo_dir=repo, commands=("pytest -q",), extra_context={"check": seeded}, stop=stop,
        )
        refused = None
    except Exception as error:
        refused = [type(error).__name__, str(error)]
    cmd = workflow.commands[0]
    print(json.dumps({
        "refused": refused,
        "walks": len(workflow.commands),
        "workflow": cmd.workflow,
        "story_id": cmd.story_id,
        "commands": list(cmd.commands),
        "check_commands": list(cmd.check_commands),
        "max_fixes": cmd.max_fixes,
        "protected": list(cmd.protected),
        "resume_from": cmd.resume_from,
        "card": cmd.card,
        "parent_story": cmd.parent_story,
        "seeded": cmd.extra_context["check"],
        "same_stop": cmd.stop is stop,
    }), flush=True)
    """
)

_REPAIR_WALK = _APP + textwrap.dedent(
    """
    from unlit.bootstrap.workflow_subtask_walker import WorkflowSubtaskWalker
    from unlit.modules.runs.contract import CheckConfig, Run, RunConfig, SubtaskRun
    from unlit.modules.runstore.contract import HoldRun, RecordRun, RecordStory, RecordSubtaskRow, ReleaseRun, RunHeld
    from unlit.modules.runstore.domain.store_layout import StoreLayout
    STORY, CARD = "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30", "6215a331-2bbe-4093-b12c-242769c5049a"
    MARKER = "the shim at shim.py is untested, marker 7f3a"
    repo, run_id, worktree, mode = Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]), sys.argv[5]
    check = None if mode == "unchecked" else CheckConfig(commands=["chk"])
    extra = {"check": {
        "clean": False,
        "count": 1,
        "findings": [{"command": "chk", "message": MARKER, "file": None, "line": None, "rule": None, "fix": None,
                      "hint": None}],
        "detail": "1 finding(s) from the check:\\n- " + MARKER,
        "protected": {},
    }}
    if mode == "reserved":
        extra["branch"] = "m6/elsewhere"
    held = app.runstore.hold_run(HoldRun(repo, run_id))
    assert isinstance(held, RunHeld)
    folder = StoreLayout(app.settings.data_dir).run_path(run_id)
    run = Run(
        id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m6",
        status="started", started_at="2026-12-08T09:00:00Z", config=RunConfig(check=check),
    )
    ended, raised = None, None
    try:
        app.runstore.record_run(RecordRun({
            "id": run_id, "workflow": "task", "repo_dir": str(repo), "base_branch": "main", "branch_prefix": "m6",
            "status": "started", "started_at": "2026-12-08T09:00:00Z",
        }))
        app.runstore.record_story(
            RecordStory({"card_id": STORY, "title": "Story", "level": 0, "status": "started"})
        )
        app.runstore.record_subtask_row(RecordSubtaskRow(STORY, {
            "card_id": CARD, "branch": "m6/" + CARD[:8], "base_branch": "main", "status": "started",
        }))
        try:
            end = WorkflowSubtaskWalker(app.workflow, run, folder).walk_repair(
                story_id=STORY,
                subtask=SubtaskRun(card_id=CARD, branch="m6/" + CARD[:8], base_branch="main", worktree_path=worktree),
                repo_dir=repo,
                commands=("git rev-parse --verify HEAD",),
                extra_context=extra,
                stop=None,
            )
            ended = [end.status, end.failed_phase]
        except Exception as error:
            raised = [type(error).__name__, str(error)]
    finally:
        app.runstore.release_run(ReleaseRun(held.token))
    prompts = [each.read_text(encoding="utf-8") for each in sorted(folder.rglob("prompt.txt"))]
    print(json.dumps({"ended": ended, "raised": raised, "marked": any(MARKER in each for each in prompts)}), flush=True)
    """
)
```

Note the `"\\n"` inside the script string: the outer `textwrap.dedent("""...""")` is a normal string, so `\\n` puts
the two characters `\n` into the script, which Python then reads as a newline escape.

Append at the end of the file:

```python


REPAIR_REFUSED = "the repair workflow needs a checker, and the walk was given none"


def a_repair_walk(tmp_path: Path, run_id: str, mode: str) -> dict[str, object]:
    repo = a_repository(tmp_path)
    worktree = tmp_path / "wt"
    git(repo, "worktree", "add", "-b", "m6/6215a331", str(worktree), "main")
    return json.loads(finished(child(
        _REPAIR_WALK, str(tmp_path / "data"), str(repo), run_id, str(worktree), mode,
        env={"PATH": a_stand_in_path(tmp_path)},
    )))


def test_a_repair_walk_carries_the_run_s_checker_and_the_seeded_report_and_is_never_resumed(tmp_path: Path) -> None:
    walked = json.loads(finished(child(_RECORDED_REPAIR, str(tmp_path / "repo"))))

    assert walked == {
        "refused": ["SubtaskWalkError", "recorded"],
        "walks": 1,
        "workflow": "repair",
        "story_id": "0b1f5c7e-3a52-4d6a-9c41-7e2d8f9a1b30",
        "commands": ["pytest -q"],
        "check_commands": ["chk --all"],
        "max_fixes": 3,
        "protected": ["architecture/"],
        "resume_from": None,
        "card": None,
        "parent_story": None,
        "seeded": {"clean": False, "count": 1},
        "same_stop": True,
    }


def test_a_repair_walk_walks_the_repair_workflow_from_the_seeded_report(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a3a3a3a3", "checked")

    assert walked == {"ended": ["escalated", "fix"], "raised": None, "marked": True}


def test_a_repair_walk_of_a_run_with_no_checker_is_refused_by_the_workflow(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a4a4a4a4", "unchecked")

    assert walked == {"ended": None, "raised": ["SubtaskWalkError", REPAIR_REFUSED], "marked": False}


def test_a_repair_walk_given_a_reserved_key_is_refused_by_the_workflow(tmp_path: Path) -> None:
    walked = a_repair_walk(tmp_path, "20261208T090000Z-a5a5a5a5", "reserved")
    raised = walked["raised"]

    assert isinstance(raised, list)
    assert (walked["ended"], raised[0], raised[1].startswith("extra_context supplies 'branch', which the engine owns")) == (
        None, "SubtaskWalkError", True,
    ), raised
```

Why the checked walk ends at `fix`: the stand-in `claude` of `a_stand_in_path` exits 0 and writes no result file, so
the `fix` phase's two attempts both end `harness_error` and the walk escalates at `fix` before `recheck`; the checker
command `chk` never runs. Each attempt's `prompt.txt` lands under the run folder (`<run>/<card>/fix.1/prompt.txt`,
`fix.2/prompt.txt`) and holds the seeded finding's message. This was confirmed against the real app before the plan was
written.

- [ ] **Step 7: Run them to verify they fail**

Run: `uv run pytest tests/acceptance/test_composition.py -q -k "repair_walk"`
Expected: the four new tests FAIL at `assert process.returncode == 0`, the child's stderr ending in
`AttributeError: 'WorkflowSubtaskWalker' object has no attribute 'walk_repair'`.

- [ ] **Step 8: Implement `WorkflowSubtaskWalker.walk_repair`**

In `unlit/bootstrap/workflow_subtask_walker.py`, replace the class docstring (lines 34-37) with:

```python
    """`SubtaskWalker` over the `workflow` module's controller, bound to the run `run` whose folder is `folder`: every
    walk records into that run and runs its agents with `run.config`'s launcher, harness map, timeouts and limit wait.
    Every `task` and `repair` walk carries `run.config.check` as its checker: its commands, its `max_fixes` and its
    protected paths; with no checker, and on every `integrate` walk, the walk carries none, and the workflow refuses a
    `repair` walk that carries none. A `repair` walk always starts at its first phase."""
```

Insert after `walk_task` (after line 101, one blank line before, before `def _walked`):

```python

    def walk_repair(
        self,
        *,
        story_id: str,
        subtask: SubtaskRun,
        repo_dir: Path,
        commands: tuple[str, ...],
        extra_context: Mapping[str, object],
        stop: StopSignal | None,
    ) -> WalkEnd:
        summary = self._walked(WalkSubtask(
            workflow="repair", story_id=story_id, subtask=subtask, repo_dir=repo_dir, run=self._place,
            agents=self._agents, commands=commands, extra_context=extra_context, stop=stop, resume_from=None,
            check_commands=self._check_commands, max_fixes=self._max_fixes, protected=self._protected,
        ))
        return WalkEnd(summary.status, summary.failed_phase, summary.detail)
```

No import changes: `Mapping`, `Path`, `StopSignal`, `SubtaskRun`, `WalkEnd` and `WalkSubtask` are already imported.

- [ ] **Step 9: Run the acceptance tests to verify they pass**

Run: `uv run pytest tests/acceptance/test_composition.py -q`
Expected: all pass, `test_a_task_walk_carries_the_run_s_checker_and_an_integrate_walk_carries_none` unchanged and green.

- [ ] **Step 10: Check the constraints by search**

Run: `grep -rn "xarch" unlit/ ; git diff --stat HEAD -- tests/scenario unlit/bootstrap/app.py`
Expected: no output from either.

- [ ] **Step 11: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports either new port method as having no caller in `runs`, stop and
report it (Global Constraints); do not add a caller.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runs/application/ports/subtask_walker.py tests/fakes/fake_subtask_walker.py \
  unlit/bootstrap/workflow_subtask_walker.py tests/modules/runs/application/ports/test_subtask_walker.py \
  tests/acceptance/test_composition.py
git commit -m "runs: the walker walks a subtask's repair"
```

---

## Spec coverage

| Spec | Task |
|---|---|
| §3.1 `CheckVerdict`, defaults, frozen, by value, order `kind, report, detail` | 1 |
| §3.2 `check`: clean / findings / broken / refused; `max_fixes` unused; report untouched; class docstring reworded | 2 |
| §3.3 `walk_repair`: `repair` workflow, never resumed, run's checker, `extra_context` untouched, no card, `WalkEnd`, `SubtaskWalkError`, `RecordsRefusedError` | 3 |
| §3.4 fakes: `checked`, `repairs`, `walked_repairs`, journal tuples, `LookupError` text, docstrings; `HeldMerge` / `Resolving` keep working | 2, 3 |
| §3.5 nothing else changes; the existing checked-walks test untouched | 3 (Steps 9-10) |
| §4 every named test | 1, 2, 3 (the `check` acceptance tests hand a `Checker` record; see the note above) |
| §5 error paths: worktree refused, broken, no checker, reserved key, busy journal (fake), unscripted repair | 2, 3 |
| §6 files, no new file, `app.py` unchanged | all |
| §7 constraints and gates | every task's gate step |
<!-- task-pipeline: validated -->
