# RC.73a tests(runs): test_milestone_run_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_milestone_run_service.py` from the top of the
file through `test_a_cancel_with_an_escalated_lane_lists_its_escalation` runs the real code over `wired(...)`, every id kept.

**Architecture:** the milestone `M` and its stories are on the real board; `run_milestone(w)` runs the real
`MilestoneRunService` over the real preflight, engine, lanes, walker, store and `git`; the agent, the suite's answers and the
controls asked through the real controller steer it. `Wired.engine` and `Wired.milestone_runs` gain an optional `supervisors`
factory, as `Wired.task_resumes` has `drivers`, so a test can ask a control once the run is held and before a lane starts. The
new helpers stand beside the old rig, which the second half (RC.73b) still uses.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`e4896dab`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 64 tests pass, six runs in a row in
about 7 to 8.5 s with temporary files in RAM, the slowest about 0.6 s, and in 24 copies at once; every flip of Task 2 Step 5
and every mutant of its table turns its tests red; with the whole change in place `uv run pytest -q` answered 16028 passed in
273 s, and `ruff` and `xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.73a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 73, the first card
of its split.

**Deliverable:** every test function from the top of the file through
`test_a_cancel_with_an_escalated_lane_lists_its_escalation` runs the real code over `wired(...)`, with its ids kept or named
under `Dropped:`. RC.73b migrates from `test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` to the end.
Where both halves use a builder, this card adds the wired version beside the old one under a new name; RC.73b removes the old
one. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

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

**Out of scope:** the second half of this file; the other Story G batches; other modules' tests; `tests/fakes/`;
`tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of `unlit/`.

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
- Run the tests with temporary files in RAM (`export TMPDIR=/tmp` where `/tmp` is a tmpfs); on disk they take several times
  as long.

## Review Focus

All five are exercised by a test of Task 2:

1. A pause that lands after the last lane finished must still skip Integrate and leave the run resumable: row
   `pause-after-last-lane`, asked once `b1` is `done` on the board, reports nothing parked and leaves no integration branch.
2. A cancel beside an escalated lane must not lose the escalation: `cancel-with-an-escalated-lane` and
   `test_a_cancel_with_an_escalated_lane_lists_its_escalation`.
3. A relaunch after a red final verification must not drive finished work again nor merge twice: the relaunch test reads the
   launches of both runs and the second report.
4. Relaunching an integrated milestone must not move the integration branch: the test compares its commit.
5. An Integrate that raises must leave the run free to be taken again and never `done`: no live lease, one `started` row, no
   run-end comment.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `rig.journal`, `rig.board.board.calls`, `rig.outbox.calls` empty | the data folder holds the same files before and after, the clock was never read, no agent launched; the board was never made, so a read of it would raise another error |
| `rig.driven()` | `launched(w)`, the subtasks agents were launched for, and `driven(w)`, with the base the store recorded |
| `rig.runs()` | `run_rows(w)`, the `run_upsert` events of the store |
| `merge_tip`, `verify_suite` entries | the merge commits of the integration branch, and the folder of each run of the suite |
| `("release", TOKEN)` last | `live_lease` answers `None` |
| `SubtaskDrive("escalated", ...)` | a review that leaves a blocker |
| `SubtaskDrive(warnings=...)` | a review that misreports its plan hash |
| `rig.integrate_ends.append(GAVE_UP)` | a resolver that writes no valid result for the merge of `C` |
| `rig.steps.verdict = RED` | the suite's last run fails |
| `rig.steps.merges[...] = RuntimeError` | a file where the integration worktree goes: the real `git` refuses, `WorkflowStepError` |
| `rig.records.controls`, `stop.request(...)` in a drive | `pause` and `cancel` of the real controller, asked as the supervisor is built, during the review of `a1`, or once `b1` is done |

Where the real code differs from the fakes, the code wins: the agents of two stories that do not depend on each other write
one file, so a clean run resolves the merge of `B` and the conflict names `IMPLEMENTATION.md`; a subtask with no suite and no
opt-out is refused, so the runs here verify with `true`; a relaunch finds every tip merged, so it resolves nothing.

The row `cancel` asks its cancel before the lanes start, not inside the first drive: the watcher that applies a control looks
once a second, so a control asked inside a drive is applied there only by chance.

## File structure

- Modify: `tests/modules/runs/application/wired.py` (`Wired.engine`, `Wired.milestone_runs`: the `supervisors` factory)
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py` (imports, three old names only the first half
  used, the new helpers, the first half's tests)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (five notes)

No file is created. No fake is deleted: the second half, `test_milestone_engine_service.py` and `story_rig.py` still name them,
so `LEGACY_RUNS` is unchanged.

---

### Task 1: `wired.py` takes a supervisor factory

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Test: `tests/modules/runs/application/test_wired.py` (unchanged; Task 2 uses the new argument)

**Interfaces:**
- Consumes: `SuperviseFactory = Callable[[Run, RunCommentService], SuperviseService]` of
  `unlit/modules/runs/application/services/milestone_engine_service.py`.
- Produces: `Wired.engine(supervisors: SuperviseFactory | None = None) -> MilestoneEngineService`,
  `Wired.milestone_runs(supervisors: SuperviseFactory | None = None) -> MilestoneRunService`.

- [ ] **Step 1: Record the ids of the file to migrate**

```bash
export TMPDIR=/tmp
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py > /tmp/before.txt
tail -1 /tmp/before.txt
```

Expected: `64 tests collected`.

- [ ] **Step 2: Add the factory**

Apply this diff to `tests/modules/runs/application/wired.py`:

```diff
diff --git a/tests/modules/runs/application/wired.py b/tests/modules/runs/application/wired.py
index fc4c783b..d3647d27 100644
--- a/tests/modules/runs/application/wired.py
+++ b/tests/modules/runs/application/wired.py
@@ -42,5 +42,5 @@ from unlit.modules.runs.application.services.hand_off_service import HandOffServ
 from unlit.modules.runs.application.services.integration_service import IntegrationService
 from unlit.modules.runs.application.services.lane_service import LaneService
-from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
+from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService, SuperviseFactory
 from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
 from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
@@ -249,5 +249,7 @@ class Wired:
         return CardPreflightService(ports.records, ports.board, self.fakes.clock, CardBranchService(ports.steps))
 
-    def engine(self) -> MilestoneEngineService:
+    def engine(self, supervisors: SuperviseFactory | None = None) -> MilestoneEngineService:
+        """An engine as `bootstrap/` builds it, its lanes' supervisor made by `supervisors` (`self.supervisors` when none is
+        given)."""
         ports = self.app.ports.runs
         comments = self._comments()
@@ -255,5 +257,6 @@ class Wired:
             ports.records, PlanRecordService(ports.records), RepositoryUpkeepService(ports.steps),
             MilestoneResumeService(ports.records), comments, partial(RunCommentService, comments, self.fakes.clock),
-            self.supervisors, self.integrations, self.fakes.clock, ports.steps.workflow_digests,
+            self.supervisors if supervisors is None else supervisors, self.integrations, self.fakes.clock,
+            ports.steps.workflow_digests,
         )
 
@@ -262,6 +265,7 @@ class Wired:
         return StoryRunService(self.preflights(), self.engine())
 
-    def milestone_runs(self) -> MilestoneRunService:
-        return MilestoneRunService(self.milestone_preflights(), self.engine())
+    def milestone_runs(self, supervisors: SuperviseFactory | None = None) -> MilestoneRunService:
+        """A milestone run over `milestone_preflights()` and `engine(supervisors)`."""
+        return MilestoneRunService(self.milestone_preflights(), self.engine(supervisors))
 
     def board_runs(self) -> BoardRunService:
```

- [ ] **Step 3: See that nothing changed for the callers**

Run: `uv run pytest -q tests/modules/runs/application/test_wired.py tests/modules/runs/application/services/test_story_run_service.py`
Expected: all pass.

This task has no commit of its own: the argument gets its first user in Task 2, and the two go in one commit.

### Task 2: the first half runs the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_milestone_run_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`

**Interfaces:**
- Consumes: `Wired.milestone_runs(supervisors=None)` of Task 1; `wired`, `git`, `CardSeed`, `SPREAD_UUIDS` of `wired.py`.
- Produces, for RC.73b: `a_story`, `a_board`, `two_stories`, `two_stories_and_their_dependent`, `playing`, `verifying`,
  `run_milestone`, `run_asked_at_the_start`, `run_rows`, `launched`, `driven`, `suites`, `merged_into_the_integration`,
  `ended`, `the_base_of_c`, as Step 2 defines them.

- [ ] **Step 1: Replace the imports and drop three old names**

Replace everything above `C, C1 = a_plan_id(3), a_plan_id(31)` with:

```python
import asyncio
import json
import shlex
import threading
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play, ScriptedAgent
from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, branch_of, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    CLEAN_MERGE,
    MILESTONE_RUN_ID,
    ROOT,
    RUN_ID,
    TASK_DIGEST,
    TOKEN,
    A,
    B,
    Rig,
    a_bare_rig,
    a_milestone_rig,
    a_recorded_milestone_run,
    post,
    run_end,
    started_run,
)
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_checkpoint, a_plan_id
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import BoardLockError, WorkflowStepError
from unlit.modules.runs.domain.models import CheckConfig, Run
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict
```

Then delete these three definitions, which only the first half used: the constants `CONFLICT` and `GAVE_UP`, the constant
`CLEAN_ORDER` (a `frozenset` over three lines), and the function `turning_red`. Keep every other old constant and helper.

Delete also the line `HANG_GUARD = 30.0` in the second half (above `def holding_up`), with the two blank lines after it: Step 2
defines it higher up, with the same value.

- [ ] **Step 2: Add the new helpers**

Put this block after `def run_ends`, in front of the first test:

```python
HANG_GUARD = 30.0
BLOCKED = Answers({"unresolved_blockers": ["b1"]})
"""The review that leaves a blocker, so its subtask's walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
GREEN_SUITE, RED_SUITE = a_result(), a_result("1 failed", 1)
NO_FINDINGS = (["uv", "run", "pytest", "-q"], a_result('{"findings": []}'))
"""The command of `CHECK`, printing a findings document with no finding."""
BOTH_WRITE = "IMPLEMENTATION.md"
"""The file every implementing agent writes, so the branches of two stories that do not depend on each other conflict."""
INTEGRATED_BRANCH = integration_branch(PREFIX)
INTEGRATED_WORKTREE = worktree_for(REPO, INTEGRATED_BRANCH)
Call = Callable[[], object]


class CallingAgent(ScriptedAgent):
    """A scripted agent that calls `calls[card, phase]`, when there is one, before it plays a launch of `phase` for the
    card id `card`."""

    def __init__(self, plays: Mapping[str, Sequence[Play]], calls: Mapping[tuple[str, str], Call]) -> None:
        super().__init__(plays)
        self.calls = dict(calls)

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        attempt = stdout_path.parent
        self.calls.get((attempt.parent.name, attempt.name.partition(".")[0]), lambda: None)()
        return super().play(argv, cwd, stdout_path)


class DoneClock(FakeClock):
    """A clock at `NOW` that calls `call` once, at its first reading after the card titled `title` is `done` on the board
    of `w`."""

    def __init__(self, w: Wired, title: str, call: Call) -> None:
        super().__init__(NOW)
        self.w = w
        self.title = title
        self.call: Call | None = call

    def now(self) -> Any:
        call = self.call
        if call is not None and self.w.statuses()[self.title] == "done":
            self.call = None
            call()
        return super().now()


def a_story(title: str, *subtasks: str, blocked_by: Sequence[str] = (), done: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of the story `title` of the milestone `M`, blocked by the stories `blocked_by`, with `subtasks`, each
    blocked by the one before it; each card titled in `done` is `done`."""
    return [
        CardSeed(title, parent="M", blocked_by=blocked_by, status="done" if title in done else None),
        *(
            CardSeed(each, parent=title, blocked_by=subtasks[k - 1:k] if k else (), status="done" if each in done else None)
            for k, each in enumerate(subtasks)
        ),
    ]


def a_board(*stories: Sequence[CardSeed]) -> Wired:
    """The program over `REPO` at `NOW` with the milestone `M` and `stories` on its board, every card with its own short
    id, every worktree a run of `M` may cut a directory of the command runner, and `bwrap` able to start; `REPO` is
    located."""
    w = wired(
        cards=[CardSeed("M"), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS, probes={"bwrap": 0},
    )
    w.fakes.commands.directories.update(
        str(worktree_for(REPO, name))
        for name in (INTEGRATED_BRANCH, *(of(w, title) for of in (branch, base) for title in w.ids))
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def two_stories() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`) and `B` (`b1`)."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1"))


def two_stories_and_their_dependent() -> Wired:
    """`a_board` of `A` (`a1`, then `a2`), `B` (`b1`), and `C` (`c1`) blocked by both."""
    return a_board(a_story("A", "a1", "a2"), a_story("B", "b1"), a_story("C", "c1", blocked_by=["A", "B"]))


def branch(w: Wired, title: str) -> str:
    """The branch of the subtask `title`."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, "todo"))


def base(w: Wired, title: str) -> str:
    """The branch of the merged base of the story `title`."""
    return f"{PREFIX}/base-{w.ids[title][:8]}"


def finished(w: Wired, *subtasks: str) -> None:
    """The branch of each of `subtasks`, cut from `main` with one commit that adds `<subtask>.txt`."""
    for title in subtasks:
        git(REPO, "checkout", "-q", "-b", branch(w, title), "main")
        (REPO / f"{title}.txt").write_text(f"{title}\n", encoding="utf-8")
        git(REPO, "add", "--all")
        git(REPO, "commit", "-q", "-m", f"finish {title}")
    git(REPO, "checkout", "-q", "main")


def playing(
    w: Wired,
    plays: Mapping[str, Sequence[Play]] | None = None,
    calls: Mapping[tuple[str, str], Call] | None = None,
) -> None:
    """`w` launches from now on an agent that plays `plays` and makes `calls`, each keyed by a card's title and a
    phase."""
    by_card = {(w.ids[title], phase): call for (title, phase), call in (calls or {}).items()}
    w.fakes.launcher.agent = CallingAgent(plays or {}, by_card)


def verifying(w: Wired, *answers: object) -> None:
    """The suite `true` answers `answers` from now on, one a run, its last one repeating."""
    w.fakes.commands.answers = [(["true"], list(answers))]


def run_of_m(w: Wired) -> dict[str, Any]:
    """What a fresh run of `M` is asked with: `REPO`, `main`, `PREFIX` and the suite `true`."""
    return {"milestone": w.ids.get("M", "M"), "root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "commands": ["true"]}


def run_milestone(w: Wired, **overrides: Any) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`."""
    return w.milestone_runs().run(**{**run_of_m(w), **overrides})


def run_id(w: Wired) -> str:
    return mint_run_id(w.ids["M"], NOW)


def ask(w: Wired, *commands: Command) -> None:
    """Ask each of `commands` of the held run of `M` through the real controller, in order."""
    for command in commands:
        answer = w.runs.cancel(CancelRun(run_id(w), REPO)) if command == "cancel" else w.runs.pause(PauseRun(run_id(w), REPO))
        assert isinstance(answer, ControlRequested), answer


def run_asked_at_the_start(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after it was recorded and before any lane
    started."""

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        ask(w, *commands)
        return w.supervisors(run, poster)

    return w.milestone_runs(supervisors).run(**run_of_m(w))


def run_asked_during_a_blocked_review(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of while the review of `a1`, which leaves a blocker,
    ran."""
    playing(w, {"review": [BLOCKED]}, {("a1", "review"): partial(ask, w, *commands)})
    return run_milestone(w)


def run_asked_after_the_last_drive(w: Wired, *commands: Command) -> dict[str, Any]:
    """The report of a fresh run of `M` that `commands` were asked of after the walk of `b1`, the last one, ended and
    before its lane did."""
    w.fakes.clock = DoneClock(w, "b1", partial(ask, w, *commands))
    return run_milestone(w)


def stored(w: Wired, run: str | None = None) -> Run:
    """The run `run` as the store holds it now; the run of `M` at `NOW` when none is given."""
    found = w.run(run_id(w) if run is None else run)
    assert found is not None
    return found


def written(w: Wired, *kinds: str) -> list[dict[str, Any]]:
    """What each event of `kinds` the store took says, of every run, oldest first."""
    with w.app.run_store.connect() as connection:
        rows = connection.execute("SELECT kind, payload FROM events ORDER BY seq").fetchall()
    return [json.loads(row["payload"]) for row in rows if row["kind"] in kinds]


def run_rows(w: Wired) -> list[str]:
    """The status of each run row the store took, of every run, oldest first."""
    return [row["status"] for row in written(w, "run_upsert")]


def launched(w: Wired) -> list[str]:
    """The title of each subtask an agent was launched for, in the order of their first launches."""
    titles = {card: title for title, card in w.ids.items() if title.islower()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    cards = dict.fromkeys(launch.brief.parent.parent.name for launch in agent.launches)
    return [titles[card] for card in cards if card in titles]


def driven(w: Wired) -> list[tuple[str, str]]:
    """Each subtask of `launched` with the branch the store says it is based on."""
    bases = {row.card_id: row.base_branch for story in stored(w).stories for row in story.subtasks}
    return [(title, bases[w.ids[title]]) for title in launched(w)]


def suites(w: Wired) -> list[str]:
    """The folder of each run of the suite `true`, in order."""
    return [cwd for argv, cwd, _ in w.fakes.commands.calls if argv == ["true"]]


def merged_into_the_integration(w: Wired) -> list[str]:
    """The branch each merge commit of the integration branch's first-parent line took in, oldest first; empty when there
    is no such branch."""
    if not git(REPO, "branch", "--list", INTEGRATED_BRANCH).strip():
        return []
    subjects = git(REPO, "log", "--first-parent", "--merges", "--reverse", "--format=%s", INTEGRATED_BRANCH)
    return [subject.split("'")[1] for subject in subjects.splitlines()]


def ended(w: Wired, report: dict[str, Any], total: int) -> str:
    """The run-end comment of the run of `M` that answered `report`, `total` subtasks planned."""
    [token] = [row["token"] for row in written(w, "lease_acquired")]
    return compose_run_end(
        run_id=run_id(w), milestone_id=w.ids["M"], token=token, payload={**report, "total": total},
        branch_prefix=PREFIX, base_branch="main",
    ).body


def integrated(w: Wired, *, resolved: Sequence[str]) -> dict[str, Any]:
    """The `integrated` of a report that merged `A` and `B`, the conflicts of the stories `resolved` resolved."""
    return {
        "branch": INTEGRATED_BRANCH, "worktree": str(INTEGRATED_WORKTREE), "merged": [w.ids["A"], w.ids["B"]],
        "resolved": [w.ids[title] for title in resolved],
    }


def the_base_of_c(w: Wired) -> dict[str, Any]:
    return {"story": w.ids["C"], "branch": base(w, "C"), "blockers": [w.ids["A"], w.ids["B"]]}


def data_files() -> list[Path]:
    """Every file of the data folder."""
    return sorted(path for path in DATA.rglob("*") if path.is_file())
```

- [ ] **Step 3: Replace the first half's tests**

Replace everything from `@pytest.mark.parametrize("overrides, message", [` up to, and not including,
`def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` (the old helper `pause_after_the_last_drive` goes
with it) with:

```python
@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-milestone"),
    pytest.param({"base_branch": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-base"),
    pytest.param({"branch_prefix": None}, "a fresh milestone run needs a milestone, a base branch and a branch prefix",
                 id="no-prefix"),
])
def test_a_fresh_run_with_bad_arguments_is_refused_before_anything(overrides, message):
    w = wired()
    before = data_files()

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        run_milestone(w, **overrides)

    assert (str(caught.value), data_files(), w.fakes.clock.reads, w.agent.launches) == (message, before, 0, [])


def test_bad_arguments_are_refused_inside_a_running_loop_without_starting_one():
    w = wired()
    before = data_files()

    async def inside() -> str:
        with pytest.raises(ValueError, match="max_concurrent") as caught:
            run_milestone(w, max_concurrent=0)
        return str(caught.value)

    assert (asyncio.run(inside()), data_files()) == ("max_concurrent must be at least 1, got 0", before)


def test_a_clean_milestone_run_drives_in_order_integrates_and_reports():
    w = two_stories()

    report = run_milestone(w)

    assert list(report.items()) == [
        ("done", True),
        ("run_id", run_id(w)),
        ("levels", [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}]),
        ("completed", [w.ids["a1"], w.ids["a2"], w.ids["b1"]]),
        ("tips", [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}]),
        ("warnings", []),
        ("integrated", integrated(w, resolved=["B"])),
    ]
    assert driven(w) == [("a1", "main"), ("a2", branch(w, "a1")), ("b1", "main")]
    assert merged_into_the_integration(w) == [branch(w, "a2"), branch(w, "b1")]
    assert list(dict.fromkeys(suites(w))) == [
        str(worktree_for(REPO, name)) for name in (branch(w, "a1"), branch(w, "a2"), branch(w, "b1"), INTEGRATED_BRANCH)
    ]
    assert [(row["id"], row["milestone_id"], row["status"]) for row in written(w, "run_upsert")] == [
        (run_id(w), w.ids["M"], "started"), (run_id(w), w.ids["M"], "done"),
    ]
    assert [(row.get("card_id"), row["status"]) for row in written(w, "run_upsert", "story_upsert")[-2:]] == [
        ("integrate", "done"), (None, "done"),
    ]
    assert w.app.ports.runs.records.live_lease(run_id(w)) is None
    assert w.posts()["M"] == [ended(w, report, total=3)]


@pytest.mark.parametrize("overrides, config, ran", [
    pytest.param({"commands": ["uv run pytest", "uv run ruff check"]},
                 {"verify": ["uv run pytest", "uv run ruff check"], "allow_no_verification": False},
                 {"uv run pytest", "uv run ruff check"}, id="suite"),
    pytest.param({"commands": [], "allow_no_verification": True}, {"verify": [], "allow_no_verification": True}, set(),
                 id="opt-out"),
    pytest.param({"launcher": "bwrap", "isolation_warning": "bwrap is old"},
                 {"launcher": "bwrap", "isolation_warning": "bwrap is old"}, {"true"}, id="launcher"),
    pytest.param({"max_concurrent": 3}, {"max_concurrent_stories": 3}, {"true"}, id="bound"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 {"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, {"true"}, id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0}, {"max_limit_wait_hours": 6.0}, {"true"}, id="max-limit-wait"),
    pytest.param({}, {"max_limit_wait_hours": 0.0}, {"true"}, id="max-limit-wait-omitted"),
    pytest.param({"checks": CHECK}, {"check": CHECK.model_dump()}, {"true", "uv run pytest -q"}, id="checker"),
    pytest.param({"task_edits": EDITS}, {"task_edits": EDITS}, {"true"}, id="task-edits"),
])
def test_every_run_input_reaches_the_recorded_run(overrides, config, ran):
    w = a_board(a_story("A", "a1"))
    w.fakes.commands.answers = [NO_FINDINGS]
    w.fakes.commands.passing += [["uv", "run", "pytest"], ["uv", "run", "ruff", "check"]]

    report = run_milestone(w, **overrides)

    started = Run.model_validate(written(w, "run_upsert")[0])
    assert (report.get("done"), started.config.model_dump(include=set(config))) == (True, config)
    assert {shlex.join(argv) for argv, _, _ in w.fakes.commands.calls} == ran


def test_a_run_without_task_edits_records_no_task_edits_key():
    w = a_board(a_story("A", "a1"))

    run_milestone(w)

    assert ["task_edits" in row["config"] for row in written(w, "run_upsert")] == [False, False]
    assert stored(w).config.task_edits is None


def test_a_done_subtask_is_skipped_but_anchors_the_next_and_a_done_story_roots_its_dependent():
    w = a_board(
        a_story("A", "a1", "a2", done=["a1"]),
        a_story("B", "b1", done=["B", "b1"]),
        a_story("C", "c1", blocked_by=["B"]),
    )
    finished(w, "a1", "b1")

    report = run_milestone(w)

    assert (driven(w), report["completed"], report["done"]) == (
        [("a2", branch(w, "a1")), ("c1", branch(w, "b1"))], [w.ids["a2"], w.ids["c1"]], True,
    )
    assert [git(REPO, "show", f"{branch(w, title)}:{parent}.txt") for title, parent in (("a2", "a1"), ("c1", "b1"))] == [
        "a1\n", "b1\n",
    ]


def misreported(w: Wired, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    recorded = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch(w, subtask)).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def test_every_drives_warnings_reach_the_report_in_census_order():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    second_done = threading.Event()

    def until_the_second_is_done() -> None:
        assert second_done.wait(HANG_GUARD)

    w.fakes.clock = DoneClock(w, "b1", second_done.set)
    playing(
        w, {"review": [Answers({"plan_hash": "bbbbbbbb"}), Answers({"plan_hash": "aaaaaaaa"})]},
        {("a1", "explore"): until_the_second_is_done},
    )

    report = run_milestone(w, max_concurrent=2)

    assert (report["warnings"], report["completed"]) == (
        [misreported(w, "a1", "aaaaaaaa"), misreported(w, "b1", "bbbbbbbb")], [w.ids["a1"], w.ids["b1"]],
    )


@pytest.mark.parametrize("reviews, walked, level, story", [
    pytest.param([BLOCKED], ["a1"], 0, "A", id="first-level"),
    pytest.param([Passes(), Passes(), BLOCKED], ["a1", "a2", "b1"], 1, "B", id="later-level"),
])
def test_an_escalation_stops_the_run_and_reports_its_level(reviews, walked, level, story):
    w = a_board(a_story("A", "a1", "a2"), a_story("B", "b1", blocked_by=["A"]))
    playing(w, {"review": reviews})

    report = run_milestone(w)

    assert (
        launched(w), report["escalated"], report["level"], report["story"], report["subtask"], report["detail"],
        merged_into_the_integration(w), run_rows(w),
    ) == (walked, True, level, w.ids[story], w.ids[walked[-1]], BLOCKED_DETAIL, [], ["started", "escalated"])


def test_two_escalations_in_one_tick_give_one_primary():
    w = a_board(a_story("A", "a1"), a_story("B", "b1"))
    together = partial(threading.Barrier(2).wait, HANG_GUARD)
    playing(w, {"review": [BLOCKED]}, {("a1", "review"): together, ("b1", "review"): together})

    report = run_milestone(w, max_concurrent=2)

    named = [report["story"], *(each["story"] for each in report["also_escalated"])]
    assert (report["escalated"], sorted(named), len(report["also_escalated"])) == (
        True, [w.ids["A"], w.ids["B"]], 1,
    )


def an_unresolved_conflict(w: Wired) -> None:
    """The resolver finishes the merges of the base of `C` and of `B`, and not the one of `C`."""
    playing(w, {"resolve": [Passes(), Passes(), Garbles("not json")]})


def a_red_final_verification(w: Wired) -> None:
    """The suite fails in its ninth run, the last one of a clean run of `two_stories_and_their_dependent`."""
    verifying(w, *[GREEN_SUITE] * 8, RED_SUITE)


@pytest.mark.parametrize("arrange, story, files", [
    pytest.param(an_unresolved_conflict, "C", [BOTH_WRITE], id="conflict"),
    pytest.param(a_red_final_verification, None, [], id="final-verification"),
])
def test_an_integrate_escalation_is_recorded_reported_and_commented(arrange, story, files):
    w = two_stories_and_their_dependent()
    arrange(w)

    report = run_milestone(w)

    assert (
        report["escalated"], report["phase"], report["story"], report["files"], report["bases"], run_rows(w),
    ) == (True, "integrate", story and w.ids[story], files, [the_base_of_c(w)], ["started", "escalated"])
    assert merged_into_the_integration(w) == [branch(w, title) for title in (["a2", "b1"] if story else ["a2", "b1", "c1"])]
    assert w.posts()["M"] == [ended(w, report, total=4)]


def test_an_integrate_that_raises_propagates_and_the_run_is_never_done():
    w = two_stories()
    INTEGRATED_WORKTREE.parent.mkdir(parents=True)
    INTEGRATED_WORKTREE.write_text("not a worktree\n", encoding="utf-8")

    with pytest.raises(WorkflowStepError, match=f"'{INTEGRATED_WORKTREE}' already exists"):
        run_milestone(w)

    assert (launched(w), run_rows(w), w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["a1", "a2", "b1"], ["started"], [], None,
    )


def test_a_milestone_with_nothing_left_records_done_and_still_integrates():
    w = a_board(a_story("A", "a1", "a2", done=["A", "a1", "a2"]))
    finished(w, "a2")

    report = run_milestone(w)

    assert (
        report["done"], report["levels"], report["completed"], report["integrated"]["merged"], launched(w), run_rows(w),
    ) == (True, [], [], [w.ids["A"]], [], ["started", "done"])
    assert (merged_into_the_integration(w), suites(w)) == ([branch(w, "a2")], [str(INTEGRATED_WORKTREE)])


def test_a_relaunch_after_an_integrate_escalation_retries_integrate():
    w = two_stories()
    verifying(w, *[GREEN_SUITE] * 4, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["escalated"], first["phase"], first["story"]) == (True, "integrate", None)
    assert (again["done"], again["completed"], again["integrated"], again["run_id"] != first["run_id"]) == (
        True, [], integrated(w, resolved=[]), True,
    )
    assert (launched(w), run_rows(w)) == (["a1", "a2", "b1"], ["started", "escalated", "started", "done"])


def test_relaunching_an_integrated_milestone_integrates_again_from_its_tip():
    w = two_stories()
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", INTEGRATED_BRANCH)
    verified = len(suites(w))
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    assert (first["integrated"], again["integrated"]) == (integrated(w, resolved=["B"]), integrated(w, resolved=[]))
    assert (git(REPO, "rev-parse", INTEGRATED_BRANCH), suites(w)[verified:]) == (tip, [str(INTEGRATED_WORKTREE)])
    assert run_rows(w) == ["started", "done"] * 2


def test_a_lane_that_escalates_after_building_its_base_still_lists_it():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})

    report = run_milestone(w)

    assert (report["escalated"], report["story"], report["bases"], merged_into_the_integration(w)) == (
        True, w.ids["C"], [the_base_of_c(w)], [],
    )
    assert suites(w)[-1] == str(worktree_for(REPO, base(w, "C")))


@pytest.mark.parametrize("run, commands, status, shape, walked", [
    pytest.param(run_asked_at_the_start, ["pause"], "stopped", {"paused": True}, [], id="pause"),
    pytest.param(run_asked_after_the_last_drive, ["pause"], "stopped", {"paused": True, "stopped": []},
                 ["a1", "a2", "b1"], id="pause-after-last-lane"),
    pytest.param(run_asked_at_the_start, ["cancel"], "canceled", {"canceled": True}, [], id="cancel"),
    pytest.param(run_asked_at_the_start, ["pause", "cancel"], "canceled", {"canceled": True}, [],
                 id="cancel-after-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["pause"], "escalated", {"escalated": True, "control": "pause"},
                 ["a1"], id="escalation-under-pause"),
    pytest.param(run_asked_during_a_blocked_review, ["cancel"], "canceled", {"canceled": True}, ["a1"],
                 id="cancel-with-an-escalated-lane"),
])
def test_a_pause_or_cancel_ends_the_run_before_integrate(run, commands, status, shape, walked):
    w = two_stories()

    report = run(w, *commands)

    assert ({key: report.get(key) for key in shape}, launched(w), run_rows(w)) == (shape, walked, ["started", status])
    assert ("integrated" in report, merged_into_the_integration(w)) == (False, [])
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_a_cancel_with_an_escalated_lane_lists_its_escalation():
    w = two_stories()

    report = run_asked_during_a_blocked_review(w, "cancel")

    assert report["escalations"] == [
        {"level": 0, "story": w.ids["A"], "subtask": w.ids["a1"], "failed_phase": "review", "detail": BLOCKED_DETAIL},
    ]
```

- [ ] **Step 4: Run the file**

```bash
uv run ruff check tests
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_milestone_run_service.py
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py > /tmp/after.txt
diff <(grep :: /tmp/before.txt) <(grep :: /tmp/after.txt) && echo same ids
```

Expected: `64 passed`, no test over 1 s, `same ids`. With an id gone, stop: no `Dropped:` line is planned.

- [ ] **Step 5: See each test fail for the right reason**

Save this as `/tmp/flip.py` (outside the repository) and run `python3 /tmp/flip.py` from the repository's root. It flips one
expected value of every test of the first half, runs the file, and puts the file back:

```python
from pathlib import Path
import subprocess
FILE = Path("tests/modules/runs/application/services/test_milestone_run_service.py")
FLIPS = [
    ("== (message, before, 0, [])", "== (message, before, 1, [])"),
    ('("max_concurrent must be at least 1, got 0", before)', '("max_concurrent must be at least 2, got 0", before)'),
    ('("integrated", integrated(w, resolved=["B"])),', '("integrated", integrated(w, resolved=[])),'),
    ("== (True, config)", "== (False, config)"),
    ('for row in written(w, "run_upsert")] == [False, False]', 'for row in written(w, "run_upsert")] == [False, True]'),
    ('[w.ids["a2"], w.ids["c1"]], True,', '[w.ids["c1"], w.ids["a2"]], True,'),
    ('[misreported(w, "a1", "aaaaaaaa"), misreported(w, "b1", "bbbbbbbb")]',
     '[misreported(w, "b1", "bbbbbbbb"), misreported(w, "a1", "aaaaaaaa")]'),
    ('BLOCKED_DETAIL, [], ["started", "escalated"])', 'BLOCKED_DETAIL, [], ["started", "done"])'),
    ('[w.ids["A"], w.ids["B"]], 1,', '[w.ids["A"], w.ids["B"]], 2,'),
    ('[the_base_of_c(w)], ["started", "escalated"])', '[the_base_of_c(w)], ["started", "done"])'),
    ('["a1", "a2", "b1"], ["started"], [], None,', '["a1", "a2", "b1"], ["started", "done"], [], None,'),
    ('[w.ids["A"]], [], ["started", "done"])', '[w.ids["A"]], ["a1"], ["started", "done"])'),
    ('["started", "escalated", "started", "done"])', '["started", "done", "started", "done"])'),
    ('== ["started", "done"] * 2', '== ["started", "done"]'),
    ('True, w.ids["C"], [the_base_of_c(w)], [],', 'True, w.ids["B"], [the_base_of_c(w)], [],'),
    ('== (shape, walked, ["started", status])', '== (shape, walked, ["started", "done"])'),
    ('"failed_phase": "review", "detail": BLOCKED_DETAIL},', '"failed_phase": "verify", "detail": BLOCKED_DETAIL},'),
]
kept = FILE.read_text(encoding="utf-8")
flipped = kept
for true, false in FLIPS:
    assert flipped.count(true) == 1, true
    flipped = flipped.replace(true, false)
try:
    FILE.write_text(flipped, encoding="utf-8")
    subprocess.run(["timeout", "300", "uv", "run", "pytest", "-q", "--tb=line", str(FILE)], check=False)
finally:
    FILE.write_text(kept, encoding="utf-8")
```

Expected: `36 failed, 28 passed`: every row of the first half fails, and each failure shows the real outcome its id names (for
example `['started', 'canceled'] != ['started', 'done']` for the row `cancel`). Then `git diff --stat` shows the file as Step 3
left it, and Step 4's run passes again.

These mutants of the production code were each tried while the plan was written, and turned the tests named red. To check one
again, make the change, run the file, and undo it with `git checkout -- unlit`:

| Mutant | Red |
|---|---|
| `assert_fresh_milestone_run` refuses nothing | both bad-argument tests |
| the engine ignores a cancel | `cancel`, `cancel-after-pause`, `cancel-with-an-escalated-lane`, the escalation-list test |
| the engine ignores a pause | `pause`, `pause-after-last-lane` |
| `payload["control"]` is not set | `escalation-under-pause` |
| the lanes' warnings are dropped, or the outcomes reversed | the warnings test |
| `bases` is dropped | both integrate escalation rows, the base test |
| an Integrate escalation is recorded `done` | both integrate escalation rows, the relaunch test |
| the run is recorded `done` before Integrate | the clean run, the raising Integrate, six more |
| the run-end comment is not posted | the clean run, both integrate escalation rows, all six control rows |
| the preflight drops the edits, the checker, the timeouts, the limit wait, the bound or the launcher | that row of the inputs test |

- [ ] **Step 6: Update five notes of the test map**

Apply to `docs/project/engine-test-map/test_orchestrate.md`; only the last column of each row changes:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index d95a7729..acd5f1f7 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -451 +451 @@ Not built here:
-| `test_every_drivers_warnings_reach_the_result_in_order:1665` | reshaped | `MN::test_every_drives_warnings_reach_the_report_in_census_order` | the second story finishes first, gated on a `threading.Event` |
+| `test_every_drivers_warnings_reach_the_result_in_order:1665` | reshaped | `MN::test_every_drives_warnings_reach_the_report_in_census_order` | the second story finishes first: the first agent of the first story waits until `b1` is done |
@@ -458,2 +458,2 @@ Not built here:
-| `test_a_clean_milestone_is_integrated_before_the_run_is_recorded_done:1799` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | the journal: `merge_tip`, `verify_suite`, then `record_run(done)` |
-| `test_an_integrate_escalation_records_the_run_escalated_and_leaves_the_branch:1837` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented` | the branch left in git is the replay's; here the run row ends `escalated` |
+| `test_a_clean_milestone_is_integrated_before_the_run_is_recorded_done:1799` | reshaped | `MN::test_a_clean_milestone_run_drives_in_order_integrates_and_reports` | the store's events: the story `integrate` ends `done`, then the run row does; the last suite ran in the integration worktree |
+| `test_an_integrate_escalation_records_the_run_escalated_and_leaves_the_branch:1837` | reshaped | `MN::test_an_integrate_escalation_is_recorded_reported_and_commented` | the run row ends `escalated`; the integration branch keeps the merges made before the escalation |
@@ -462 +462 @@ Not built here:
-| `test_relaunching_a_finished_integrated_milestone_leaves_the_integration_tip:1973` | reshaped | `MN::test_relaunching_an_integrated_milestone_integrates_again_from_its_tip` | the integration tip in git is the replay's; here both runs merge every tip into one integration branch |
+| `test_relaunching_a_finished_integrated_milestone_leaves_the_integration_tip:1973` | reshaped | `MN::test_relaunching_an_integrated_milestone_integrates_again_from_its_tip` | the integration branch ends on the same commit after both runs; the second only verifies it |
@@ -491 +491 @@ Not built here:
-| `test_two_escalations_in_one_tick_give_one_primary:2913` | moved | `MN::test_two_escalations_in_one_tick_give_one_primary` | the two drives meet on a `threading.Barrier(2)` |
+| `test_two_escalations_in_one_tick_give_one_primary:2913` | moved | `MN::test_two_escalations_in_one_tick_give_one_primary` | the two reviews, each leaving a blocker, meet on a `threading.Barrier(2)` |
```

- [ ] **Step 7: Check that nothing is left over**

```bash
grep -rlw "CONFLICT\|GAVE_UP\|CLEAN_ORDER\|turning_red\|pause_after_the_last_drive" tests/modules/runs/application/services/test_milestone_run_service.py
for fake in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do
  grep -lw "$fake" tests/modules/runs/application/services/story_rig.py
done
uv run pytest -q tests/architecture
```

Expected: the first command prints nothing; `story_rig.py` is printed seven times, so `LEGACY_RUNS` stays; the architecture
tests pass.

- [ ] **Step 8: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the suite takes about five minutes; give the command a timeout of ten).

- [ ] **Step 9: Commit**

Write the times Step 4 gave in place of the ones below when they differ.

```bash
git add tests/modules/runs/application docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'MESSAGE'
tests(runs): the first half of milestone_run_service runs the real code

Every test from the top of the file through test_a_cancel_with_an_escalated_lane_lists_its_escalation runs
MilestoneRunService over the wired program: the cards are on the real board, the lanes walk and Integrate merges over real
git, and a pause or a cancel is asked through the real controller. What a run did is read from the store's events, the board,
the repository and the edges. Wired.engine and Wired.milestone_runs take a supervisor factory, so a control can be asked once
the run is held and before a lane starts. No id is dropped. The new helpers stand beside the old rig, which the second half
(RC.73b) still uses, so LEGACY_RUNS is unchanged.

The code wins: the agents of two stories that do not depend on each other write one file, so a clean run resolves the second
merge; a relaunch finds every tip merged and resolves nothing; an Integrate that raises is a git refusal, WorkflowStepError.

Map: five notes of test_orchestrate.md say what the tests assert now in place of the fakes.

Time: the file's 64 tests in about 8 s with temporary files in RAM, none over 1 s (slowest about 0.6 s, a run of three stories
and a merged base). The migrated tests average about 0.2 s: each is a whole milestone run over real git.
MESSAGE
```

## Self-review

- **Coverage:** every test function of the first half is in Step 3 with its name and ids; the split boundary, the side-by-side
  helpers, the flips, the fakes' users, the map, the times and the gates each have a step.
- **Placeholders:** none; every code step holds the code that was run.
- **Names:** the names Task 2 uses from Task 1 (`milestone_runs(supervisors)`) are the ones Task 1 defines.
- **Review Focus:** each of its five lines names the test that pins it.
