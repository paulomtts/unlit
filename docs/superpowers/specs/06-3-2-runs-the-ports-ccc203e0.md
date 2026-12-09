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
