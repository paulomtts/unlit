# 06.3.3 runs: the check after Integrate Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A milestone run whose run row carries a checker checks the integrated branch once, after the last merge and
before the final verification, hands findings to the fixer through the `repair` walk, and escalates at Integrate when
the fixer cannot clear them or the checker cannot run; a run with no checker makes exactly the calls it makes today.

**Architecture:** Three pure helpers in `application/logic/milestone_integration.py` build the `check` subtask and the
two escalation texts. `IntegrationService.integrate` gains `checks: CheckConfig | None = None` and, when set, calls
`WorkflowSteps.check` between the merge loop and `verify_suite`, walking `SubtaskWalker.walk_repair` on findings.
`MilestoneEngineService.run` passes `checks=pre.run_record.config.check`. Ports and fakes already exist (card 06.3.2).

**Tech Stack:** Python 3.13, pytest, ruff, `xarch` (architecture profile), `uv`.

**Spec:** `docs/superpowers/specs/06-3-3-runs-the-check-0d73d245.md` (reproduced in full below; executors read both).

---

## The spec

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

---

## Global Constraints

- A run with no checker behaves exactly as today: same calls, same records, same answers.
- `unlit/bootstrap/` is not touched; no file under `tests/scenario/` is touched; `tests/fakes/` needs no change.
- `xarch` is not written under `unlit/`.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract
  only (what a caller can rely on), never history, implementation or a comparison with `am`.
- No new refusal type, event kind, command, flag, exit code or payload key.
- This card creates no file; every change is to an existing file.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No existing test may turn red. If one does, stop and say so; never edit an existing test row to make it pass.
- Never loosen the profile, a guard, a gate or an existing test.
- Stop a stuck test with `timeout 300 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. A repair after a resolved conflict must not record the story `integrate` `started` a second time
   (pinned in Task 3 by `test_a_repair_after_a_conflict_records_the_integrate_story_once`).
2. A final verification that fails after a `done` repair must re-record the story `escalated` once
   (Task 3, `test_a_failing_verification_after_a_done_repair_re_records_the_story_escalated`).
3. A checker that refuses (`ValueError`) propagates, is not turned into an escalation, and nothing is walked or
   verified (Task 3, `test_a_refused_check_propagates_before_anything_is_walked_or_verified`).
4. The repair context carries the caller's `allow_no_verification` and commands, not fixed values
   (Task 3, `test_the_repair_is_given_the_callers_suite_and_opt_out`).
5. A `WalkEnd` whose `failed_phase` or `detail` is `None` still formats (`phase None ended stopped (None)`), no
   exception (Task 2, the `a bare stopped end` row of `test_the_check_repair_detail_is_whole`).

Also pinned, beyond the five: the repair walk is given the integration's `stop` (Task 3), a `SubtaskWalkError` from
the repair propagates and leaves the story `started` (Task 3), and an escalation before the last merge makes no `check`
call (Task 3).

## File map

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/milestone_integration.py` | modify | `check_subtask`, `check_broken_detail`, `check_repair_detail` (pure) |
| `unlit/modules/runs/application/services/integration_service.py` | modify | the check step in `integrate`, `checks` kwarg, `_record_walked` helper, docstrings |
| `unlit/modules/runs/application/services/milestone_engine_service.py` | modify | pass `checks=pre.run_record.config.check`; `run` docstring |
| `tests/modules/runs/application/logic/test_milestone_integration.py` | modify | unit tests of the three helpers |
| `tests/modules/runs/application/services/test_integration_service.py` | modify | baseline pin, then the check step's tests |
| `tests/modules/runs/application/services/test_milestone_engine_service.py` | modify | the engine hands the run's checker to Integrate |

---

### Task 1: Pin what Integrate does without a checker

This test is written **before any production change** and passes immediately: it is a characterization pin of the
parent spec's "Integrate makes the calls it makes today". It must still pass, unchanged, after Tasks 3 and 4.

**Files:**
- Test: `tests/modules/runs/application/services/test_integration_service.py` (append at the end of the file)

**Interfaces:**
- Consumes: the existing helpers of that file: `integrated(given, arguments)`, `Given`, `when(**changes)`, `story()`,
  `verify()`, `BOTH`, `RESOLVED_B`, `PAIR`, `CLEAN`, `CONFLICT`, `DONE`, `BRANCH`, `WT`, `A_ID`, `B_ID`, `TIP_A`, `TIP_B`.
- Produces: nothing new for later tasks.

- [ ] **Step 1: Write the pin**

Append to `tests/modules/runs/application/services/test_integration_service.py`:

```python
def test_without_a_checker_integrate_makes_the_calls_it_made():
    clean = integrated(Given(merges={TIP_A: CLEAN, TIP_B: CLEAN}), when(stories=PAIR))
    resolved = integrated(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE]), when(stories=PAIR))

    assert (clean, resolved) == (
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), [*BOTH, verify()]),
        (IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)), [*RESOLVED_B, verify(), story("done")]),
    )
```

- [ ] **Step 2: Run it; it passes before any production change**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_integration_service.py::test_without_a_checker_integrate_makes_the_calls_it_made -v`
Expected: PASS. (If it fails, the fakes or the service differ from what this plan read: stop and say so.)

- [ ] **Step 3: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 4: Commit**

```bash
git add tests/modules/runs/application/services/test_integration_service.py
git commit -m "tests: pin the calls Integrate makes without a checker"
```

---

### Task 2: The check's subtask and escalation texts (pure logic)

**Files:**
- Modify: `unlit/modules/runs/application/logic/milestone_integration.py` (append three functions after
  `integrate_resolver_detail`, which ends at line 34)
- Test: `tests/modules/runs/application/logic/test_milestone_integration.py`

**Interfaces:**
- Consumes: `SubtaskRun` from `unlit.modules.runs.domain.models` and `WalkEnd(status, failed_phase=None,
  detail=None)` from `unlit.modules.runs.domain.steps`, both already imported by the module. (`check_subtask` builds
  its `SubtaskRun` itself rather than forwarding to `integrate_subtask`: `xarch --strict` flags a function that only
  forwards.)
- Produces (used by Task 3):
  - `check_subtask(branch: str, base_branch: str, worktree: Path) -> SubtaskRun` — card id `"check"`, status `"started"`.
  - `check_broken_detail(worktree: Path, message: str) -> str`
  - `check_repair_detail(branch: str, worktree: Path, end: WalkEnd) -> str`

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/logic/test_milestone_integration.py`, replace the import block

```python
from unlit.modules.runs.application.logic.milestone_integration import (
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
)
```

with

```python
from unlit.modules.runs.application.logic.milestone_integration import (
    check_broken_detail,
    check_repair_detail,
    check_subtask,
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
)
```

and append at the end of the file:

```python
def test_the_check_subtask_is_card_check_on_the_integration_branch():
    assert check_subtask(BRANCH, "main", WT) == SubtaskRun(
        card_id="check", branch=BRANCH, base_branch="main", status="started", worktree_path=WT,
    )


def test_the_check_broken_detail_is_whole():
    assert check_broken_detail(WT, "checker: command not found") == (
        "the check of the integrated branch could not run in /w/repo/.claude/worktrees/m7-integrate:"
        " checker: command not found"
    )


@pytest.mark.parametrize("end, whole", [
    pytest.param(WalkEnd("escalated", "recheck", "1 finding(s) from the check"),
                 "the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated"
                 " (1 finding(s) from the check). The branch and worktree are left as they are in"
                 " /w/repo/.claude/worktrees/m7-integrate; a human must fix what the check reports there, then relaunch.",
                 id="an escalated repair"),
    pytest.param(WalkEnd("stopped", "fix", "stopped before fix"),
                 "the fixer did not clear the check of m7-integrate: phase 'fix' ended stopped (stopped before fix)."
                 " The branch and worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate; a human must"
                 " fix what the check reports there, then relaunch.",
                 id="a stopped repair"),
    pytest.param(WalkEnd("stopped"),
                 "the fixer did not clear the check of m7-integrate: phase None ended stopped (None). The branch and"
                 " worktree are left as they are in /w/repo/.claude/worktrees/m7-integrate; a human must fix what the"
                 " check reports there, then relaunch.",
                 id="a bare stopped end"),
])
def test_the_check_repair_detail_is_whole(end, whole):
    assert check_repair_detail(BRANCH, WT, end) == whole
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_milestone_integration.py -v`
Expected: collection ERROR, `ImportError: cannot import name 'check_broken_detail'` (the functions do not exist).

- [ ] **Step 3: Write the functions**

Append to `unlit/modules/runs/application/logic/milestone_integration.py`, after `integrate_resolver_detail` and
before `final_verification_failure` (order does not matter to the tests; keep the check helpers together):

```python
def check_subtask(branch: str, base_branch: str, worktree: Path) -> SubtaskRun:
    """The `started` subtask the fixer walks when the check of the integrated branch reports findings: card `check`, on
    `branch`, cut from `base_branch`, in `worktree`."""
    return SubtaskRun(card_id="check", branch=branch, base_branch=base_branch, status="started", worktree_path=worktree)


def check_broken_detail(worktree: Path, message: str) -> str:
    """Why a check of the integrated branch that could not run escalated: the worktree it was to run in and the
    checker's `message`."""
    return f"the check of the integrated branch could not run in {worktree}: {message}"


def check_repair_detail(branch: str, worktree: Path, end: WalkEnd) -> str:
    """Why a fixer that did not clear the check of `branch` escalated: the phase (as `repr`), the status and the detail
    (as `str`; a missing phase or detail is written `None`), and that a person fixes what the check reports in
    `worktree`, then relaunches."""
    return (
        f"the fixer did not clear the check of {branch}: phase {end.failed_phase!r} ended {end.status} ({end.detail})."
        f" The branch and worktree are left as they are in {worktree}; a human must fix what the check reports there,"
        " then relaunch."
    )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_milestone_integration.py -v`
Expected: all PASS (the five new cases and every existing one).

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. (`xarch --strict` may report the three functions as reached by no production caller until
Task 3; if it does, carry on to Task 3 before committing and commit Tasks 2 and 3 together. Do not silence the check.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/milestone_integration.py tests/modules/runs/application/logic/test_milestone_integration.py
git commit -m "runs: the subtask and the escalation texts of the check after Integrate"
```

---

### Task 3: `IntegrationService.integrate` checks the integrated branch

**Files:**
- Modify: `unlit/modules/runs/application/services/integration_service.py` (whole file shown below)
- Test: `tests/modules/runs/application/services/test_integration_service.py`

**Interfaces:**
- Consumes: Task 2's `check_subtask`, `check_broken_detail`, `check_repair_detail`;
  `gate_context(commands: Sequence[str], allow_no_verification: bool) -> dict[str, Any]` from
  `unlit.modules.runs.application.logic.gate_context`; `WorkflowSteps.check(worktree: Path, checks: CheckConfig) ->
  CheckVerdict`; `SubtaskWalker.walk_repair(*, story_id, subtask, repo_dir, commands, extra_context, stop) -> WalkEnd`
  (no `resume_from`); `CheckConfig` from `unlit.modules.runs.domain.models`; `CheckVerdict(kind, report=None,
  detail="")` from `unlit.modules.runs.domain.steps`.
- Produces (used by Task 4): `IntegrationService.integrate(stories, *, repo_dir, base_branch, branch_prefix, commands,
  allow_no_verification, stop=None, checks: CheckConfig | None = None)`.

- [ ] **Step 1: Extend the test scaffolding**

In `tests/modules/runs/application/services/test_integration_service.py`:

1. Replace the imports

```python
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd
```

with

```python
from unlit.modules.runs.domain.models import CheckConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.steps import CheckVerdict, SuiteVerdict, TipMerge, WalkEnd
```

and add, just above `from unlit.modules.runs.application.services.integration_service import IntegrationService`:

```python
from unlit.kernel.stop import StopSignal
```

(Run `uv run ruff check --fix tests/modules/runs/application/services/test_integration_service.py` if `I001` reports
the order.)

2. After the `PARKED = (...)` constant, add:

```python
CHECKS = CheckConfig(commands=["checker"])
REPORT = {
    "clean": False, "count": 1, "findings": [{"file": "src/app.py", "line": 3, "message": "unused import"}], "detail": "",
    "protected": [],
}
FINDINGS = CheckVerdict("findings", REPORT)
CHECK_LEFT = f"The branch and worktree are left as they are in {WT}; a human must fix what the check reports there, then relaunch."
NOT_CLEARED = (
    f"the fixer did not clear the check of m7-integrate: phase 'recheck' ended escalated (1 finding(s) from the check)."
    f" {CHECK_LEFT}"
)
FIX_STOPPED = f"the fixer did not clear the check of m7-integrate: phase 'fix' ended stopped (stopped before fix). {CHECK_LEFT}"
```

3. Replace the `Given` dataclass with:

```python
@dataclass(frozen=True)
class Given:
    """The fakes' scripts: the tips that do not exist, each tip's merge, the walker's ends in order, the suite's
    verdict, the check's verdict and the repair walks' ends in order."""

    merges: Mapping[str, TipMerge | Exception] = field(default_factory=lambda: {TIP_A: CLEAN, TIP_B: CLEAN, TIP_C: CLEAN})
    ends: Sequence[WalkEnd | Exception] = ()
    verdict: SuiteVerdict | Exception = SuiteVerdict("verified")
    missing: tuple[str, ...] = ()
    checked: CheckVerdict | Exception = CheckVerdict("clean")
    repairs: Sequence[WalkEnd | Exception] = ()
```

4. After the `raised(...)` helper, add:

```python
def check() -> tuple:
    return ("check", WT, CHECKS)


def check_subtask_row() -> SubtaskRun:
    return SubtaskRun(card_id="check", branch=BRANCH, base_branch="main", status="started", worktree_path=WT)


def recorded_check() -> tuple:
    return ("record_subtask", "integrate", check_subtask_row())


def repair(commands: tuple[str, ...] = SUITE, allow: bool = False) -> tuple:
    context = {
        "check": REPORT, "suite_cmds": list(commands), "allow_no_verification": allow, "caller_provided": False,
        "provided_verification": None,
    }
    return ("walk_repair", "integrate", check_subtask_row(), REPO, commands, context, None)
```

5. Replace the body of `integrated` with:

```python
def integrated(given: Given, arguments: dict[str, object]) -> tuple[object, list[tuple]]:
    journal: list[tuple] = []
    refs = {tip: tip not in given.missing for tip in (TIP_A, TIP_B, TIP_C)}
    steps = FakeWorkflowSteps(
        refs=refs, merges=given.merges, verdict=given.verdict, checked=given.checked, journal=journal,
    )
    walker = FakeSubtaskWalker(given.ends, journal, repairs=given.repairs)
    service = IntegrationService(steps, walker, FakeRunRecords(journal, caller_holds=True))
    try:
        outcome: object = service.integrate(**arguments)
    except (ValueError, WorkflowStepError, SubtaskWalkError, CheckpointMismatchError) as error:
        outcome = raised(type(error), str(error))
    return outcome, journal
```

No existing row of `ROWS` changes. Run
`timeout 300 uv run pytest tests/modules/runs/application/services/test_integration_service.py -q` now: every existing
test, Task 1's pin included, still PASSES (the scaffolding only adds defaults).

- [ ] **Step 2: Write the failing tests of the check step**

Append to the same file:

```python
def test_a_clean_check_records_nothing_and_verifies():
    assert integrated(Given(), when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()), [*BOTH, check(), verify()],
    )


def test_findings_walk_the_repair_then_verify():
    given = Given(checked=FINDINGS, repairs=[DONE])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        [*BOTH, check(), story(), recorded_check(), repair(), verify(), story("done")],
    )


@pytest.mark.parametrize("end, detail", [
    pytest.param(WalkEnd("escalated", "recheck", "1 finding(s) from the check"), NOT_CLEARED, id="the fixer gave up"),
    pytest.param(WalkEnd("stopped", "fix", "stopped before fix"), FIX_STOPPED, id="the repair walk was stopped"),
])
def test_a_repair_that_does_not_finish_escalates_naming_no_story(end, detail):
    given = Given(checked=FINDINGS, repairs=[end])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), detail),
        [*BOTH, check(), story(), recorded_check(), repair(), story("escalated")],
    )


def test_a_broken_checker_escalates():
    given = Given(checked=CheckVerdict("broken", None, "checker: command not found"))

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), f"the check of the integrated branch could not run in {WT}: checker: command not found"),
        [*BOTH, check()],
    )


def test_the_check_runs_after_the_last_merge_and_before_the_verification():
    assert integrated(Given(), when(checks=CHECKS)) == (IntegrateSuccess(BRANCH, WT, ORDER, ()), [*ALL, check(), verify()])


@pytest.mark.parametrize("given, arguments, then, journal", [
    pytest.param(Given(missing=(TIP_A,)), when(checks=CHECKS),
                 IntegrateEscalation(A_ID, (), f"cannot integrate into m7-integrate: story tip {TIP_A} does not exist in {REPO}"),
                 exists(TIP_C, TIP_A, TIP_B), id="a missing tip"),
    pytest.param(Given(merges={TIP_C: UnfinishedMergeError(str(WT), UNFINISHED)}), when(checks=CHECKS),
                 IntegrateEscalation(C_ID, (), UNFINISHED), [*exists(TIP_C, TIP_A, TIP_B), merge(TIP_C)],
                 id="an unfinished merge"),
    pytest.param(Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[WalkEnd("escalated", "resolve", "MERGE_HEAD exists")]),
                 when(stories=PAIR, checks=CHECKS), IntegrateEscalation(B_ID, CONFLICT.files, GAVE_UP),
                 [*RESOLVED_B, story("escalated")], id="a resolver that did not finish"),
])
def test_an_escalation_before_the_merges_end_makes_no_check(given, arguments, then, journal):
    assert integrated(given, arguments) == (then, journal)


def test_a_repair_after_a_conflict_records_the_integrate_story_once():
    given = Given(merges={TIP_A: CLEAN, TIP_B: CONFLICT}, ends=[DONE], checked=FINDINGS, repairs=[DONE])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), (B_ID,)),
        [*RESOLVED_B, check(), recorded_check(), repair(), verify(), story("done")],
    )


def test_a_refused_check_propagates_before_anything_is_walked_or_verified():
    refusal = f"check needs an existing absolute worktree directory, got {WT!r}"

    assert integrated(Given(checked=ValueError(refusal)), when(stories=PAIR, checks=CHECKS)) == (
        raised(ValueError, refusal), [*BOTH, check()],
    )


def test_a_failing_verification_after_a_done_repair_re_records_the_story_escalated():
    given = Given(checked=FINDINGS, repairs=[DONE], verdict=SuiteVerdict("failed", RED))

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        IntegrateEscalation(None, (), FAILED),
        [*BOTH, check(), story(), recorded_check(), repair(), verify(), story("escalated")],
    )


def test_the_repair_is_given_the_callers_suite_and_opt_out():
    given = Given(checked=FINDINGS, repairs=[DONE])
    arguments = when(stories=PAIR, checks=CHECKS, commands=[], allow_no_verification=True)

    assert integrated(given, arguments) == (
        IntegrateSuccess(BRANCH, WT, (A_ID, B_ID), ()),
        [*BOTH, check(), story(), recorded_check(), repair((), True), verify((), True), story("done")],
    )


def test_a_repair_walk_error_propagates_and_leaves_the_story_started():
    given = Given(checked=FINDINGS, repairs=[SubtaskWalkError("the workflow refused the walk")])

    assert integrated(given, when(stories=PAIR, checks=CHECKS)) == (
        raised(SubtaskWalkError, "the workflow refused the walk"),
        [*BOTH, check(), story(), recorded_check(), repair()],
    )


def test_the_repair_walk_is_given_the_integrations_stop():
    stop = StopSignal()

    _, journal = integrated(Given(checked=FINDINGS, repairs=[DONE]), when(stories=PAIR, checks=CHECKS, stop=stop))

    walks = [entry for entry in journal if entry[0] == "walk_repair"]
    assert len(walks) == 1 and walks[0][-1] is stop
```

- [ ] **Step 3: Run them to see them fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_integration_service.py -q`
Expected: every new test FAILS with `TypeError: IntegrationService.integrate() got an unexpected keyword argument
'checks'`; every existing test and Task 1's pin PASS.

- [ ] **Step 4: Write the check step**

Replace the whole of `unlit/modules/runs/application/services/integration_service.py` with:

```python
from collections.abc import Iterable, Sequence
from pathlib import Path

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.gate_context import gate_context
from unlit.modules.runs.application.logic.integration_order import integration_branch, merge_order
from unlit.modules.runs.application.logic.merged_base import resolver_context
from unlit.modules.runs.application.logic.milestone_integration import (
    check_broken_detail,
    check_repair_detail,
    check_subtask,
    final_verification_failure,
    integrate_resolver_detail,
    integrate_story,
    integrate_subtask,
    missing_story_tips_detail,
)
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import UnfinishedMergeError
from unlit.modules.runs.domain.integration import INTEGRATE_STORY_ID, IntegrateEscalation, IntegrateSuccess
from unlit.modules.runs.domain.models import CheckConfig, SubtaskRun


class IntegrationService:
    """Folds every story tip of a milestone into one integration branch through the workflow, handing a conflicting tip
    to the `integrate` resolver under the story `integrate`; when a checker is configured, checks the integrated branch
    and hands its findings to the fixer; then verifies the integrated branch once."""

    def __init__(self, steps: WorkflowSteps, walker: SubtaskWalker, records: RunRecords) -> None:
        self._steps = steps
        self._walker = walker
        self._records = records

    def integrate(
        self,
        stories: Iterable[StoryPlan],
        *,
        repo_dir: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str],
        allow_no_verification: bool,
        stop: StopSignal | None = None,
        checks: CheckConfig | None = None,
    ) -> IntegrateSuccess | IntegrateEscalation:
        """Merge each story's tip into `<branch_prefix>-integrate`, in its worktree under `repo_dir`, in `merge_order`,
        check the branch when `checks` is given, then verify it once, and answer the outcome; a stop on the way is an
        `IntegrateEscalation`, never an exception.

        `repo_dir` relative raises `ValueError` before any step; `stories` is read once, and a story with no subtasks
        is left out. A story tip that does not exist escalates before anything is merged, naming the first such story
        in merge order and every missing tip. A merge already in progress in the worktree escalates naming its story,
        with the workflow's message, nothing walked. A conflicting tip is walked through the `integrate` resolver under
        the story `integrate` and a subtask named for the conflicting story (recorded before each walk); a walk that
        does not end `done` escalates naming the story and the unmerged files.

        With `checks` given and every tip merged, the worktree is checked once with `checks`, before the final
        verification; with `checks` `None` no check is made. A `clean` verdict records and walks nothing. A `broken`
        verdict escalates naming no story and no files, with `check_broken_detail`'s text, nothing verified. A
        `findings` verdict records the subtask `check` under the story `integrate` and walks it through the `repair`
        workflow, given the suite as a tuple, `stop`, and the binding keys `check` (the verdict's report),
        `suite_cmds`, `allow_no_verification`, `caller_provided` and `provided_verification`, in that order; a repair
        that does not end `done` escalates naming no story and no files, with `check_repair_detail`'s text, nothing
        verified; one that ends `done` goes on to the final verification.

        The story `integrate` is recorded `started` at most once per call, before the first walk, resolver or repair.
        The suite is verified once after the last tip and the check, even when nothing was merged; a `missing` or
        `failed` verdict escalates naming no story. Every escalation after the story `integrate` was recorded
        re-records it `escalated` first; a success re-records it `done`. Any other error a step raises propagates
        untouched, nothing walked or verified after it and the story not re-recorded: a `ValueError` from the check,
        a `SubtaskWalkError` or `RecordsRefusedError` from a walk among them. The base branch and the story branches
        are never written and nothing is pushed: every git write is `merge_tip`'s, the resolver's or the fixer's.
        Every resolver and repair walk is given `stop`, so aborting it kills the walk's agent and the walk's
        `asyncio.CancelledError` propagates.
        """
        branch = integration_branch(branch_prefix)
        worktree = worktree_for(repo_dir, branch)
        suite = tuple(commands)
        recorded = False
        merged: list[str] = []
        resolved: list[str] = []
        order = merge_order(stories, branch_prefix, base_branch)
        missing = [(story, tip) for story, tip in order if not self._steps.ref_exists(repo_dir, tip)]
        if missing:
            detail = missing_story_tips_detail(branch, [tip for _, tip in missing], repo_dir)
            return IntegrateEscalation(missing[0][0].id, (), detail)
        for story, tip in order:
            try:
                merge = self._steps.merge_tip(repo_dir, worktree, branch, base_branch, tip)
            except UnfinishedMergeError as error:
                return self._escalate(IntegrateEscalation(story.id, (), str(error)), branch, recorded)
            if merge.conflict:
                subtask = integrate_subtask(story.id, branch, base_branch, worktree)
                recorded = self._record_walked(branch, recorded, subtask)
                end = self._walker.walk_integrate(
                    story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                    extra_context=resolver_context(tip, merge.files, suite, allow_no_verification), stop=stop,
                    resume_from=None,
                )
                if end.status != "done":
                    detail = integrate_resolver_detail(tip, branch, worktree, end)
                    return self._escalate(IntegrateEscalation(story.id, merge.files, detail), branch, recorded)
                resolved.append(story.id)
            merged.append(story.id)
        if checks is not None:
            verdict = self._steps.check(worktree, checks)
            if verdict.kind == "broken":
                detail = check_broken_detail(worktree, verdict.detail)
                return self._escalate(IntegrateEscalation(None, (), detail), branch, recorded)
            if verdict.kind == "findings":
                subtask = check_subtask(branch, base_branch, worktree)
                recorded = self._record_walked(branch, recorded, subtask)
                end = self._walker.walk_repair(
                    story_id=INTEGRATE_STORY_ID, subtask=subtask, repo_dir=repo_dir, commands=suite,
                    extra_context={"check": verdict.report, **gate_context(suite, allow_no_verification)}, stop=stop,
                )
                if end.status != "done":
                    detail = check_repair_detail(branch, worktree, end)
                    return self._escalate(IntegrateEscalation(None, (), detail), branch, recorded)
        failure = final_verification_failure(worktree, self._steps.verify_suite(worktree, suite, allow_no_verification))
        if failure is not None:
            return self._escalate(IntegrateEscalation(None, (), failure), branch, recorded)
        if recorded:
            self._records.record_story(integrate_story(branch, "done"))
        return IntegrateSuccess(branch, worktree, tuple(merged), tuple(resolved))

    def _record_walked(self, branch: str, recorded: bool, subtask: SubtaskRun) -> bool:
        if not recorded:
            self._records.record_story(integrate_story(branch))
        self._records.record_subtask(INTEGRATE_STORY_ID, subtask)
        return True

    def _escalate(self, escalation: IntegrateEscalation, branch: str, recorded: bool) -> IntegrateEscalation:
        if recorded:
            self._records.record_story(integrate_story(branch, "escalated"))
        return escalation
```

Notes for the implementer:
- `_record_walked` replaces the conflict branch's inline "record the story if not yet, record the subtask" so the
  resolver and the repair share it; the journal order of the resolver path is unchanged (the subtask is built by a
  pure function, so building it before the story record changes no call). The existing `ROWS` prove this.
- The repair call passes no `resume_from`: the port has no such parameter.

- [ ] **Step 5: Run the file's tests to see them pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_integration_service.py tests/modules/runs/application/logic/test_milestone_integration.py -q`
Expected: all PASS, Task 1's pin and every existing row included.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` reports a violation, follow its `fix:` and `hint:` lines; never loosen the profile.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/integration_service.py tests/modules/runs/application/services/test_integration_service.py
git commit -m "runs: Integrate checks the integrated branch and walks the repair on findings"
```

(If Task 2 was held back for `xarch --strict`, add its two files to this commit.)

---

### Task 4: The engine hands the run's checker to Integrate

**Files:**
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py` (the `integration.integrate` call,
  around lines 231-235, and the `run` docstring, around lines 160-165)
- Test: `tests/modules/runs/application/services/test_milestone_engine_service.py`

**Interfaces:**
- Consumes: Task 3's `IntegrationService.integrate(..., checks: CheckConfig | None = None)`;
  `pre.run_record.config.check: CheckConfig | None`; the rig `a_milestone_rig()` and its
  `milestone_preflight(**overrides)` (passes `checks=` through to `MilestonePreflightService.preflight`, which accepts
  `checks: CheckConfig | None`), `run_engine(pre)`, `names(kept)`, `runs()`; `INTEGRATION_WORKTREE` (already imported
  in the test file); `CheckConfig` (already imported in the test file).
- Produces: nothing new.

- [ ] **Step 1: Write the failing test**

Append to `tests/modules/runs/application/services/test_milestone_engine_service.py`, after
`test_a_milestone_run_with_nothing_left_still_integrates_once`:

```python
def test_the_engine_hands_the_runs_checker_to_integrate():
    checked = a_milestone_rig()
    checked.run_engine(checked.milestone_preflight(checks=CheckConfig(commands=["c"])))
    unchecked = a_milestone_rig()
    unchecked.run_engine(unchecked.milestone_preflight())

    kept = frozenset({"merge_tip", "check", "verify_suite"})
    assert (
        checked.names(kept), [entry for entry in checked.journal if entry[0] == "check"], checked.runs()[-1].status,
        unchecked.names(kept), unchecked.runs()[-1].status,
    ) == (
        ["merge_tip", "merge_tip", "check", "verify_suite"], [("check", INTEGRATION_WORKTREE, CheckConfig(commands=["c"]))],
        "done", ["merge_tip", "merge_tip", "verify_suite"], "done",
    )
```

The rig's integrations share `rig.steps` (a `FakeWorkflowSteps` whose `checked` defaults to `CheckVerdict("clean")`),
so the rig needs no change.

- [ ] **Step 2: Run it to see it fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_milestone_engine_service.py::test_the_engine_hands_the_runs_checker_to_integrate -v`
Expected: FAIL on the assertion: the checked rig's names are `["merge_tip", "merge_tip", "verify_suite"]` and its
`check` entries are `[]`. (If a `check` entry appears before the merges, the lanes call the checker in this rig: stop
and say so, the test's premise is wrong.)

- [ ] **Step 3: Pass the checker**

In `unlit/modules/runs/application/services/milestone_engine_service.py`, replace

```python
        result = await _to_completion(partial(
            integration.integrate, pre.plan.stories, repo_dir=pre.root, base_branch=pre.base_branch,
            branch_prefix=pre.branch_prefix, commands=tuple(commands), allow_no_verification=allow_no_verification,
            stop=stop,
        ), stop)
```

with

```python
        result = await _to_completion(partial(
            integration.integrate, pre.plan.stories, repo_dir=pre.root, base_branch=pre.base_branch,
            branch_prefix=pre.branch_prefix, commands=tuple(commands), allow_no_verification=allow_no_verification,
            stop=stop, checks=pre.run_record.config.check,
        ), stop)
```

and, in the docstring of `run`, replace

```
        Integrate. A milestone run builds its integration once from `pre.run_record` and integrates every story of the
        plan, even when no lane had anything to drive, on a worker thread: an Integrate escalation ends the run
```

with

```
        Integrate. A milestone run builds its integration once from `pre.run_record` and integrates every story of the
        plan, given the run row's checker (`pre.run_record.config.check`, `None` for a run with no checker), even when
        no lane had anything to drive, on a worker thread: an Integrate escalation ends the run
```

(Keep the docstring lines at most 120 characters wide, as the surrounding lines are; re-flow the next line if needed.)

- [ ] **Step 4: Run the test to see it pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/services/test_milestone_engine_service.py -q`
Expected: all PASS, the new test and every existing one.

- [ ] **Step 5: Run the gates**

Run: `timeout 900 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `git status` shows no change under `unlit/bootstrap/`, `tests/scenario/` or `tests/fakes/`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/milestone_engine_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
git commit -m "runs: the engine hands the run's checker to Integrate"
```

---

## Self-review (done by the planner)

- **Spec coverage.** §3.1 → Task 2 (three helpers, whole-string tests, `repr` phase, `None` row). §3.2 → Task 3 (the
  `checks` kwarg; `None` makes no call, pinned by Task 1 and the unchanged `ROWS`; clean/broken/findings; one `started`
  record; context keys in order; non-`done` repair escalates naming no story and files; `done` repair then verify,
  success `done`, failure `escalated`; `ValueError`/`SubtaskWalkError` propagate without re-recording; no check before
  the merges end; class and method docstrings). §3.3 → Task 4 (the call and the `run` docstring). §4's table → Task 3
  test names match one to one; §4's extras (ValueError, failing verify, opt-out) → Task 3. §4's engine test → Task 4.
  §4's pin first → Task 1. §5 constraints → Global Constraints. `RecordsRefusedError` from `walk_repair` shares the
  `SubtaskWalkError` path (no handler in the service); only the latter is pinned, as the spec asks.
- **Placeholders.** None: every code step carries its code.
- **Type consistency.** `check_subtask(branch, base_branch, worktree)`, `check_broken_detail(worktree, message)`,
  `check_repair_detail(branch, worktree, end)` are the same in Tasks 2 and 3; `checks: CheckConfig | None = None` the
  same in Tasks 3 and 4; the fakes' journal shapes match `tests/fakes/fake_workflow_steps.py` and
  `tests/fakes/fake_subtask_walker.py` as read.
- **Review Focus.** Each of the five lines has its test in the owning task.
<!-- task-pipeline: validated -->
