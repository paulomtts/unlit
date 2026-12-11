# RC.68b tests(runs): test_milestone_preflight_service.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the last 23 test functions (38 ids) of
`tests/modules/runs/application/services/test_milestone_preflight_service.py` run the real code over `wired(...)`, every
id kept, and the file's old `Rig` and fakes go.

**Architecture:** RC.68a left the wired helpers of this file (`a_board`, `fresh`, `resumed`, `refreshed`, `refused`,
`traced`, `trail`) beside the old `Rig`. This card widens those helpers, moves the second half onto them and deletes the
rig. Cards are on the real board, a recorded run and a live claim are in the real store, the repository is real `git`, a
blocker's tip is a real branch. `wired.py` and `unlit/` are not changed.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`94a94df2`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

---

## The card (the spec of this plan)

Card RC.68b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 68, the second
card of its split.

**Deliverable:** every test function from `test_an_out_of_play_misshapen_story_is_not_judged` to the end of the file runs
the real code over `wired(...)`, with its ids kept or named under `Dropped:`. Any old builder whose last user this card
moves is removed. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on
its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge
or as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the tests of the first half (their helpers may widen, their bodies do not change); the other Story G
batches; other modules' tests; `tests/fakes/`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any
change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

Each line is pinned by the tests named; Task 1's Step 5 shows each one failing when the behaviour breaks.

1. A resume that uses the base, prefix or bound just passed, not the recorded ones:
   `test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs`.
2. A resume refused by its own live lease. `test_a_resume_is_not_refused_by_its_own_claims` also reads the claim back as
   live, so a dead lease cannot make it pass.
3. A resume that runs `git` before a refusal: every refusal goes through `refused(...)`, which compares the exact `git`
   commands, the clock reads and the trail.
4. An order test whose later refusal was never set up:
   `test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker` has an open blocker, shown by the mutant
   `shape after the blockers`.
5. A missing input found only after the board was read:
   `test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything` runs where no board exists, and
   shows that the same call with every input is refused by the board.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `seed_story`, `seed_misshapen_story` on `FakeRunsBoard` | `story(...)` and `a_deep_story(...)` seeds through the real CLI |
| `recorded(rig, a_recorded_run(...))` | `an_escalated_run(w, ...)` or `a_milestone_with_a_run(...)`: recorded in the real store |
| `pre.resumed is loaded` | `pre.resumed == loaded`: the store builds a new object on each read |
| `rig.records.claims = (a_holder(key),)` | `held(w, key, run_id=...)`: a live lease of this process |
| `rig.steps.refs[...] = True` / `False` | the blocker's tip branch made in `REPO`, or not made |
| `rig.steps.journal`, with `ref_exists` | `traced()`: the argv of every `git` started; a lookup is `lookup(branch)` |
| `rig.steps.refreshed = WorkflowStepError(...)` | `origin` is a repository that is not there |
| `rig.steps.refreshed = RepositoryBusyError(...)` | this thread holds another lock of `REPO`, so the git lock is refused |
| `raised.value is failure` | the text equals the text the same refresh, made directly, gives |
| `rig.board.down = True`; `board.calls == []` | no board was made, so any read of it is `BoardError(NO_BOARD)` |
| `rig.records.journal == []`, `loaded.status` | `trail(w)`, the stored run in it, the same before and after |
| `clock.reads` | the same `FakeClock`, plus `STORE_READS`: the real store reads it once to judge leases |

No case is dropped. The board's status for a started card is `in_progress`, so the old `started` seeds are that.

## File structure

- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py` (imports, constants, `Rig` and the
  old builders removed, helpers widened, the last 23 test functions)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:579,755-758,760` (six notes that name the fakes)

Nothing else changes: `story_rig.py`, `test_lane_service.py` and `test_supervise_service.py` still use `FakeRunsBoard`,
`FakeRunRecords` and `FakeWorkflowSteps`, and `test_run.py` or `test_dry_run_service.py` still use the
`board_seeds.py` helpers this file drops, so `LEGACY_RUNS` stays as it is.

---

### Task 1: The rest of the milestone preflight tests runs the real code

One task: the rig can go only when its last user goes, and a reviewer judges the file as a whole.

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_preflight_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:579,755-758,760`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., now=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `git(repository, *args) -> str`,
  `Wired.milestone_preflights()`, `.run(run_id) -> Run | None`, `.ids`, `.statuses()`, `.app.ports.runs.records`,
  `.app.ports.runs.steps`, `.app.ports.harness.project_locks`; from `services/board_seeds.py`: `MILESTONE_TITLE`,
  `PREFIX`, `shape_refusal(milestone, title, *problems) -> str`; from this file, left by RC.68a: `a_board`,
  `a_chained_milestone`, `edges`, `wave_ids`, `named`, `traced`, `trail`, `UNCHAINED_STORY_2`, `DEEP_STORY_2`.
- Produces: nothing another card uses; every helper is of this file.

- [ ] **Step 1: Record the ids**

```bash
mkdir -p /tmp/rc68b-tmp && export TMPDIR=/tmp/rc68b-tmp
F=tests/modules/runs/application/services/test_milestone_preflight_service.py
uv run pytest --collect-only -q $F | grep :: > /tmp/rc68b-before.txt
wc -l < /tmp/rc68b-before.txt
```

Expected: `59`.

- [ ] **Step 2: The imports, the constants and the helpers**

Save this patch as `/tmp/rc68b-head.patch` and run `git apply --recount /tmp/rc68b-head.patch`. It removes the old rig and
its builders, and widens the wired helpers:

- `story` takes `status` (a finished story gets `done` subtasks) and `milestone`; `a_deep_story` takes `blocked_by`;
- `fresh` and `resumed` take `milestone` among their overrides; `held` takes `run_id`;
- `an_escalated_run` is split into `a_run` and `recorded`, with `a_milestone_with_a_run(**changes)` over them;
- `accepted` is `refreshed` for any preflight, a resume by default; `refused` takes the `git` commands that ran;
- `RESUME_RUN_ID` ends in the short id of `a_board`'s milestone (the board itself takes the first id of `SPREAD_UUIDS`),
  which a run recorded without a milestone is found by.

```diff
--- a/tests/modules/runs/application/services/test_milestone_preflight_service.py
+++ b/tests/modules/runs/application/services/test_milestone_preflight_service.py
@@ -2,7 +2,7 @@
 import os
 from collections.abc import Callable, Iterator, Mapping, Sequence
-from contextlib import contextmanager
-from dataclasses import dataclass
-from datetime import UTC, datetime, timedelta
+from contextlib import AbstractContextManager, contextmanager
+from datetime import UTC, datetime
+from functools import partial
 from pathlib import Path
 
@@ -10,19 +10,5 @@
 
 from tests.fakes.edges import HERE, REPO, SANDBOX
-from tests.fakes.fake_clock import FakeClock
-from tests.fakes.fake_run_records import FakeRunRecords
-from tests.fakes.fake_runs_board import FakeRunsBoard
-from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
-from tests.modules.runs.application.services.board_seeds import (
-    MILESTONE,
-    MILESTONE_TITLE,
-    PREFIX,
-    branch_of,
-    seed_milestone,
-    seed_misshapen_story,
-    seed_story,
-    shape_problem,
-    shape_refusal,
-)
+from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
 from tests.modules.runs.application.wired import (
     SPREAD_UUIDS,
@@ -35,13 +21,9 @@
     wired,
 )
-from tests.modules.runs.builders import a_plan_id
+from unlit.modules.runs.application.logic.card_status import is_finished
 from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim
 from unlit.modules.runs.application.logic.run_id import mint_run_id
-from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
-from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
-from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
-from unlit.modules.runs.application.services.story_census_service import StoryCensusService
-from unlit.modules.runs.domain.census import Census
-from unlit.modules.runs.domain.claims import ClaimHolder
+from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
+from unlit.modules.runs.domain.census import Census, SubtaskPlan
 from unlit.modules.runs.domain.errors import (
     BoardError,
@@ -60,14 +42,17 @@
 from unlit.modules.runs.domain.supervisor_plan import PlannedStory
 
-ROOT = Path("/w/repo")
 NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
 OTHER_RUN = "20260930T075900Z-0000beef"
-RESUME_RUN_ID = "20260924T120000Z-00000384"
+RESUME_RUN_ID = "20260924T120000Z-00000002"
+"""A run id that ends in the short id of the milestone of `a_board`."""
+NO_CARD = str(SPREAD_UUIDS[-1])
+"""The id of no card."""
 FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
-REFRESHED = [("refresh_repository", ROOT)]
+NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
 CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
 OTHER = CheckConfig(commands=["uv run ruff check"])
 EDITS = {"name": "task", "remove": ["validate_plan"]}
 OTHER_EDITS = {"name": "task", "remove": ["review"]}
+ELSEWHERE = "Milestone 4: elsewhere"
 INTEGRATE = f"{PREFIX}-integrate"
 TRACE = SANDBOX / "git-trace.json"
@@ -85,66 +70,4 @@
 
 
-@dataclass
-class Rig:
-    board: FakeRunsBoard
-    records: FakeRunRecords
-    steps: FakeWorkflowSteps
-    clock: FakeClock
-
-    def service(self) -> MilestonePreflightService:
-        return MilestonePreflightService(
-            self.records,
-            self.board,
-            self.clock,
-            MilestoneResumeService(self.records),
-            RepositoryUpkeepService(self.steps),
-            StoryCensusService(self.steps),
-        )
-
-    def fresh(self, milestone: str | None = MILESTONE, **overrides: object) -> MilestonePreflight:
-        given: dict[str, object] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
-        given.update(overrides)
-        return self.service().preflight(milestone, **given)
-
-    def resume(self, milestone: str | None = None, **overrides: object) -> MilestonePreflight:
-        return self.service().preflight(milestone, root=ROOT, resume_run_id=RESUME_RUN_ID, **overrides)
-
-    def behind(self) -> tuple[list[tuple], list[tuple], int]:
-        return self.steps.journal, self.records.journal, self.clock.reads
-
-
-def a_rig() -> Rig:
-    return Rig(FakeRunsBoard(), FakeRunRecords(settled=True), FakeWorkflowSteps(), FakeClock(NOW))
-
-
-def a_seeded_rig() -> Rig:
-    rig = a_rig()
-    seed_story(rig.board.board, seed_milestone(rig.board.board), 1, subtasks=2)
-    return rig
-
-
-def a_recorded_run(*, base_branch: str = "main", status: str = "escalated", milestone_id: str | None = MILESTONE,
-                   **config: object) -> Run:
-    return Run(
-        id=RESUME_RUN_ID,
-        workflow="milestone",
-        repo_dir=ROOT,
-        base_branch=base_branch,
-        branch_prefix=PREFIX,
-        status=status,
-        config=RunConfig(max_concurrent_stories=3, **config),
-        milestone_id=milestone_id,
-    )
-
-
-def recorded(rig: Rig, run: Run) -> Run:
-    rig.records.runs[run.id] = run
-    return run
-
-
-def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
-    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))
-
-
 def edges(census: Census) -> list[tuple[str, list[str]]]:
     return [(story.id, story.blocked_by) for story in census.stories]
@@ -155,34 +78,26 @@
 
 
-def lookup(branch: str) -> tuple[str, Path, str]:
-    return ("ref_exists", ROOT, f"refs/heads/{branch}")
-
-
-def two_milestone_threes(rig: Rig) -> None:
-    seed_milestone(rig.board.board, 901, "Milestone 3: integration")
-
-
-def a_sibling_cycle(rig: Rig) -> None:
-    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
-    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])
-
-
 def story(
-    n: int, *, subtasks: int = 1, chained: bool = True, first_status: str | None = None, blocked_by: Sequence[str] = (),
+    n: int, *, subtasks: int = 1, chained: bool = True, status: str | None = None, first_status: str | None = None,
+    blocked_by: Sequence[str] = (), milestone: str = MILESTONE_TITLE,
 ) -> list[CardSeed]:
-    """The seeds of `Story <n>` under `MILESTONE_TITLE`, blocked by the cards `blocked_by` names, with its subtasks
-    `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status`."""
-    seeds = [CardSeed(f"Story {n}", parent=MILESTONE_TITLE, blocked_by=blocked_by)]
+    """The seeds of `Story <n>` of `status` under `milestone`, blocked by the cards `blocked_by` names, with its subtasks
+    `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status` when that
+    is given, every other one `done` when `status` is finished."""
+    seeds = [CardSeed(f"Story {n}", parent=milestone, blocked_by=blocked_by, status=status)]
+    rest = "done" if is_finished(status) else None
     for k in range(1, subtasks + 1):
         before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
         seeds.append(CardSeed(
-            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before, status=first_status if k == 1 else None,
+            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before,
+            status=first_status if k == 1 and first_status is not None else rest,
         ))
     return seeds
 
 
-def a_deep_story(n: int) -> list[CardSeed]:
-    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
-    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]
+def a_deep_story(n: int, *, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
+    """The seeds of `Story <n>`, blocked by the cards `blocked_by` names, with one subtask and a card `Story <n> deep card`
+    under that subtask."""
+    return [*story(n, blocked_by=blocked_by), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]
 
 
@@ -203,12 +118,15 @@
 
 
-def an_escalated_run(w: Wired, **config: object) -> Run:
-    """The milestone run `RESUME_RUN_ID` of `w`'s milestone, three stories at once and its config updated with `config`,
-    as the store holds it once recorded `escalated`."""
+def a_sibling_cycle() -> Wired:
+    return a_board(story(1, subtasks=2), story(2), story(3, blocked_by=["Story 2"]), cycle=("Story 2", "Story 3"))
+
+
+def branch_of(w: Wired, title: str) -> str:
+    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))
+
+
+def recorded(w: Wired, run: Run) -> Run:
+    """`run` as `w`'s store holds it once recorded."""
     records = w.app.ports.runs.records
-    run = Run(
-        id=RESUME_RUN_ID, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
-        status="escalated", config=RunConfig(max_concurrent_stories=3, **config), milestone_id=w.ids[MILESTONE_TITLE],
-    )
     with records.hold(run.id, ()):
         records.record_run(run)
@@ -216,19 +134,58 @@
 
 
-def held(w: Wired, *claims: str) -> None:
-    """`OTHER_RUN` holds `claims` under a live lease of this process."""
+def a_run(w: Wired, **config: object) -> Run:
+    """The `escalated` milestone run `RESUME_RUN_ID` of `w`'s milestone, three stories at once and its config updated
+    with `config`, not recorded."""
+    return Run(
+        id=RESUME_RUN_ID, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
+        status="escalated", config=RunConfig(max_concurrent_stories=3, **config), milestone_id=w.ids[MILESTONE_TITLE],
+    )
+
+
+def an_escalated_run(w: Wired, **config: object) -> Run:
+    """`a_run(w, **config)` as the store holds it once recorded."""
+    return recorded(w, a_run(w, **config))
+
+
+def a_milestone_with_a_run(**changes: object) -> Wired:
+    """`a_chained_milestone()` with `a_run` recorded, its fields updated with `changes`."""
+    w = a_chained_milestone()
+    recorded(w, a_run(w).model_copy(update=changes))
+    return w
+
+
+def held(w: Wired, *claims: str, run_id: str = OTHER_RUN) -> None:
+    """The run `run_id` holds `claims` under a live lease of this process."""
     records = w.app.ports.runs.records
-    with records.hold(OTHER_RUN, claims) as token:
+    with records.hold(run_id, claims) as token:
         records.hand_off(token)
 
 
+def holder_of(w: Wired, claim: str) -> str | None:
+    """The run whose live lease holds `claim`, or `None`."""
+    holder = w.app.ports.runs.records.live_claim([claim], excluding=None)
+    return None if holder is None else holder.run_id
+
+
 def fresh(w: Wired, **overrides: object) -> MilestonePreflight:
-    given: dict[str, object] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
+    """What a fresh preflight of `w`'s milestone answers, its arguments updated with `overrides`."""
+    given: dict[str, object] = {
+        "milestone": w.ids.get(MILESTONE_TITLE, MILESTONE_TITLE), "root": REPO, "base_branch": "main",
+        "branch_prefix": PREFIX, "max_concurrent": 1,
+    }
     given.update(overrides)
-    return w.milestone_preflights().preflight(w.ids[MILESTONE_TITLE], **given)
+    return w.milestone_preflights().preflight(**given)
 
 
 def resumed(w: Wired, **overrides: object) -> MilestonePreflight:
-    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=RESUME_RUN_ID, **overrides)
+    """What the preflight that resumes `RESUME_RUN_ID` answers, its arguments updated with `overrides`."""
+    given: dict[str, object] = {"milestone": None, "root": REPO, "resume_run_id": RESUME_RUN_ID}
+    given.update(overrides)
+    return w.milestone_preflights().preflight(**given)
+
+
+def lookup(branch: str) -> list[str]:
+    """The arguments of the `git` that looks the local branch `branch` up."""
+    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"]
 
 
@@ -257,23 +214,32 @@
 
 
+def accepted(
+    w: Wired, act: Callable[[Wired], MilestonePreflight] = resumed, *, ran: Sequence[list[str]] = (), reads: int = 0,
+) -> MilestonePreflight:
+    """What `act` answers, having left the trail as it was, run exactly the `git` commands `ran` and read the clock
+    `reads` times beside the store's own reads."""
+    before, read = trail(w), w.fakes.clock.reads
+    with traced() as started:
+        pre = act(w)
+    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), STORE_READS + reads, before)
+    return pre
+
+
 def refreshed(w: Wired) -> MilestonePreflight:
-    """What a fresh preflight answers, having left the trail as it was, run the `git` commands of one refresh and no
-    other, and read the clock once beside the store's own reads."""
-    before, reads = trail(w), w.fakes.clock.reads
-    with traced() as started:
-        pre = fresh(w)
-    assert (started, w.fakes.clock.reads - reads, trail(w)) == (REFRESH, STORE_READS + 1, before)
-    return pre
+    """What a fresh preflight answers, `accepted` with the `git` commands of one refresh and one clock read."""
+    return accepted(w, fresh, ran=REFRESH, reads=1)
 
 
 def refused(
-    w: Wired, error: type[BaseException], act: Callable[[Wired], MilestonePreflight] = fresh, *, reads: int = 0,
+    w: Wired, error: type[BaseException], act: Callable[[Wired], MilestonePreflight] = fresh, *,
+    ran: Sequence[list[str]] = (), reads: int = 0,
 ) -> BaseException:
-    """The `error` that `act` raises, having left the trail as it was, run no `git` and read the clock `reads` times."""
+    """The `error` that `act` raises, having left the trail as it was, run exactly the `git` commands `ran` and read the
+    clock `reads` times."""
     before, read = trail(w), w.fakes.clock.reads
     with traced() as started:
         with pytest.raises(error) as caught:
             act(w)
-    assert (started, w.fakes.clock.reads - read, trail(w)) == ([], reads, before)
+    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), reads, before)
     return caught.value
 
```

- [ ] **Step 3: The tests**

Delete everything from `def test_an_out_of_play_misshapen_story_is_not_judged():` to the end of the file, and put this in
its place, after two blank lines:

```python
def test_an_out_of_play_misshapen_story_is_not_judged():
    w = a_board(story(1, subtasks=2), story(2, subtasks=2, chained=False, status="canceled"))

    pre = refreshed(w)

    assert (w.statuses()["Story 2"], pre.run_id, [each.id for each in pre.plan.stories]) == (
        "canceled", mint_run_id(w.ids[MILESTONE_TITLE], NOW), [w.ids["Story 1"]],
    )


@pytest.mark.parametrize("make, act, error, match", [
    pytest.param(a_chained_milestone, partial(fresh, milestone="Milestone 9"), MilestoneNotFoundError,
                 "no milestone card matching", id="an unknown milestone"),
    pytest.param(lambda: a_board([CardSeed("Milestone 3: integration")]), partial(fresh, milestone="Milestone 3"),
                 MilestoneNotFoundError, "ambiguous milestone", id="an ambiguous needle"),
    pytest.param(a_sibling_cycle, fresh, CensusOrderError, "could not be ordered", id="a sibling cycle"),
    pytest.param(lambda: wired(now=NOW), fresh, BoardError, NO_BOARD, id="the board down"),
    pytest.param(a_chained_milestone, resumed, UnknownRunError, "is not in the projection",
                 id="a resume of an unknown run"),
    pytest.param(lambda: a_milestone_with_a_run(status="done"), resumed, NotResumableError, "finished",
                 id="a resume of a finished run"),
    pytest.param(lambda: a_milestone_with_a_run(milestone_id=NO_CARD), resumed, NotResumableError,
                 "no root card on the board has that id", id="a resume whose milestone left the board"),
])
def test_a_refusal_leaves_nothing_behind(make, act, error, match):
    assert match in str(refused(make(), error, act))


@pytest.mark.parametrize("overrides, match", [
    pytest.param({"milestone": None}, "needs milestone", id="no milestone"),
    pytest.param({"base_branch": None}, "needs base_branch", id="no base branch"),
    pytest.param({"branch_prefix": None}, "needs branch_prefix", id="no branch prefix"),
    pytest.param({"milestone": None, "base_branch": None}, "needs milestone, base_branch", id="two missing, both named"),
    pytest.param({"root": Path("repo")}, "needs an absolute root", id="a relative root"),
])
def test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything(overrides, match):
    w = wired(now=NOW)

    error = refused(w, ValueError, partial(fresh, **overrides))

    assert (match in str(error), str(refused(w, BoardError))) == (True, NO_BOARD)


@contextmanager
def a_missing_origin(w: Wired) -> Iterator[None]:
    """`REPO`'s remote `origin` is a repository that is not there."""
    git(w.repository, "remote", "add", "origin", str(SANDBOX / "missing.git"))
    yield


def another_lock_of_this_thread(w: Wired) -> AbstractContextManager[None]:
    """This thread holds another lock of `REPO`, so its git lock is refused at once."""
    return w.app.ports.harness.project_locks.hold(w.repository, "other", None)


@pytest.mark.parametrize("failing, error, text, ran", [
    pytest.param(a_missing_origin, WorkflowStepError, "missing.git", [REFRESH[0], ["-C", str(REPO), "fetch", "origin"]],
                 id="a git failure"),
    pytest.param(another_lock_of_this_thread, RepositoryBusyError, "this thread already holds", [], id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(
    failing: Callable[[Wired], AbstractContextManager[None]], error, text, ran,
):
    w = a_chained_milestone()

    with failing(w):
        with pytest.raises(error) as refresh:
            w.app.ports.runs.steps.refresh_repository(REPO)
        raised = refused(w, error, ran=ran, reads=STORE_READS)

    assert (str(raised), text in str(raised)) == (str(refresh.value), True)


def test_a_resume_refreshes_no_git_and_takes_its_base_prefix_and_bound_from_the_record():
    w = a_chained_milestone()
    loaded = an_escalated_run(w)

    pre = accepted(w)

    assert (
        pre.run_id, pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.resumed, pre.run_record.status,
        pre.run_record.milestone_id,
    ) == (RESUME_RUN_ID, "main", PREFIX, 3, loaded, "started", w.ids[MILESTONE_TITLE])


def test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs():
    w = a_milestone_with_a_run(base_branch="pstack-integrate")

    pre = resumed(w, milestone="Milestone 9", base_branch="main", branch_prefix="zz", max_concurrent=9)

    assert (pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.milestone_card.id) == (
        "pstack-integrate", PREFIX, 3, w.ids[MILESTONE_TITLE],
    )


def test_a_resume_writes_the_passed_suite_into_the_record():
    w = a_chained_milestone()
    an_escalated_run(w, verify=["old"])

    pre = resumed(w, commands=("new",), allow_no_verification=True)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, verify=["new"], allow_no_verification=True), 3,
    )


def test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise():
    w = a_chained_milestone()
    an_escalated_run(w, launcher="direct", isolation_warning=FALLBACK_WARNING)

    kept = resumed(w)
    replaced = resumed(w, launcher="unshare", isolation_warning=None)

    assert ((kept.run_record.config.launcher, kept.run_record.config.isolation_warning), replaced.run_record.config) == (
        ("direct", FALLBACK_WARNING), RunConfig(max_concurrent_stories=3, launcher="unshare"),
    )


def test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, harness_timeout=600.0, harness_timeouts={"review": 900.0})

    pre = accepted(w, partial(resumed, harness_override=(None, {"implement": 1200.0})))

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts, pre.resumed) == (
        None, {"implement": 1200.0}, loaded,
    )


def test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one():
    w = a_milestone_with_a_run(milestone_id=None)

    pre = resumed(w)

    assert (pre.run_record.milestone_id, pre.resumed.milestone_id) == (w.ids[MILESTONE_TITLE], None)


def test_a_resume_is_not_refused_by_its_own_claims():
    w = a_chained_milestone()
    an_escalated_run(w)
    claim = card_claim(w.ids["Story 1 subtask 1"])
    held(w, claim, run_id=RESUME_RUN_ID)

    pre = accepted(w)

    assert (pre.run_id, claim in pre.keys, holder_of(w, claim)) == (RESUME_RUN_ID, True, RESUME_RUN_ID)


def test_a_resume_is_refused_by_another_live_runs_claim():
    w = a_chained_milestone()
    an_escalated_run(w)
    claim = card_claim(w.ids["Story 1 subtask 1"])
    held(w, claim)

    error = refused(w, ClaimedError, resumed, reads=STORE_READS + 1)

    assert (error.key, error.run_id) == (claim, OTHER_RUN)


def test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan():
    w = a_board(story(1), story(2))
    an_escalated_run(w)

    pre = accepted(w)

    assert (edges(pre.plan), pre.keys, pre.run_record.config.story_id) == (
        [(w.ids["Story 1"], []), (w.ids["Story 2"], [])],
        [
            *(card_claim(w.ids[title]) for title in (MILESTONE_TITLE, "Story 1 subtask 1", "Story 2 subtask 1")),
            branch_claim(INTEGRATE),
        ],
        None,
    )


def test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story():
    w = a_board(story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=["Story 1"]), story(3))
    blocker, selected, s1, s2 = (
        w.ids[title] for title in ("Story 1", "Story 2", "Story 2 subtask 1", "Story 2 subtask 2")
    )
    first, last = branch_of(w, "Story 2 subtask 1"), branch_of(w, "Story 2 subtask 2")
    tip = branch_of(w, "Story 1 subtask 2")
    git(REPO, "branch", tip, "main")
    loaded = an_escalated_run(w, story_id=selected)

    pre = accepted(w, ran=[lookup(tip)])

    assert (
        edges(pre.plan), wave_ids(pre.levels), pre.levels[0][0].bases, pre.tips, pre.keys, pre.run_id, pre.resumed,
        pre.run_record.config.story_id, (pre.run_record.status, pre.run_record.milestone_id),
    ) == (
        [(blocker, []), (selected, [blocker])],
        [[selected]],
        {s1: tip, s2: first},
        [{"story": selected, "tip": last}],
        [*(card_claim(each) for each in (w.ids[MILESTONE_TITLE], selected, s1, s2)), branch_claim(first), branch_claim(last)],
        RESUME_RUN_ID,
        loaded,
        selected,
        ("started", w.ids[MILESTONE_TITLE]),
    )


def test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story():
    w = a_board(story(1))
    an_escalated_run(w, story_id=w.ids["Story 1"], verify=["old"])

    pre = resumed(w, commands=["new"], allow_no_verification=False)

    assert pre.run_record.config == RunConfig(max_concurrent_stories=3, story_id=w.ids["Story 1"], verify=["new"])


def test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone():
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    pre = accepted(w, ran=[lookup(branch_of(w, "Story 1 subtask 1"))])

    assert (edges(pre.plan), pre.levels[0][0].bases) == (
        [(w.ids["Story 2"], [])], {w.ids["Story 2 subtask 1"]: "main"},
    )


@pytest.mark.parametrize("story_of", [
    pytest.param(lambda w: NO_CARD, id="deleted"),
    pytest.param(lambda w: w.ids["Story 5"], id="reparented"),
])
def test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable(story_of):
    w = a_board(story(1, subtasks=2), [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE)])
    gone = story_of(w)
    an_escalated_run(w, story_id=gone)

    error = refused(w, NotResumableError, resumed)

    assert str(error) == (
        f"run {RESUME_RUN_ID!r} runs story {gone}, and milestone {w.ids[MILESTONE_TITLE]} has no story card with that id"
    )


def test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git():
    w = a_board(story(1, status="in_progress"), story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, StoryBlockedError, resumed)

    assert (error.story_id, error.blockers) == (w.ids["Story 2"], (w.ids["Story 1"],))


def test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_cards():
    w = a_board(story(1, status="canceled"), story(2))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w)

    assert (pre.plan, pre.levels, pre.tips, pre.keys) == (
        Census(MILESTONE_TITLE, []), [], [], [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1"])],
    )


def test_a_resumed_story_run_judges_only_its_story():
    w = a_board(story(1), story(2, subtasks=2, chained=False))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w)

    assert (edges(pre.plan), pre.keys) == (
        [(w.ids["Story 1"], [])],
        [
            *(card_claim(w.ids[title]) for title in (MILESTONE_TITLE, "Story 1", "Story 1 subtask 1")),
            branch_claim(branch_of(w, "Story 1 subtask 1")),
        ],
    )


def test_a_resumed_story_run_is_refused_for_its_own_story_alone():
    w = a_board(story(1, subtasks=0), story(2, subtasks=2, chained=False))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, UNCHAINED_STORY_2), w.ids)


def test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker():
    w = a_board(story(1, status="in_progress"), a_deep_story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_STORY_2), w.ids)


@pytest.mark.parametrize("of_a_story, override, timeouts", [
    pytest.param(False, None, (600.0, {"review": 900.0}), id="milestone-kept"),
    pytest.param(False, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="milestone-replaced"),
    pytest.param(True, None, (600.0, {"review": 900.0}), id="story-kept"),
    pytest.param(True, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="story-replaced"),
])
def test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts(of_a_story, override, timeouts):
    w = a_board(story(1))
    story_id = w.ids["Story 1"] if of_a_story else None
    an_escalated_run(w, story_id=story_id, harness_timeout=600.0, harness_timeouts={"review": 900.0})

    pre = resumed(w, harness_override=override)

    assert (
        pre.run_record.config.story_id, pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts,
    ) == (story_id, *timeouts)
```

- [ ] **Step 4: Run the file**

```bash
export TMPDIR=/tmp/rc68b-tmp
F=tests/modules/runs/application/services/test_milestone_preflight_service.py
timeout 300 uv run pytest -q --durations=10 $F
uv run ruff check $F
uv run pytest --collect-only -q $F | grep :: > /tmp/rc68b-after.txt
diff /tmp/rc68b-before.txt /tmp/rc68b-after.txt && echo same ids
```

Expected: `59 passed` in about 4 s, no test over 1 s (the slowest about 0.2 s); `All checks passed!`; `same ids`. Note the
times for Step 9.

- [ ] **Step 5: See each test fail for the right reason**

A migrated test is green from the start, so break the code under it instead and see the tests that own the behaviour
fail. Save this as `/tmp/rc68b-mutate.py` (it is not committed; it puts each file back even when a run fails):

```python
import pathlib
import re
import subprocess

RUNS = pathlib.Path("unlit/modules/runs/application")
PREFLIGHT = RUNS / "services/milestone_preflight_service.py"
CENSUS = RUNS / "services/story_census_service.py"
SHAPE = RUNS / "logic/unchained_subtasks.py"
TESTS = "tests/modules/runs/application/services/test_milestone_preflight_service.py"
REFRESH = "            self._upkeep.refresh_git(root)\n"
CLOCK = "            started_at = self._clock.now()\n"
LOADED = "            resumed = self._resume.resumable_milestone_run(resume_run_id, root)\n"
ROOTS = "        roots = self._board"
OVERRIDDEN = "with_harness_override(resumed, harness_override)"
ONLY = "        assert_card_shape(tree, only=story.id)\n"
TIPS = "        tips = blocker_tips(full.stories, selected, branch_prefix=branch_prefix)\n"
MUTANTS = {
    "refresh before the board": (PREFLIGHT, ROOTS, "        self._upkeep.refresh_git(root)\n" + ROOTS),
    "a resume refreshes git": (PREFLIGHT, LOADED, REFRESH + LOADED),
    "no input check": (PREFLIGHT, "            if missing:", "            if False:"),
    "no root check": (PREFLIGHT, "        if not root.is_absolute():", "        if False:"),
    "clock before the refresh": (PREFLIGHT, REFRESH + CLOCK, CLOCK + REFRESH),
    "the passed base": (PREFLIGHT, "            base_branch = resumed.base_branch\n", ""),
    "the passed bound": (PREFLIGHT, "            max_concurrent = resumed.config.max_concurrent_stories\n", ""),
    "the recorded suite": (PREFLIGHT, '{"verify": list(commands), "allow', '{"allow'),
    "the passed launcher always": (PREFLIGHT, "            if launcher is not None:\n", "            if True:\n"),
    "no override": (PREFLIGHT, OVERRIDDEN, "resumed"),
    "an override always": (PREFLIGHT, OVERRIDDEN, "with_harness_override(resumed, harness_override or (None, {}))"),
    "no milestone stamped": (PREFLIGHT, '                "milestone_id": milestone_card.id,\n', ""),
    "its own claims refuse": (PREFLIGHT, "excluding=None if resumed is None else resumed.id", "excluding=None"),
    "no claim check": (PREFLIGHT, "        if holder is not None:", "        if False:"),
    "no story cut": (PREFLIGHT, "story_id = None if resumed is None else resumed.config.story_id", "story_id = None"),
    "every story judged": (CENSUS, ONLY, "        assert_card_shape(tree)\n"),
    "shape after the blockers": (CENSUS, (ONLY, TIPS), ("", TIPS + ONLY)),
    "out of play judged": (SHAPE, "is_out_of_play(story.status)", "False"),
}
for name, (path, old, new) in MUTANTS.items():
    whole = path.read_text(encoding="utf-8")
    broken = whole
    for before, after in zip(*((each,) if isinstance(each, str) else each for each in (old, new)), strict=True):
        assert before in broken, name
        broken = broken.replace(before, after, 1)
    try:
        path.write_text(broken, encoding="utf-8")
        out = subprocess.run(["uv", "run", "pytest", "-q", "--tb=no", TESTS], capture_output=True, text=True).stdout
    finally:
        path.write_text(whole, encoding="utf-8")
    print(f"== {name}")
    print("\n".join(re.sub(r"^FAILED .*::| - .*", "", line) for line in out.splitlines() if line.startswith("FAILED")))
```

Run: `TMPDIR=/tmp/rc68b-tmp timeout 550 python3 /tmp/rc68b-mutate.py; git status --short unlit` (about 2 minutes; give the
call a 10-minute timeout).

Expected: no line from `git status`, and at least these tests of the second half under each mutant (tests of the first
half fail under some too):

| Mutant | Fails |
|---|---|
| refresh before the board | the first four rows and the last of `test_a_refusal_leaves_nothing_behind`, the five rows of `test_a_fresh_run_missing_an_input_...` (their second call reaches the board), both rows of `test_a_failed_refresh_...`, and the tests that use `accepted` or `refused` on a resume |
| a resume refreshes git | the three resume rows of `test_a_refusal_leaves_nothing_behind`, both rows of `test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable`, and the tests that use `accepted` or `refused` on a resume |
| no input check | the four rows `no milestone`, `no base branch`, `no branch prefix`, `two missing, both named` |
| no root check | the row `a relative root` |
| clock before the refresh | both rows of `test_a_failed_refresh_propagates_with_no_clock_read_and_no_record` |
| the passed base | `test_a_resume_refreshes_no_git_...`, `test_a_resume_keeps_its_recorded_stacked_base_...`, `test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone` |
| the passed bound | `test_a_resume_refreshes_no_git_...`, `test_a_resume_keeps_its_recorded_stacked_base_...`, `test_a_resume_writes_the_passed_suite_into_the_record` |
| the recorded suite | `test_a_resume_writes_the_passed_suite_into_the_record`, `test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story` |
| the passed launcher always | `test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise`, and the two suite tests |
| no override | `test_a_resume_with_a_harness_override_replaces_both_timeouts_...`, the rows `milestone-replaced`, `story-replaced` |
| an override always | the rows `milestone-kept`, `story-kept` |
| no milestone stamped | `test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one` |
| its own claims refuse | `test_a_resume_is_not_refused_by_its_own_claims` |
| no claim check | `test_a_resume_is_refused_by_another_live_runs_claim` |
| no story cut | the seven functions `test_a_resumed_story_run_*` other than the suite one and the shape-before-blocker one |
| every story judged | `test_a_resumed_story_run_judges_only_its_story`, `test_a_resumed_story_run_is_refused_for_its_own_story_alone` |
| shape after the blockers | `test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker` |
| out of play judged | `test_an_out_of_play_misshapen_story_is_not_judged` |

Every one of the 23 functions fails under at least one mutant. If one does not, fix its `given`, not the mutant.

- [ ] **Step 6: The map rows**

Six notes of `docs/project/engine-test-map/test_orchestrate.md` name what the fakes did. Save this patch as
`/tmp/rc68b-map.patch` and run `git apply --unidiff-zero /tmp/rc68b-map.patch`, or edit each row to its `+` text:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index bd1a5725..2c4ac622 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -579 +579 @@ Not built here:
-| `test_a_milestone_resume_is_refused_before_the_store_opens_while_a_live_run_claims_its_card:6071` | reshaped | `PF::test_a_resume_is_refused_by_another_live_runs_claim` | "before the store opens" is `records.journal == []` |
+| `test_a_milestone_resume_is_refused_before_the_store_opens_while_a_live_run_claims_its_card:6071` | reshaped | `PF::test_a_resume_is_refused_by_another_live_runs_claim` | "before the store opens" is the store's events and its run, the same before and after |
@@ -755,4 +755,4 @@ Not built here:
-| `test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story:10561` | reshaped | `PF::test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story` | the branch lookup is `refs` on `FakeWorkflowSteps` in place of `_branches` |
-| `test_a_resumed_story_preflight_writes_the_passed_suite_and_keeps_its_story:10596` | reshaped | `PF::test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story` | the branch lookup is `refs` on `FakeWorkflowSteps` in place of `_branches` |
-| `test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone:10619` | reshaped | `PF::test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone` | the branch lookup is `refs` on `FakeWorkflowSteps` in place of `_branches` |
-| `test_a_resumed_milestone_run_without_a_story_keeps_the_whole_milestone_plan:10638` | reshaped | `PF::test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan` | "the story path is not taken" is that no `ref_exists` is asked and `keys` are `milestone_claims` |
+| `test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story:10561` | reshaped | `PF::test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story` | `_branches` is a branch made in the repository; the one lookup is read from git's own trace |
+| `test_a_resumed_story_preflight_writes_the_passed_suite_and_keeps_its_story:10596` | reshaped | `PF::test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story` | the story has no blocker, so no branch stands for `_branches` |
+| `test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone:10619` | reshaped | `PF::test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone` | `_branches` is a repository without the branch; the one lookup is read from git's own trace |
+| `test_a_resumed_milestone_run_without_a_story_keeps_the_whole_milestone_plan:10638` | reshaped | `PF::test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan` | "the story path is not taken" is that git's own trace names no lookup and `keys` are `milestone_claims` |
@@ -760 +760 @@ Not built here:
-| `test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git:10682` | moved | `PF::test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git` | "before git": no `ref_exists`, no refresh |
+| `test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git:10682` | moved | `PF::test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git` | "before git" is no `git` in git's own trace |
```

- [ ] **Step 7: Check that nothing lost its last user**

```bash
export TMPDIR=/tmp/rc68b-tmp
F=tests/modules/runs/application/services/test_milestone_preflight_service.py
grep -cE 'Rig|rig\b|FakeRun|FakeWorkflow|a_plan_id|seed_|ROOT|REFRESHED' $F
for name in FakeRunsBoard FakeRunRecords FakeWorkflowSteps seed_milestone seed_story seed_misshapen_story shape_problem branch_of; do
  echo "$name: $(grep -rlw "$name" tests/modules/runs --include='*.py' | grep -vc board_seeds.py)"; done
timeout 300 uv run pytest -q tests/architecture
```

Expected: `0`; every other count at least 1, so no fake, port test, seed or `LEGACY_RUNS` entry is deleted; the
architecture tests pass (about 40 s).

- [ ] **Step 8: Gates**

The suite takes about 5 minutes, so give the call a 10-minute timeout:

```bash
export TMPDIR=/tmp/rc68b-tmp
timeout 590 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```

Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 9: Commit**

Put the times Step 4 measured in the `Time:` line.

```bash
git add tests docs/project/engine-test-map
git commit -F - <<'MSG'
tests(runs): the rest of milestone_preflight_service runs the real code

Every test from test_an_out_of_play_misshapen_story_is_not_judged to the end of the file runs MilestonePreflightService
over the wired program: a resumed run is recorded in and read back from the real store, a claim is a live lease the store
holds, a done blocker's tip is a real git branch, a failing refresh is an origin that is not there, a busy repository is a
git lock the harness refuses because this thread holds another one, and a board that is down is a board never made. The
lookups and the refresh are read from git's own trace; that nothing is written is the store's events and run, the cards'
statuses and comments and the repository's refs, the same before and after. The file's old rig and builders are gone. No
fake or seed loses its last user, so LEGACY_RUNS is unchanged. No id is dropped.

The code wins: the store reads the clock once to judge the leases of a claim check, so a preflight that gets that far
reads it once more than the service does; a failing refresh is compared by its text with the same refresh made directly,
and the loaded run by equality, not by identity; a started blocker is the board's in_progress.

Map: six notes of test_orchestrate.md say what the tests assert now in place of the fakes.

Time: the file's 59 tests in about 4 s with temporary files in RAM, about 70 ms each, none over 1 s (slowest 0.2 s).

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

---

## Self-review against the card

- The second half over `wired(...)`, cut at the named function, ids kept: Steps 2, 3 and 4; none dropped.
- Recipe steps 1 to 9: Step 1; 2 and 3 (wiring, assertions, real failures); 5; 7; 4 and 7; 8 and 9.
- Old builders whose last user goes: `Rig`, `a_rig`, `a_seeded_rig`, `a_recorded_run`, `a_holder`, `two_milestone_threes`
  and the old `recorded`, `lookup` and `a_sibling_cycle`, all in Step 2.
- Map rows: Step 6. Time: Step 4 and the commit body.
- No new fake, no `#` comment, no wall clock, no change left under `unlit/`.
- Seen, not changed here: `traced`, `trail`, `held`, `a_missing_origin` and `another_lock_of_this_thread` stand in several
  preflight test files. Moving them to `wired.py` would edit files of other cards; report it.
