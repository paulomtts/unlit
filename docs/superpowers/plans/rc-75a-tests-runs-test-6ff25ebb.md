# RC.75a tests(runs): test_milestone_engine_service.py (runs, holds and comments) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the ten test functions of `tests/modules/runs/application/services/test_milestone_engine_service.py` from
`test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane` through
`test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` run the real code over `wired(...)`, every id kept.

**Architecture:** the real preflight makes the run, and one real `MilestoneEngineService` records and drives it over the real
lanes, walker, store, board and `git`. The scripted agent, the held `git merge` and the board's lock file steer it. The file
already has the wired builders of its first half (`of_a`, `of_m`, `drive`, `asked_during`, `escalation_comment`,
`done_comment`, ...); `Wired.engine` gains the integration factory, and `Held` moves to the support module both files import.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`6ff25ebb`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 90 tests pass, also in eight copies at
once; every flip and every mutant of Task 2 turns the tests it names red; with the whole change in place `uv run pytest -q`
answered 16028 passed, and `ruff check` and `xarch check --strict` were green. The code starts from the local branch
`m09-split-backup/rc-75`; nothing has to be read from it, and it is never merged or cherry-picked.

---

## The card (the spec of this plan)

Card RC.75a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 75, part a.

**Deliverable:** the ten test functions named in the goal run the real code over `wired(...)`, their ids kept or named under
`Dropped:`; a fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Any old builder
whose last user this card moves is removed. RC.75b takes the rest of the file, from
`test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` to the end. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what the
  repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge reaches
  it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge or
as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the tests of RC.75b; the other Story G batches; other modules' tests; `tests/fakes/`; `tests/scenario/`,
`tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`); disk
  and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only: no history, no implementation.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited; no
  guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.
- Every commit carries this card's `Plan-Hash` trailer: the value of the trailer on the commit that adds this plan.
- Scratch files go under `~/.cache/ur-tmp/rc75a/`, never in the worktree. Run the tests with temporary files in RAM
  (`export TMPDIR=/tmp` where `/tmp` is a tmpfs); on disk they take several times as long.

## Review Focus

All five are exercised by a test of Task 2:

1. Ctrl-C while `git` merges: the run must wait for the merge before it frees its lease, so no second run enters the
   repository beside it. `test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released` reads the lease row
   while the merge is held.
2. Ctrl-C while the resolver's agent works: the agent must be aborted, not waited for.
   `test_a_cancel_during_integrate_aborts_its_resolver_before_the_hold_is_released` reads the abort and the lease inside the
   agent's launch.
3. A run canceled or finished between the resume's preflight and its hold must stay ended:
   `test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written` reads that only a lease event is
   written and that no `git` runs.
4. An integration worktree that cannot be made must free the milestone for the next run and never record `done`:
   rows `integrate` and `integrate-raises` put a file where the worktree goes.
5. A board that refuses comments from an escalation on must change warnings only: row `refused` of
   `test_an_escalated_lane_comments_only_its_subtask_and_the_milestone` compares both warnings and reads an empty board.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| no `integrations`, `merge_tip`, `verify_suite` in the journal | the integration factory was called for no run, and there is no integration branch |
| `rig.integration_error`; a `merge_tip` that raises | a factory that raises; a file where the integration worktree goes, so `git` refuses (`WorkflowStepError`) |
| `("release", TOKEN)` last in the journal | no lease row left, and another run takes the same claims |
| `HeldMerge`, `Resolving` (own-code fakes that block) | `Held` around the real `git merge --no-ff`; the resolver's agent launch blocks |
| `records.held_runs` says `canceled` or `done` | the store's row changed under a hold of its own, after the preflight |
| `rig.posts()` | `posted(w)`, the comments on the real board, in the order the board added them |
| `board.lock_error` | `board_lock_refused`, the lock file replaced by a folder, from the review of `a1` on |

## File Structure

- Modify `tests/modules/runs/application/wired.py`: `Wired.engine` takes an integration factory.
- Modify `tests/modules/runs/application/services/milestone_program.py`: gains `Held`.
- Modify `tests/modules/runs/application/services/test_milestone_run_service.py`: imports `Held` in place of defining it.
- Modify `tests/modules/runs/application/services/test_milestone_engine_service.py`: the ten test functions and the old builders only they used.
- Modify `tests/modules/runs/application/services/story_rig.py`: loses what only they used.

No file is created. No fake loses its last user (`story_rig.py` still reaches all seven of `LEGACY_RUNS` for RC.75b), so
`LEGACY_RUNS` and the port tests stay. The rows of `docs/project/engine-test-map/` and `docs/project/engine-deviations.md` that
name these tests stay true as they are.

---

### Task 1: The wired engine takes an integration factory, and `Held` is shared

**Files:**
- Modify: `tests/modules/runs/application/wired.py:44,254-266`
- Modify: `tests/modules/runs/application/services/milestone_program.py:3,84`
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py:27,841-857`
- Test: `tests/modules/runs/application/test_wired.py`, `tests/modules/runs/application/services/test_milestone_run_service.py` (unchanged tests)

**Interfaces:**
- Consumes: `IntegrationFactory = Callable[[Run], IntegrationService]` of
  `unlit/modules/runs/application/services/milestone_engine_service.py`.
- Produces: `Wired.engine(supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
  integrations: IntegrationFactory | None = None) -> MilestoneEngineService`; `milestone_program.Held(when: Callable[..., bool])`
  with `before(real) -> Callable`, the events `entered` and `go`, and `released: list[bool]`.

This task is a refactor of test support: no test is new, and the existing ones are its check.

- [ ] **Step 1: Record the ids before any edit**

```bash
export TMPDIR=/tmp
mkdir -p ~/.cache/ur-tmp/rc75a
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_engine_service.py | grep :: > ~/.cache/ur-tmp/rc75a/before.txt
wc -l ~/.cache/ur-tmp/rc75a/before.txt
```

Expected: `90 ~/.cache/ur-tmp/rc75a/before.txt`.

- [ ] **Step 2: Let `Wired.engine` take the integration factory**

In `tests/modules/runs/application/wired.py`:

```diff
@@ -41,7 +41,11 @@ from unlit.modules.runs.application.services.dry_run_service import DryRunServic
 from unlit.modules.runs.application.services.hand_off_service import HandOffService
 from unlit.modules.runs.application.services.integration_service import IntegrationService
 from unlit.modules.runs.application.services.lane_service import LaneService
-from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService, SuperviseFactory
+from unlit.modules.runs.application.services.milestone_engine_service import (
+    IntegrationFactory,
+    MilestoneEngineService,
+    SuperviseFactory,
+)
 from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
 from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
 from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
@@ -253,15 +257,18 @@ class Wired:
 
     def engine(
         self, supervisors: SuperviseFactory | None = None, workflow_digests: WorkflowDigests | None = None,
+        integrations: IntegrationFactory | None = None,
     ) -> MilestoneEngineService:
         """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
-        given) and its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given)."""
+        given), its workflows' digests answered by `workflow_digests` (the workflow steps' when none is given) and its
+        integration made by `integrations` (`self.integrations` when none is given)."""
         ports = self.app.ports.runs
         comments = self._comments()
         return MilestoneEngineService(
             ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
             MilestoneResumeService(ports.records), comments, partial(RunCommentService, comments, self.fakes.clock),
-            self.supervisors if supervisors is None else supervisors, self.integrations, self.fakes.clock,
+            self.supervisors if supervisors is None else supervisors,
+            self.integrations if integrations is None else integrations, self.fakes.clock,
             ports.steps.workflow_digests if workflow_digests is None else workflow_digests,
         )
 
```

- [ ] **Step 3: Move `Held` to the support module**

In `tests/modules/runs/application/services/milestone_program.py`:

```diff
@@ -1,6 +1,7 @@
 """What the tests of a milestone run share: a board of one milestone `M` over the wired program, the agent, the stop, the
 suite and the board's lock they steer its runs with, and the reads of what a run left."""
 import json
+import threading
 from collections.abc import Callable, Mapping, Sequence
 from pathlib import Path
 from typing import Any
@@ -83,6 +84,25 @@ class DoneClock(OnceClock):
         super().__init__(lambda: w.statuses()[title] == "done", call)
 
 
+class Held:
+    """Holds a call: the first one `when` answers true for sets `entered`, then waits for `go` and adds to `released`
+    whether `go` came within `HANG_GUARD`; every other call goes straight on."""
+
+    def __init__(self, when: Callable[..., bool]) -> None:
+        self.when = when
+        self.entered, self.go = threading.Event(), threading.Event()
+        self.released: list[bool] = []
+
+    def before(self, real: Callable[..., Any]) -> Callable[..., Any]:
+        def held(*args: Any, **kwargs: Any) -> Any:
+            if not self.entered.is_set() and self.when(*args):
+                self.entered.set()
+                self.released.append(self.go.wait(HANG_GUARD))
+            return real(*args, **kwargs)
+
+        return held
+
+
 class Steering:
     """The stops of the runs of `w` whose supervisor is built by `supervisors`: each is the very signal a pause or a
     cancel of that run is requested on."""
```

In `tests/modules/runs/application/services/test_milestone_run_service.py` (`threading`, `Callable` and `HANG_GUARD` are still used there and stay
imported):

```diff
@@ -25,6 +25,7 @@ from tests.modules.runs.application.services.milestone_program import (
     PREFIX,
     RED_SUITE,
     DoneClock,
+    Held,
     Steering,
     a_board,
     a_leftover_comment,
@@ -838,25 +839,6 @@ def test_resuming_a_story_run_finishes_only_that_story(arrange, status, by_hand,
     assert ("integrated" in report, merged_into_the_integration(w), stored(w, story).status) == (False, [], "done")
 
 
-class Held:
-    """Holds a call: the first one `when` answers true for sets `entered`, then waits for `go` and adds to `released`
-    whether `go` came within `HANG_GUARD`; every other call goes straight on."""
-
-    def __init__(self, when: Callable[..., bool]) -> None:
-        self.when = when
-        self.entered, self.go = threading.Event(), threading.Event()
-        self.released: list[bool] = []
-
-    def before(self, real: Callable[..., Any]) -> Callable[..., Any]:
-        def held(*args: Any, **kwargs: Any) -> Any:
-            if not self.entered.is_set() and self.when(*args):
-                self.entered.set()
-                self.released.append(self.go.wait(HANG_GUARD))
-            return real(*args, **kwargs)
-
-        return held
-
-
 def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
     """A board of `M` whose run is held in `where`: at `git fetch origin`, or at the reading of the clock made while the
     board call `where` names is under way."""
```

- [ ] **Step 4: Run the tests that use them**

```bash
uv run ruff check
timeout 300 uv run pytest -q tests/modules/runs/application/test_wired.py tests/modules/runs/application/services/test_milestone_run_service.py tests/modules/runs/application/services/test_milestone_engine_service.py
```

Expected: `All checks passed!` and `173 passed`. Tracebacks headed `Task exception was never retrieved` may follow the summary:
they are the `Killed` some tests raise in a lane on purpose, and were there before.

- [ ] **Step 5: Commit**

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/rc-75a-tests-runs-test-6ff25ebb.md | head -1)
echo "Plan-Hash is [$hash]"
git add tests/modules/runs/application
git commit -m "tests(runs): the wired engine takes an integration factory, and Held is shared" \
  -m "Held moves from test_milestone_run_service.py to milestone_program.py, for test_milestone_engine_service.py. No test changes." \
  -m "Plan-Hash: $hash"
```

Expected: the hash printed is not empty.

---

### Task 2: The ten tests run the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py:1-240` (imports, constants, old builders, `drive`) and `:763-957`
  (the ten tests)
- Modify: `tests/modules/runs/application/services/story_rig.py`

**Interfaces:**
- Consumes: `Wired.engine(..., integrations=...)` and `Held` from Task 1; from the same file `of_a`, `of_m`, `drive`,
  `asked_during`, `queued`, `done_comment`, `escalation_comment`, `run_end_key`, `TURNS`; from `milestone_program.py`
  `a_board`, `a_story`, `two_stories`, `blocked_at_the_review`, `playing`, `Steering`, `posted`, `ended`, `lease_rows`,
  `tokens`, `run_rows`, `run_id`, `suites`, `merged_into_the_integration`, `board_lock_refused`, `refused`.
- Produces, for RC.75b: `drive(w, pre, supervisors=None, integrations=None, **given)`, `raising(error)`, `interrupted(w) -> Run`
  (the run `run_id(w)` recorded `escalated`), `resumed(w) -> MilestonePreflight` (the preflight of its resume).

- [ ] **Step 1: Change the top of the file**

Every old builder removed here has its last user in the ten tests. `requesting`, `ESCALATED`, `STOPPED_AT_IMPLEMENT`, `RED`,
`BEAT`, `DEAD_LEASE` and `TOOK_OVER` are still used by RC.75b's tests and stay. In
`tests/modules/runs/application/services/test_milestone_engine_service.py`:

```diff
@@ -7,7 +7,6 @@ from contextlib import nullcontext
 from dataclasses import replace
 from datetime import timedelta
 from functools import partial
-from pathlib import Path
 from typing import Any, Literal
 
 import pytest
@@ -16,8 +15,6 @@ from typer.testing import CliRunner
 from tests.fakes.edges import DATA, HERE, REPO, fresh_sandbox
 from tests.fakes.edges import NOW as SANDBOX_NOW
 from tests.fakes.fake_clock import FakeClock
-from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
-from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
 from tests.fakes.scripted_agent import Answers, Garbles, Play
 from tests.modules.runs.application.services.board_seeds import MILESTONE, seed_story
 from tests.modules.runs.application.services.milestone_program import (
@@ -35,6 +32,7 @@ from tests.modules.runs.application.services.milestone_program import (
     RED_SUITE,
     Call,
     DoneClock,
+    Held,
     OnceClock,
     Steering,
     a_board,
@@ -55,6 +53,7 @@ from tests.modules.runs.application.services.milestone_program import (
     playing,
     posted,
     refused,
+    run_id,
     run_rows,
     stored,
     suites,
@@ -67,13 +66,9 @@ from tests.modules.runs.application.services.story_rig import (
     A1,
     A1_BRANCH,
     A2,
-    A2_BRANCH,
     B1,
-    B1_BRANCH,
-    CLEAN_MERGE,
     DIGESTS,
     EDITS,
-    INTEGRATION,
     MILESTONE_RUN_ID,
     NO_LONGER_RESOLVES,
     NOW,
@@ -101,7 +96,6 @@ from tests.modules.runs.graph_works import Killed
 from unlit.kernel.stop import Command, StopSignal
 from unlit.modules.runs.application.logic.comments import (
     compose_canceled,
-    compose_done,
     compose_escalated,
     compose_run_end,
 )
@@ -111,13 +105,11 @@ from unlit.modules.runs.application.logic.milestone_integration import (
 )
 from unlit.modules.runs.application.logic.worktree_path import worktree_for
 from unlit.modules.runs.application.services.integration_service import IntegrationService
-from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
+from unlit.modules.runs.application.services.milestone_engine_service import IntegrationFactory, SuperviseFactory
 from unlit.modules.runs.application.services.run_comment_service import RunCommentService
 from unlit.modules.runs.application.services.supervise_service import SuperviseService
 from unlit.modules.runs.domain.claims import LeaseHolder
-from unlit.modules.runs.domain.comment import Comment
 from unlit.modules.runs.domain.errors import (
-    BoardLockError,
     CheckpointMismatchError,
     ClaimedError,
     ClaimHeldError,
@@ -127,14 +119,13 @@ from unlit.modules.runs.domain.errors import (
     RunIsLiveError,
     WorkflowStepError,
 )
-from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, StoryRun, SubtaskRun
+from unlit.modules.runs.domain.models import CheckConfig, PhaseRun, Run, RunConfig, StoryRun, SubtaskRun
 from unlit.modules.runs.domain.preflight import MilestonePreflight
-from unlit.modules.runs.domain.resume import RunCheckpoint
-from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
+from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW, RunCheckpoint
+from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, WalkEnd
 
 OTHER_RUN = "20260930T075900Z-0000beef"
 BEAT = NOW - timedelta(seconds=12.9)
-LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
 RELAUNCH = f"unlit run --story {A} --branch-prefix {PREFIX} --base-branch main"
 ESCALATED = SubtaskDrive("escalated", "review", "gave up")
 STOPPED_AT_IMPLEMENT = SubtaskDrive("stopped", before_phase="implement")
@@ -146,10 +137,7 @@ CANCELED = {
     "pending": [],
     "warnings": [],
 }
-CONFLICT = TipMerge(conflict=True, already_merged=False, files=("src/app.py",))
-GAVE_UP = WalkEnd("escalated", "resolve", "could not finish the merge")
 RED = "verification failed: uv run pytest — exit 1 — 1 failed"
-INTEGRATE_NAMES = frozenset({"integrations", "merge_tip", "verify_suite"})
 TURNS = 20
 C = a_plan_id(3)
 DEAD_LEASE = LeaseHolder(run_id=MILESTONE_RUN_ID, pid=4141, host="old-box", heartbeat_at=NOW - timedelta(minutes=5))
@@ -181,27 +169,6 @@ def requesting(command: Command, answer: SubtaskDrive) -> Callable[[StopSignal],
     return drive
 
 
-def rig_refused(key: str, attempt: int, card: str = MILESTONE) -> str:
-    return f"board comment {key} on card {card} not posted (attempt {attempt} of 3), will retry: the board lock is busy"
-
-
-class HeldMerge(FakeWorkflowSteps):
-    def __init__(self, journal: list[tuple], merges: Mapping[str, TipMerge]) -> None:
-        super().__init__(journal=journal, merges=merges)
-        self.entered = threading.Event()
-        self.go = threading.Event()
-
-    def merge_tip(self, repo_dir: Path, worktree: Path, integration_branch: str, base_branch: str, tip: str) -> TipMerge:
-        answer = super().merge_tip(repo_dir, worktree, integration_branch, base_branch, tip)
-        self.entered.set()
-        self.go.wait()
-        return answer
-
-
-def done_on(card_id: str, branch: str, run_id: str = MILESTONE_RUN_ID) -> Comment:
-    return compose_done(run_id=run_id, card_id=card_id, results={}, branch=branch, resumed_at=None)
-
-
 def a_capped_milestone_run(cap: int | None, stories: Sequence[StoryRun] = ()) -> Run:
     run = a_recorded_milestone_run(stories)
     check = None if cap is None else CheckConfig(commands=["c"], max_fixes=cap)
@@ -221,10 +188,12 @@ def of_m(w: Wired, **overrides: Any) -> MilestonePreflight:
 
 
 def drive(
-    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None, **given: Any,
+    w: Wired, pre: MilestonePreflight, supervisors: SuperviseFactory | None = None,
+    integrations: IntegrationFactory | None = None, **given: Any,
 ) -> dict[str, Any]:
-    """The report of the run `pre`, recorded and driven by one engine of `w` with the suite `true` and `given`."""
-    engine = w.engine(supervisors)
+    """The report of the run `pre`, recorded and driven by one engine of `w`, built with `supervisors` and `integrations`,
+    with the suite `true` and `given`."""
+    engine = w.engine(supervisors, integrations=integrations)
 
     async def whole() -> dict[str, Any]:
         with engine.recorded(pre) as recorded:
```

- [ ] **Step 2: Replace the ten tests**

In the same file, delete everything from the line `@pytest.mark.parametrize("drive, controls", [` (the decorator of
`test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane`) up to, and not including, the line
`def test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens():`, and put this in its place, with two
blank lines after it:

```python
def built_by(w: Wired, built: list[Run]) -> IntegrationFactory:
    """The integrations of `w`, each run one is built for added to `built`."""

    def integrations(run: Run) -> IntegrationService:
        built.append(run)
        return w.integrations(run)

    return integrations


@pytest.mark.parametrize("steer, ended_as", [
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "cancel"), "canceled", id="canceled"),
    pytest.param(lambda w: asked_during(w, "a1", "validate_plan", "pause"), "paused", id="paused"),
    pytest.param(blocked_at_the_review, "escalated", id="escalated"),
])
def test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane(steer, ended_as):
    w = two_stories()
    built: list[Run] = []

    report = drive(w, of_m(w), steer(w).supervisors, integrations=built_by(w, built))

    assert (report[ended_as], "integrated" in report, built, git(REPO, "branch", "--list", INTEGRATED_BRANCH)) == (
        True, False, [], "",
    )


def test_a_story_run_never_builds_integrate():
    w = two_stories()
    built: list[Run] = []

    report = drive(w, of_a(w), integrations=built_by(w, built))

    assert (report["done"], "integrated" in report, built, git(REPO, "branch", "--list", INTEGRATED_BRANCH)) == (
        True, False, [], "",
    )


def a_worktree_that_is_a_file() -> None:
    """The folder of the integration worktree taken by a file, so `git` cannot add the worktree."""
    INTEGRATED_WORKTREE.parent.mkdir(parents=True)
    INTEGRATED_WORKTREE.write_text("not a worktree\n", encoding="utf-8")


def raising(error: BaseException) -> Callable[..., Any]:
    """A callable that raises `error`, whatever it is called with."""

    def call(*_: object) -> Any:
        raise error

    return call


@pytest.mark.parametrize("where, error, message", [
    pytest.param("factory", RuntimeError, "^integrate fell over$", id="factory"),
    pytest.param("integrate", WorkflowStepError, f"'{INTEGRATED_WORKTREE}' already exists", id="integrate"),
])
def test_an_integrate_that_raises_propagates_with_no_final_row_or_comment_and_releases(where, error, message):
    w = two_stories()
    integrations = raising(RuntimeError("integrate fell over")) if where == "factory" else None
    if where == "integrate":
        a_worktree_that_is_a_file()

    with pytest.raises(error, match=message):
        drive(w, of_m(w), integrations=integrations)

    assert (run_rows(w), [card for card, _body in posted(w)], len(queued(w)), lease_rows(w)) == (
        ["started"], [w.ids[title] for title in ("a1", "a2", "b1")], 3, [],
    )


def killed_in_the_first_lane(w: Wired) -> Steering:
    """The agent that explores `a1` raises `Killed`."""
    playing(w, calls={("a1", "explore"): raising(Killed())})
    return Steering(w)


def failing_to_integrate(w: Wired) -> Steering:
    """The lanes end clean, then `git` cannot add the integration worktree."""
    a_worktree_that_is_a_file()
    return Steering(w)


@pytest.mark.parametrize("steer, integrations, raised, rows", [
    pytest.param(Steering, None, None, ["started", "done"], id="clean"),
    pytest.param(blocked_at_the_review, None, None, ["started", "escalated"], id="escalated"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "pause"), None, None, ["started", "stopped"], id="paused"),
    pytest.param(lambda w: asked_during(w, "a1", "explore", "cancel"), None, None, ["started", "canceled"], id="canceled"),
    pytest.param(killed_in_the_first_lane, None, Killed, ["started"], id="lanes-raise"),
    pytest.param(failing_to_integrate, None, WorkflowStepError, ["started"], id="integrate-raises"),
    pytest.param(Steering, raising(KeyboardInterrupt()), KeyboardInterrupt, ["started"], id="keyboard-interrupt"),
])
def test_the_hold_is_released_on_every_exit(steer, integrations, raised, rows):
    w = two_stories()
    pre = of_m(w)
    held: list[tuple] = []
    steered = steer(w)

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        held.extend(lease_rows(w))
        return steered.supervisors(run, poster)

    with pytest.raises(raised) if raised is not None else nullcontext():
        drive(w, pre, supervisors, integrations=integrations)

    [token] = tokens(w)
    assert (run_rows(w), held, lease_rows(w)) == (rows, [(pre.run_id, token, 1)], [])
    with w.app.ports.runs.records.hold(EARLIER_RUN, pre.keys) as taken:
        assert lease_rows(w) == [(EARLIER_RUN, taken, 1)]


def test_a_cancel_during_integrate_waits_for_its_thread_before_the_hold_is_released(monkeypatch):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    pre = of_m(w)
    merge = Held(lambda argv, *_: "merge" in argv and "--no-ff" in argv)
    monkeypatch.setattr(w.fakes.git, "run", merge.before(w.fakes.git.run))
    engine = w.engine()

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, commands=["true"])

    async def cancelled_mid_merge() -> tuple[bool, int]:
        task = asyncio.create_task(whole())
        assert await asyncio.to_thread(merge.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(TURNS):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        merge.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled_mid_merge())

    assert (waiting, merge.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], ["started"])
    assert (merged_into_the_integration(w), suites(w)[-1]) == (
        [branch(w, "a2"), branch(w, "b1")], str(INTEGRATED_WORKTREE),
    )
    assert [card for card, _body in posted(w)] == [w.ids[title] for title in ("a1", "a2", "b1")]


def test_a_cancel_during_integrate_aborts_its_resolver_before_the_hold_is_released():
    w = two_stories()
    pre = of_m(w)
    steer = Steering(w)
    entered, aborted = threading.Event(), threading.Event()
    seen: list[tuple[bool, int]] = []

    def resolving() -> None:
        steer.stop.on_abort(aborted.set)
        entered.set()
        seen.append((aborted.wait(HANG_GUARD), len(lease_rows(w))))

    playing(w, calls={("B", "resolve"): resolving})
    engine = w.engine(steer.supervisors)

    async def whole() -> dict[str, Any]:
        with engine.recorded(pre) as recorded:
            return await engine.run(pre, recorded, commands=["true"])

    async def cancelled_mid_resolve() -> None:
        task = asyncio.create_task(whole())
        assert await asyncio.to_thread(entered.wait, HANG_GUARD)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task

    asyncio.run(cancelled_mid_resolve())

    assert (seen, lease_rows(w), run_rows(w)) == ([(True, 1)], [], ["started"])


def interrupted(w: Wired) -> Run:
    """The run `run_id(w)` of `M`, recorded `escalated` in the store with no story, and held by nobody."""
    run = Run(
        id=run_id(w), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", started_at=SANDBOX_NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=w.ids["M"],
    )
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
    return run


def resumed(w: Wired) -> MilestonePreflight:
    """The preflight of the resume of the run `run_id(w)`."""
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=run_id(w))


@pytest.mark.parametrize("status, message", [
    pytest.param("canceled", "run {run} was canceled; start new work with unlit run --milestone", id="reset"),
    pytest.param("done", "run {run} finished; start new work with unlit run --milestone", id="finished"),
])
def test_a_resumed_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message, monkeypatch):
    w = two_stories()
    run = interrupted(w)
    pre = resumed(w)
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run.model_copy(update={"status": status}))
    before = len(events(w))
    ran: list[Sequence[str]] = []
    monkeypatch.setattr(w.fakes.git, "run", lambda argv, *_, **__: ran.append(argv))

    with pytest.raises(NotResumableError) as caught, w.engine().recorded(pre):
        pytest.fail("the recorded stage was entered")

    assert str(caught.value) == message.format(run=run.id)
    assert ([kind for _run, kind in events(w)[before:]], ran, lease_rows(w)) == (["lease_acquired"], [], [])


def test_the_supervisor_factory_gets_the_run_row_and_a_poster_bound_to_the_run_and_token():
    w = two_stories()
    pre = of_m(w)
    built: list[tuple[Run, str, str]] = []

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        built.append((run, poster.run_id, poster.token))
        return w.supervisors(run, poster)

    drive(w, pre, supervisors)

    [token] = tokens(w)
    assert built == [(pre.run_record, pre.run_id, token)]


def test_a_clean_run_leaves_a_done_comment_per_subtask_and_a_run_end_comment():
    w = two_stories()
    pre = of_m(w)

    report = drive(w, pre)

    assert posted(w) == [
        *(done_comment(w, title, pre.run_id) for title in ("a1", "a2", "b1")), (w.ids["M"], ended(w, report, total=3)),
    ]
    assert f"integrated: {INTEGRATED_BRANCH}" in posted(w)[-1][1].splitlines()


@pytest.mark.parametrize("lock", [pytest.param(None, id="posted"), pytest.param("refused", id="refused")])
def test_an_escalated_lane_comments_only_its_subtask_and_the_milestone(lock):
    w = two_stories()
    pre = of_m(w)
    calls: dict[tuple[str, str], Call] = {} if lock is None else {("a1", "review"): partial(board_lock_refused, w)}
    playing(w, {"review": [BLOCKED]}, calls)

    report = drive(w, pre)

    escalation = escalation_comment(w, pre.run_id)
    escalation_key = escalation[1].splitlines()[-1].removeprefix("unlit-key: ")
    expected = {
        None: ([escalation, (w.ids["M"], ended(w, report, total=3))], []),
        "refused": ([], [refused(escalation_key, w.ids["a1"]), refused(run_end_key(w, pre.run_id), w.ids["M"])]),
    }[lock]
    assert (posted(w), report["warnings"]) == expected
```

- [ ] **Step 3: Take from the old rig what nothing uses now**

`posters`, `integration_error` and `INTEGRATION` lose their last user here; `factory_error` lost its own in RC.74. In
`tests/modules/runs/application/services/story_rig.py`:

```diff
@@ -17,7 +17,6 @@ from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
 from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_milestone, seed_story
 from tests.modules.runs.builders import a_plan_id
 from unlit.modules.runs.application.logic.comments import compose_run_end
-from unlit.modules.runs.application.logic.integration_order import integration_branch
 from unlit.modules.runs.application.logic.run_id import mint_run_id
 from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
 from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
@@ -56,7 +55,6 @@ B1_BRANCH = subtask_branch(PREFIX, SubtaskPlan(B1, "Story 2 subtask 1", "todo"))
 RUN_ID = mint_run_id(A, NOW)
 MILESTONE_RUN_ID = mint_run_id(MILESTONE, NOW)
 DIGESTS = {"task": TASK_DIGEST, "integrate": "integrate-digest-1"}
-INTEGRATION = integration_branch(PREFIX)
 CLEAN_MERGE = TipMerge(conflict=False, already_merged=False, files=())
 
 WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
@@ -124,19 +122,13 @@ class Rig:
     clock: FakeClock
     graph: FakeGraphRunner = field(default_factory=FakeGraphRunner)
     built: list[Run] = field(default_factory=list)
-    factory_error: BaseException | None = None
-    posters: list[RunCommentService] = field(default_factory=list)
     integrate_ends: list[WalkEnd | Exception] = field(default_factory=list)
     integrate_repairs: list[WalkEnd | Exception] = field(default_factory=list)
-    integration_error: BaseException | None = None
     workflow_digests: WorkflowDigests = RUN_DIGESTS
 
     def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
         self.journal.append(("supervisors", run.id))
-        if self.factory_error is not None:
-            raise self.factory_error
         self.built.append(run)
-        self.posters.append(poster)
         bases = BasesService(self.steps, FakeSubtaskWalker((), self.journal), self.records)
         lane = LaneService(
             self.records, self.board, bases, BaseOnlyLaneService(bases, self.records, poster), self.driver,
@@ -146,8 +138,6 @@ class Rig:
 
     def integrations(self, run: Run) -> IntegrationService:
         self.journal.append(("integrations", run.id))
-        if self.integration_error is not None:
-            raise self.integration_error
         walker = FakeSubtaskWalker(self.integrate_ends, self.journal, repairs=self.integrate_repairs)
         return IntegrationService(self.steps, walker, self.records)
 
```

Check that nothing names them:

```bash
grep -rnE "rig\.posters|integration_error|factory_error|\bINTEGRATION\b" tests/modules/runs
```

Expected: no output.

- [ ] **Step 4: Run the file**

```bash
uv run ruff check
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_milestone_engine_service.py
```

Expected: `All checks passed!`, `90 passed`, no test over 1 s (the slowest about 0.6 s, a whole run over real `git`).

- [ ] **Step 5: See each test fail for the right reason**

Make every flip of this table at once, each in the first place its text has after the test's `def`, run the file, then put
every one back (save a copy first: `cp tests/modules/runs/application/services/test_milestone_engine_service.py ~/.cache/ur-tmp/rc75a/engine.py`).

| Test | Change | To | The failure shows |
|---|---|---|---|
| `test_integrate_is_never_reached_by_...` | `True, False, [], "",` | `True, False, [], "x",` | 3 rows: `'' != 'x'`, the report's own key was `True` |
| `test_a_story_run_never_builds_integrate` | `True, False, [], "",` | `False, False, [], "",` | `True != False` |
| `test_an_integrate_that_raises_...` | `["started"], [w.ids` | `["started", "done"], [w.ids` | 2 rows: `['started'] != ['started', 'done']` |
| `test_the_hold_is_released_on_every_exit` | `== (rows, [` | `== (["started", "x"], [` | 7 rows: `done`, `escalated`, `stopped`, `canceled`, then `['started']` three times |
| `test_a_cancel_during_integrate_waits_...` | `== ((False, 1)` | `== ((True, 0)` | `(False, 1) != (True, 0)` |
| `test_a_cancel_during_integrate_aborts_...` | `[(True, 1)]` | `[(False, 0)]` | `[(True, 1)] != [(False, 0)]` |
| `test_a_resumed_run_that_ended_...` | `message.format(run=run.id)` | `"x"` | 2 rows: the refusal's real message |
| `test_the_supervisor_factory_gets_...` | `pre.run_id, token)]` | `pre.run_id, "x")]` | the real token |
| `test_a_clean_run_leaves_...` | `total=3)),` | `total=4)),` | the real comment says `done: 3 of 3` |
| `test_an_escalated_lane_comments_...` | `total=3))], [])` | `total=4))], [])` | row `posted`: the real comments |
| `test_an_escalated_lane_comments_...` | `refused(run_end_key(w, pre.run_id), w.ids["M"])]` | `refused(run_end_key(w, pre.run_id), w.ids["M"], attempt=2)]` | row `refused`: the real warnings |

```bash
timeout 300 uv run pytest -q --tb=short tests/modules/runs/application/services/test_milestone_engine_service.py | grep -E "^FAILED|At index|passed"
cp ~/.cache/ur-tmp/rc75a/engine.py tests/modules/runs/application/services/test_milestone_engine_service.py
```

Expected: `21 failed, 69 passed`, the 21 being the rows of the ten tests.

- [ ] **Step 6: See the engine's own mistakes caught**

Make each change in `unlit/modules/runs/application/services/milestone_engine_service.py`, one at a time, run the file, and put
it back with `git checkout unlit` before the next.

| Change | Red (other tests of the file may go red too) |
|---|---|
| `), stop)` after `integration.integrate` becomes `))` | `..._aborts_its_resolver_...` (after 30 s, its guard) |
| `while not future.done():` becomes `while False:` | both `test_a_cancel_during_integrate_...` |
| `resumable_run(current, pre.run_id, pre.root)` becomes `pass` | `test_a_resumed_run_that_ended_...`, both rows |
| `if pre.run_record.config.story_id is not None:` becomes `if False:` | `test_a_story_run_never_builds_integrate` |
| the last `if stop.requested == "pause":` becomes `if False:` | `test_integrate_is_never_...[paused]`, `test_the_hold_...[paused]` |
| `if any(outcome.kind == "escalated" for outcome in outcomes):` becomes `if False:` | `test_integrate_is_never_...[escalated]` |
| `if stop.requested == "cancel":` becomes `if False:` | `test_integrate_is_never_...[canceled]`, `test_the_hold_...[canceled]` |
| `self._posters(pre.run_id, recorded.token)` becomes `self._posters(pre.run_id, "other")` | `test_the_supervisor_factory_...`, `test_an_escalated_lane_comments_...` (both rows) |

```bash
timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_engine_service.py | grep -E "^FAILED|passed"
git checkout unlit
```

Expected after the last one: `git status --short unlit` prints nothing.

- [ ] **Step 7: Check the ids and the architecture tests**

```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_engine_service.py | grep :: > ~/.cache/ur-tmp/rc75a/after.txt
diff ~/.cache/ur-tmp/rc75a/before.txt ~/.cache/ur-tmp/rc75a/after.txt && echo same
timeout 300 uv run pytest -q tests/architecture
```

Expected: `same`, then all passed.

- [ ] **Step 8: Gates**

```bash
timeout 1500 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: `16028 passed` (5 to 8 minutes; run it in the background when the shell's limit is shorter), `All checks passed!`, and
`xarch` with exit code 0.

- [ ] **Step 9: Commit**

```bash
hash=$(git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/rc-75a-tests-runs-test-6ff25ebb.md | head -1)
echo "Plan-Hash is [$hash]"
git add tests/modules/runs/application
git commit -F - <<MSG
tests(runs): the runs, holds and comments of milestone_engine_service run the real code

The ten tests from test_integrate_is_never_reached_by_a_cancel_a_pause_or_an_escalated_lane through
test_an_escalated_lane_comments_only_its_subtask_and_the_milestone run MilestoneEngineService over the wired program: the
real preflight, lanes, walker, store, board and git. An Integrate that raises is a file where its worktree goes; a cancel
during Integrate holds the real git merge, or the resolver's agent; a run that ended before the hold is the store's row; a
refused comment is a lock file that is a folder. No id is dropped. The rest of the file (RC.75b) still uses the old rig, so
every fake and LEGACY_RUNS stay; story_rig.py loses what only these tests used, and factory_error, unused since RC.74.

The code wins: a pause or a cancel asked while an agent works parks before the next phase, not before implement; a
git that refuses the worktree raises WorkflowStepError, not RuntimeError.

Time: none of the file's 90 tests is over 1 s. The migrated ones average about 0.2 s, over the 150 ms of the plan: each is a
whole run over real git.

Plan-Hash: $hash
MSG
git status --short
```

Expected: the hash printed is not empty, and the last command prints nothing.
