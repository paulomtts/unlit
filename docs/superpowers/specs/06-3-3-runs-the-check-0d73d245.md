# 06.3.3 runs: the check after Integrate

Card `0d73d245`, subtask of story S3 "Runs drive the checker" (`49f241f5`), blocked by `ccc203e0` (06.3.2, the ports).

Parent spec: `git show m06-spec:docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` (below, "the
parent"). Plan: `git show m06-spec:docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`, its part
`## 06.3.2 runs: the check after Integrate` (plan lines 245-265). The plan numbers this card 06.3.2 and the acceptance
test 06.3.3; the board numbers this card 06.3.3. This card is the plan's 06.3.2 minus the ports, fakes and
`bootstrap/` methods, which card 06.3.2 on the board (commits `0126ef5c`, `37e1b94b`, `d17ce772`) already delivered.

## 1. Intent

A milestone run whose run row carries a checker (`config.check` is a `CheckConfig`) checks the integrated branch once,
after the last story tip is merged and before the final verification. Findings are handed to the fixer by walking the
`repair` workflow; a branch the fixer cannot clear, or a checker that cannot run, escalates the run at Integrate. A run
with no checker makes exactly the calls it makes today.

## 2. What exists today (read in the code)

| Fact | Where |
|---|---|
| `IntegrationService.integrate(stories, *, repo_dir, base_branch, branch_prefix, commands, allow_no_verification, stop=None)` merges every tip, walks the resolver for a conflict, then calls `final_verification_failure(worktree, steps.verify_suite(...))` | `unlit/modules/runs/application/services/integration_service.py:32-97` |
| `recorded` tracks whether the story `integrate` was recorded `started`; `_escalate` re-records it `escalated` when it was; success re-records it `done` when it was | same file, `:63`, `:77-79`, `:95-102` |
| `integrate_story`, `integrate_subtask`, `integrate_resolver_detail`, `final_verification_failure` | `unlit/modules/runs/application/logic/milestone_integration.py` |
| `WorkflowSteps.check(worktree, checks: CheckConfig) -> CheckVerdict`; `ValueError` on a refusal, nothing ran | `application/ports/workflow_steps.py:66-77` |
| `SubtaskWalker.walk_repair(*, story_id, subtask, repo_dir, commands, extra_context, stop: StopSignal \| None) -> WalkEnd`; no `resume_from` parameter (the walk is never resumed); raises `SubtaskWalkError`, `RecordsRefusedError` | `application/ports/subtask_walker.py:62-81` |
| `CheckVerdict(kind: "clean" \| "findings" \| "broken", report, detail)`; `WalkEnd(status, failed_phase, detail)` | `unlit/modules/runs/domain/steps.py:26-44` |
| `gate_context(commands, allow_no_verification)`: `suite_cmds`, `allow_no_verification`, `caller_provided` (`False`), `provided_verification` (`None`), in that order | `application/logic/gate_context.py` |
| `resolver_context` = `merge_tip`, `conflict_files`, then `gate_context`'s four keys | `application/logic/merged_base.py:35-38` |
| The engine calls `integration.integrate(...)` with no `checks` | `application/services/milestone_engine_service.py:231-235` |
| `FakeWorkflowSteps(checked=CheckVerdict("clean"))` journals `("check", worktree, checks)`; a scripted exception is raised | `tests/fakes/fake_workflow_steps.py:32,88-90` |
| `FakeSubtaskWalker(repairs=[...])` journals `("walk_repair", story_id, subtask, repo_dir, commands, dict(extra_context), stop)` | `tests/fakes/fake_subtask_walker.py:73-85` |

Where the parent and the code differ: the parent (section 8, line 300) writes `resume_from=None` for the repair walk;
the port has no such parameter, the adapter never resumes. The code wins: the call passes no `resume_from`.

## 3. Behavior

Inherited: the parent, section 8 (lines 287-306), and section 9, first bullet (lines 325-327). Section 12, row 12
(line 397) settles: the check is called, before the final verification; the fixer is walked only on findings; the suite
runs once, after.

### 3.1 The new logic (pure, `application/logic/milestone_integration.py`)

- `check_subtask(branch: str, base_branch: str, worktree: Path) -> SubtaskRun`: card id `"check"`, `branch`,
  `base_branch`, status `"started"`, `worktree_path=worktree` (parent, section 8, item 4, line 298-299).
- `check_broken_detail(worktree: Path, message: str) -> str`, exactly
  `the check of the integrated branch could not run in <worktree>: <message>` (parent, section 8, item 3, lines 296-297).
- `check_repair_detail(branch: str, worktree: Path, end: WalkEnd) -> str`, exactly
  `the fixer did not clear the check of <branch>: phase <failed phase> ended <status> (<detail>). The branch and worktree are left as they are in <worktree>; a human must fix what the check reports there, then relaunch.`
  (parent, section 8, item 4, lines 301-303). The phase is written as `repr` (`phase 'recheck'`), as
  `integrate_resolver_detail` writes it; `end.detail` is written as `str`. The parent does not say whether the phase is
  quoted; this spec settles it on the sibling's form, the docstring says so, and the unit test pins the whole string.

### 3.2 `IntegrationService.integrate`

New keyword argument `checks: CheckConfig | None = None` (parent, section 8, line 289).

- **`checks is None`:** every call, record and answer is what it is today. No `check` call is made.
- **`checks` set:** after the merge loop ends without an escalation, and before `verify_suite`, one call
  `steps.check(worktree, checks)`. Then, by the verdict's `kind`:
  1. `clean`: nothing is recorded, nothing is walked; the final verification runs as today.
  2. `broken`: answer `IntegrateEscalation(None, (), check_broken_detail(worktree, verdict.detail))`; when the story
     `integrate` was recorded earlier in the call (a resolved conflict), it is re-recorded `escalated` first, as every
     escalation does. `verify_suite` is not called.
  3. `findings`:
     - the story `integrate` is recorded `started` only if this call has not recorded it already (one `started`
       record per call, whether a resolver ran or not);
     - the subtask `check_subtask(branch, base_branch, worktree)` is recorded under the story `integrate`;
     - `walker.walk_repair(story_id="integrate", subtask=<that subtask>, repo_dir=repo_dir, commands=<the suite as a
       tuple>, extra_context={"check": verdict.report, **gate_context(suite, allow_no_verification)}, stop=stop)`.
       The context's keys, in order: `check`, `suite_cmds`, `allow_no_verification`, `caller_provided`,
       `provided_verification` ("what the resolver's walk gets for the suite", the card).
     - an end whose status is not `done` (`escalated` or `stopped`): the story `integrate` is re-recorded `escalated`,
       and the answer is `IntegrateEscalation(None, (), check_repair_detail(branch, worktree, end))`. `verify_suite`
       is not called.
     - an end `done`: the final verification runs, unchanged. Its success re-records the story `integrate` `done`; its
       failure re-records it `escalated` and escalates with today's text.
- An escalation of this step names no story (`story_id` is `None`) and no files.
- Errors propagate untouched, as for every other step: `ValueError` from `check` (nothing walked, nothing verified);
  `SubtaskWalkError` and `RecordsRefusedError` from `walk_repair`. None of them re-records the story.
- The check runs only when the merge loop reached its end; an escalation before it (missing tip, unfinished merge,
  resolver not done) makes no `check` call.
- `integrate`'s docstring states the step: when it runs, the three verdicts, the repair walk's binding keys and its
  `stop`, the one `started` record, the escalations' texts naming no story, the errors that propagate. The class
  docstring adds that a configured checker checks the integrated branch before it is verified.

### 3.3 `MilestoneEngineService.run`

The call of `integration.integrate` adds `checks=pre.run_record.config.check`. Nothing else in the engine changes: no
constructor argument, no payload, no event. A run row without a checker passes `None`, so the call makes no `check`.
The docstring of `run` says that Integrate is given the run row's checker (`pre.run_record.config.check`).

## 4. Tests (written first; each red for the right reason before its code)

**Before any production change**, in `tests/modules/runs/application/services/test_integration_service.py`:
`test_without_a_checker_integrate_makes_the_calls_it_made`. Tier: integration (a service over fakes, the tier of its
folder). It pins the whole shared journal of the fakes, exactly, for (a) `PAIR` with clean merges: `[*BOTH, verify()]`
and an `IntegrateSuccess`; (b) `PAIR` with `TIP_B` conflicting and the resolver `done`:
`[*RESOLVED_B, verify(), story("done")]`. It passes before the change and still passes after it, with `checks` not
given. It is the pin of the parent's section 9, first bullet ("Integrate makes the calls it makes today").

Then, in the same file, all integration tier over `FakeWorkflowSteps`, `FakeSubtaskWalker`, `FakeRunRecords`; `Given`
and `integrated` gain `checked` (default `CheckVerdict("clean")`) and `repairs` (default `()`), passed to the fakes;
no existing row changes. A module constant `CHECKS = CheckConfig(commands=["checker"])`; a report constant `REPORT`;
journal helpers `check()`, `recorded_check()` and `repair()` built from literal values (no call of production code in
an expectation):

| Test | Given | Answer | Journal pinned whole |
|---|---|---|---|
| `test_a_clean_check_records_nothing_and_verifies` | `PAIR`, clean merges, `checks=CHECKS`, verdict clean | `IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ())` | `[*BOTH, check(), verify()]` |
| `test_findings_walk_the_repair_then_verify` | findings with `REPORT`, repair `done` | `IntegrateSuccess` | `[*BOTH, check(), story(), recorded_check(), repair(), verify(), story("done")]`; `repair()`'s context is `{"check": REPORT, "suite_cmds": ["uv run pytest"], "allow_no_verification": False, "caller_provided": False, "provided_verification": None}` and its `stop` is `None` |
| `test_a_repair_that_does_not_finish_escalates_naming_no_story` | parametrized: repair `WalkEnd("escalated", "recheck", "1 finding(s) from the check")` and `WalkEnd("stopped", "fix", "stopped before fix")` | `IntegrateEscalation(None, (), <whole literal text>)` | `[*BOTH, check(), story(), recorded_check(), repair(), story("escalated")]`, no `verify_suite` |
| `test_a_broken_checker_escalates` | verdict `broken`, detail `"checker: command not found"` | `IntegrateEscalation(None, (), f"the check of the integrated branch could not run in {WT}: checker: command not found")` | `[*BOTH, check()]`; nothing recorded, no walk, no verify |
| `test_the_check_runs_after_the_last_merge_and_before_the_verification` | `CENSUS`, clean merges, clean check | success | the index of `check` is after the last `merge_tip` and before `verify_suite`, and it appears once; also a missing tip and an unfinished merge make no `check` call |
| `test_a_repair_after_a_conflict_records_the_integrate_story_once` | `TIP_B` conflicts, resolver `done`, findings, repair `done` | `IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,))` | `[*RESOLVED_B, check(), recorded_check(), repair(), verify(), story("done")]`: one `story()` |

Also in this file: a `ValueError` scripted as `checked` propagates with its message, the journal ending at `check()`
(Review Focus 3); a failing final verification after a `done` repair re-records `escalated` once and answers today's
`FAILED` text (Review Focus 2); a run with `allow_no_verification=True` and empty commands hands those values to the
repair context (Review Focus 4).

In `tests/modules/runs/application/logic/test_milestone_integration.py` (unit tier: pure functions, the folder mirrors
`application/logic/`): `test_the_check_subtask_is_card_check_on_the_integration_branch`;
`test_the_check_broken_detail_is_whole`; `test_the_check_repair_detail_is_whole`, parametrized with ids over an
`escalated` end, a `stopped` end and `WalkEnd("stopped")` (phase and detail `None`; Review Focus 5), each the whole
literal string.

In `tests/modules/runs/application/services/test_milestone_engine_service.py` (integration tier, over `a_milestone_rig()`
of `story_rig.py`): `test_the_engine_hands_the_runs_checker_to_integrate`: a run of
`rig.milestone_preflight(checks=CheckConfig(commands=["c"]))` journals `("check", <integration worktree>, that config)`
once, after the merges and before `verify_suite`; and a run of `rig.milestone_preflight()` (no checker) journals no
`check`. The new test asserts that absence explicitly: no existing milestone row does (`CLEAN_ORDER` filters `check`
out). The rig needs no change: its integrations share `rig.steps`, whose check answers `clean`.

No acceptance or scenario test in this card.

## 5. Constraints

- A run with no checker behaves exactly as today (card, "first contract"; parent, lines 35-36 and 325-327).
- `unlit/bootstrap/` is not touched; no file under `tests/scenario/` is touched; the fakes need no change.
- `xarch` is not written under `unlit/`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No new refusal type, event kind, command, flag, exit code or payload key.
- `uv run xarch where <path>` before creating any file; this card creates none.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.
- The only existing test that may turn red is none: no constructor or table this card touches is pinned elsewhere. Any
  red existing test means something is wrong: stop and say so.

## 6. Out of scope

- A resumed repair walk (it is never resumed), the resolver's walks, the merged bases.
- Any file under `unlit/bootstrap/`; the ports and fakes (board card 06.3.2).
- The acceptance test `tests/acceptance/test_checker_loop.py` (plan's 06.3.3).
- `README.md` and `docs/project/engine-deviations.md` (plan's 06.3.4).
- Everything the parent's sections 12 and 13 put out of the milestone.

## 7. Review Focus (for the planner)

1. A repair after a resolved conflict must not record the story `integrate` `started` a second time.
2. A final verification that fails after a `done` repair must re-record the story `escalated` (the story was recorded
   by the check step, so `recorded` must be set there).
3. A checker that refuses (`ValueError`) propagates and is not turned into an escalation; nothing is verified.
4. The repair context carries the caller's `allow_no_verification` and commands, not fixed values.
5. A `WalkEnd` whose `failed_phase` or `detail` is `None` still formats (`phase None ended stopped (None)`), as the
   resolver's text does; no exception.
