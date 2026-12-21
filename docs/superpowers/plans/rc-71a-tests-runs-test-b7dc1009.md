# RC.71a tests(runs): test_lane_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_lane_service.py` from the top of the file through
`test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` runs the real code over `wired(...)`, every
id kept.

**Architecture:** the cards of one story (`S`, with `s1` and `s2`) are on the real board; `held_lane(w)` holds a real run,
records its plan and answers the real `LaneService` over the real walker, store, board and `git`; `playing(w, ...)` steers
the agent. `Wired` gains `lanes(run, poster)`, the lane `supervisors` already builds inline. The new helpers stand beside
the old rig, which the second half (RC.71b) still uses.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`b7dc1009`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 51 tests pass, six runs in a row,
in about 3 s, the slowest 0.5 s; every flip and mutant of Step 6 turns its tests red; with the whole change in place
`uv run pytest -q` answered 16051 passed in 290 s, and `ruff` and `xarch check --strict` were green.

---

## The card (the spec of this plan)

Card RC.71a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 71, the first
card of its split.

**Deliverable:** every test function from the top of the file through
`test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh` runs the real code over `wired(...)`, with
its ids kept or named under `Dropped:`. RC.71b migrates from
`test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one` to the end. Where both halves use a builder, this
card adds the wired version beside the old one under a new name; RC.71b removes the old one. A fake or helper with no user
left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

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

**Out of scope:** the second half of this file; the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
`tests/cli/`; any change of `unlit/` behaviour.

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

1. A relaunch that continues a checkpoint it must not (another digest, no turn left, another workflow's) or starts over one
   it should continue: the five rows of the relaunch test, read from the agents launched and the done comment.
2. A stop that fires after a subtask ended and before the next starts: the between-subtasks test fires it while the done
   comment of `s1` is queued, the last thing the lane does for `s1`.
3. A card deleted or moved on the board while its run is under way: rows `the subtasks board read fails` and `the storys
   board read fails` do it through the real command line.
4. A run store that becomes unusable during a walk: rows `the driver raises`, `the checkpoint read fails` and `the second
   subtasks driver raises`; the last one also shows that `s1` stays `done`.
5. A lane stopped or escalated by its first subtask that leaves later subtasks in a wrong state: the escalated, stopped and
   between-subtasks tests read `s2` as `pending` in the store.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| the journal's `record_story`, `record_subtask` entries | `lane.written()`: every story and subtask row the store took after the plan's, in order. A walk that ends writes the subtask's end itself, then the lane does: `walked("s1", "done")` is both rows |
| `("drive", ...)` entries | `launched(w, agent)`: which subtask each agent launch was for, and its phase; the suite's folder from `w.fakes.commands.calls` |
| `("show", ...)` entries | a board read is visible only when it fails: the two failing rows; and the test that a fired stop reads nothing deletes the card first, so a read would escalate |
| `SubtaskDrive("escalated", ...)` | a review that leaves a blocker |
| `SubtaskDrive("stopped", before_phase="verify")` | a pause requested while the review of `s1` runs. The real walk parks only on a fired stop, so `triggered` is true; that the lane did not trigger it is `primary` still `None` |
| `SubtaskDrive(warnings=...)` | two misreported plan hashes and one agent that exits 1 and is launched again |
| `triggers={"s1": OTHER_STORY}` | `StoppingClock`, the clock of the lane's comments: it triggers the stop when the done comment of `s1` is queued |
| `RuntimeError` from the driver | the store's `checkpoints` table made unusable while the agent runs: `sqlite3.OperationalError`. An error the agent itself raises is an escalation of the walk, with a phase, so it does not reach this path |
| `open_checkpoints={...: RuntimeError}` | the same table made unusable before the lane: the records refuse it, `RecordsRefusedError` |
| `open_checkpoints={...: TURN}` | a first run of the same milestone killed at `implement`; the other rows then change its saved checkpoints |

## File structure

- Modify: `tests/modules/runs/application/wired.py` (`Wired.lanes`, used by `Wired.supervisors`)
- Modify: `tests/modules/runs/application/test_wired.py` (`lanes` among the service builders)
- Modify: `tests/modules/runs/application/services/test_lane_service.py` (imports, two parameters of the old rig nobody uses now, the new
  helpers, the first half's tests)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (four notes: rows 491, 898, 900, 901)

No file is created. No fake is deleted: the second half and `story_rig.py` still name all seven, so `LEGACY_RUNS` is
unchanged.

---

### Task 1: The first half of the lane tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/wired.py`
- Modify: `tests/modules/runs/application/services/test_lane_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Test: `tests/modules/runs/application/test_wired.py`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=, now=, uuids=) -> Wired`, `CardSeed`, `git`,
  `SPREAD_UUIDS`, `TASK_PHASES`, `Wired.milestone_preflights()`, `Wired.engine()`, `Wired.run(run_id)`, `Wired.posts()`;
  from `tests/fakes/scripted_agent.py`: `ScriptedAgent`, `Answers`, `Play`; from `tests/fakes/edges.py`: `fresh_sandbox()`.
- Produces, in `wired.py`: `Wired.lanes(run: Run, poster: RunCommentService) -> LaneService`.
- Produces, in the test file, for RC.71b: `a_board() -> Wired`, `playing(w, plays=, calls=, dying=) -> CallingAgent`,
  `launch_at(subtask, phase) -> int`, `held_lane(w, clock=None)` (a context manager yielding `HeldLane`),
  `HeldLane.run(stop, finished) -> str`, `HeldLane.written()`, `HeldLane.stored()`, `subtasks_of(w, plan)`,
  `launched(w, agent)`, `phases(subtask, names=)`, `walked(subtask, status)`,
  `outcome(w, kind, subtask=None, completed=(), **fields) -> LaneOutcome`, `unlit(w, *args)`, `raising(error) -> Call`.

- [ ] **Step 1: Record the ids and the green start**

```bash
mkdir -p /tmp/rc71a-run && export TMPDIR=/tmp/rc71a-run
F=tests/modules/runs/application/services/test_lane_service.py
uv run pytest --collect-only -q $F | grep :: > /tmp/rc71a-before.txt
wc -l < /tmp/rc71a-before.txt
timeout 100 uv run pytest -q $F
```

Expected: `51`, then `51 passed`. `TMPDIR` must be in RAM (`/tmp` is a tmpfs here). If `df -i /tmp` runs out of inodes, empty
only your own folder: `rm -rf /tmp/rc71a-run && mkdir /tmp/rc71a-run`.

- [ ] **Step 2: Write the failing test of `Wired.lanes`**

In `tests/modules/runs/application/test_wired.py`, add this import before the one of `milestone_engine_service`:

```python
from unlit.modules.runs.application.services.lane_service import LaneService
```

In `test_every_service_builder_builds_over_the_apps_ports`, add before `"supervisors": w.supervisors(run, poster),`:

```python
        "lanes": w.lanes(run, poster),
```

and before `"supervisors": SuperviseService,`:

```python
        "lanes": LaneService,
```

Run: `timeout 100 uv run pytest -q tests/modules/runs/application/test_wired.py -k every_service_builder`
Expected: FAIL with `AttributeError: 'Wired' object has no attribute 'lanes'`.

- [ ] **Step 3: Add `Wired.lanes`**

In `tests/modules/runs/application/wired.py`, replace the method `supervisors`, whole, with:

```python
    def lanes(self, run: Run, poster: RunCommentService) -> LaneService:
        ports = self.app.ports.runs
        bases = BasesService(ports.steps, ports.walker(run), ports.records)
        return LaneService(
            ports.records, ports.board, bases, BaseOnlyLaneService(bases, ports.records, poster), self.drivers(run),
            StoryRecorderService, poster,
        )

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        return SuperviseService(self.app.ports.runs.graph, self.lanes(run, poster))
```

Run the command of Step 2 again. Expected: `1 passed`.

- [ ] **Step 4: Replace the imports and trim the old rig**

In `tests/modules/runs/application/services/test_lane_service.py`, replace everything from the first line up to, not including,
`REPO = Path("/w/repo")` with:

```python
import contextlib
import json
import sqlite3
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field, replace
from datetime import UTC, datetime
from functools import partial
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import fresh_sandbox
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.comments import compose_base_failed, compose_done, compose_escalated
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.services.base_only_lane_service import BaseOnlyLaneService
from unlit.modules.runs.application.services.bases_service import BasesService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_recorder_service import StoryRecorderService
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BaseFailed,
    BoardError,
    BoardLockError,
    RecordsRefusedError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.lane import LaneEscalated, LaneOutcome, LaneStopped
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.steps import SubtaskDrive, SuiteVerdict, TipMerge, WalkEnd
from unlit.modules.runs.domain.supervisor_plan import PlannedStory, SupervisorPlan

```

Then, in the same file, delete what only the first half used:
- the constant `TURN = a_checkpoint("s1", 4, "turn", phase="review", digest=TASK_DIGEST)`;
- in `a_lane_rig`, the parameters `triggers: Mapping[str, str] | None = None,` and `failing: Sequence[str] = (),`, and the line
  `board.failing = set(failing)`;
- in `a_lane_rig`, the last argument of the driver, so that the line reads:

```python
    driver = FakeSubtaskDriver(drives, journal)
```

Everything else of the old rig stays: the second half uses it. The old `REPO` stays too, so the new code says
`w.repository`.

- [ ] **Step 5: Replace the first half's tests**

Replace everything from `def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():` up to, not including,
`def test_a_resume_hands_on_the_plans_checkpoint_and_never_reads_the_open_one():` with the two blocks below, one after the
other, two blank lines between them and two before the test that follows. First the helpers:

```python
VERIFIED = ("true",)
BLOCKED = Answers({"unresolved_blockers": ["b1"]})
"""The review that leaves a blocker, so its subtask's walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
STARTED = [("s1", "started"), (S, "started")]
"""What the lane writes as it starts its first subtask."""
Call = Callable[[], object]
Arrange = Callable[[Wired], object]


class CallingAgent(ScriptedAgent):
    """A scripted agent that calls `calls[n]`, when there is one, before it plays the launch that `n` others precede;
    what the call raises ends that launch, which is then not in `launches`. The launch that `dying` others precede exits
    1 once played."""

    def __init__(
        self,
        plays: Mapping[str, Sequence[Play]] | None = None,
        calls: Mapping[int, Call] | None = None,
        dying: int | None = None,
    ) -> None:
        super().__init__(plays)
        self.calls = dict(calls or {})
        self.dying = dying

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        launch = len(self.launches)
        self.calls.get(launch, lambda: None)()
        played = super().play(argv, cwd, stdout_path)
        return replace(played, exit_code=1) if launch == self.dying else played


class StoppingClock(FakeClock):
    """A clock at `NOW` that triggers `stop` for the story `OTHER_STORY` whenever it is read."""

    def __init__(self, stop: StopSignal) -> None:
        super().__init__(NOW)
        self.stop = stop

    def now(self) -> datetime:
        self.stop.trigger(OTHER_STORY)
        return super().now()


@dataclass(frozen=True)
class HeldLane:
    """The lane of the story `S` of one recorded run, not started."""

    w: Wired
    service: LaneService
    plan: SupervisorPlan
    digest: str
    run_id: str

    def run(self, stop: StopSignal, finished: dict[str, LaneOutcome]) -> str:
        [story] = self.plan.stories
        return self.service.run(
            story, plan=self.plan, repo_dir=self.w.repository, commands=list(VERIFIED), allow_no_verification=False,
            task_digest=self.digest, stop=stop, finished=finished,
        )

    def written(self) -> list[tuple[str, str]]:
        """The title and the status of each story and subtask row the store took for this run after its plan, in the
        order of its events."""
        with self.w.app.run_store.connect() as connection:
            rows = connection.execute(
                "SELECT payload FROM events WHERE run_id = ? AND kind IN ('story_upsert', 'subtask_upsert')"
                " ORDER BY seq", (self.run_id,),
            ).fetchall()
        titles = {card: title for title, card in self.w.ids.items()}
        payloads = [json.loads(row["payload"]) for row in rows]
        return [(titles[each["card_id"]], each["status"]) for each in payloads if each["status"] != "pending"]

    def stored(self) -> dict[str, str]:
        """The title of the story and of each subtask with its status as the store holds it now."""
        titles = {card: title for title, card in self.w.ids.items()}
        run = self.w.run(self.run_id)
        assert run is not None
        return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}


def a_board() -> Wired:
    """The program at `NOW` with the story `S` of the milestone `M` on its board, its subtask `s2` blocked by `s1`."""
    w = wired(
        cards=[CardSeed("M"), CardSeed(S, parent="M"), CardSeed("s1", parent=S), CardSeed("s2", parent=S, blocked_by=["s1"])],
        now=NOW, uuids=SPREAD_UUIDS,
    )
    w.app.ports.runs.records.locate(w.repository)
    return w


def playing(
    w: Wired,
    plays: Mapping[str, Sequence[Play]] | None = None,
    calls: Mapping[int, Call] | None = None,
    dying: int | None = None,
) -> CallingAgent:
    """The agent `w` launches from now on."""
    agent = CallingAgent(plays, calls, dying)
    w.fakes.launcher.agent = agent
    return agent


def launch_at(subtask: str, phase: str) -> int:
    """How many launches precede the first one of `phase` of `subtask` in a lane whose every launch passes."""
    return ("s1", "s2").index(subtask) * len(TASK_PHASES) + TASK_PHASES.index(phase)


@contextlib.contextmanager
def held_lane(w: Wired, clock: Clock | None = None) -> Iterator[HeldLane]:
    """The lane of a fresh run of `M`, as the engine builds it: the run is held and its plan recorded in the real store.
    Its comments are queued at the time of `clock`, the program's clock when none is given."""
    pre = w.milestone_preflights().preflight(
        w.ids["M"], root=w.repository, base_branch="main", branch_prefix="m7", max_concurrent=3, commands=VERIFIED,
    )
    ports = w.app.ports.runs
    with w.engine().recorded(pre) as held:
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock if clock is None else clock,
            pre.run_id, held.token,
        )
        plan = supervisor_plan(pre.plan.stories, pre.levels, held.rows, branch_prefix="m7", base_branch="main")
        w.fakes.commands.directories.update(str(row.worktree_path) for row in subtasks_of(w, plan).values())
        digest = ports.steps.workflow_digests(None, None)["task"]
        yield HeldLane(w, w.lanes(pre.run_record, poster), plan, digest, pre.run_id)


def subtasks_of(w: Wired, plan: SupervisorPlan) -> dict[str, SubtaskRun]:
    """The planned row of each subtask of `S` by its title."""
    _, rows = plan.rows[w.ids[S]]
    return {title: rows[w.ids[title]] for title in ("s1", "s2")}


def launched(w: Wired, agent: ScriptedAgent) -> list[tuple[str, str]]:
    """The subtask's title and the phase of each launch `agent` played, in order."""
    titles = {card: title for title, card in w.ids.items()}
    return [(titles[launch.brief.parent.parent.name], launch.phase) for launch in agent.launches]


def phases(subtask: str, names: Sequence[str] = TASK_PHASES) -> list[tuple[str, str]]:
    return [(subtask, phase) for phase in names]


def walked(subtask: str, status: str) -> list[tuple[str, str]]:
    """What the store takes when the walk of `subtask` ends `status`: the walk's row, then the lane's."""
    return [(subtask, status), (subtask, status)]


def outcome(w: Wired, kind: str, subtask: str | None = None, completed: Sequence[str] = (), **fields: object) -> LaneOutcome:
    """The outcome of `S`, its subtasks given by title."""
    return LaneOutcome(
        kind=kind, story=w.ids[S], level=0, subtask=None if subtask is None else w.ids[subtask],
        completed=tuple(w.ids[title] for title in completed), **fields,
    )
```

Then the tests:

```python
def test_a_clean_lane_drives_each_subtask_in_order_and_answers_its_tip():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        tip = lane.run(stop, finished)

    rows = subtasks_of(w, lane.plan)
    assert tip == rows["s2"].branch
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert launched(w, agent) == [*phases("s1"), *phases("s2")]
    assert [(argv, cwd) for argv, cwd, _ in w.fakes.commands.calls] == [
        (["true"], str(rows["s1"].worktree_path)), (["true"], str(rows["s2"].worktree_path)),
    ]
    assert git(w.repository, "merge-base", rows["s1"].branch, tip) == git(w.repository, "rev-parse", rows["s1"].branch)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME, w.ids[S]: outcome(w, "done", completed=["s1", "s2"])}
    assert finished[OTHER_STORY] is OTHERS_OUTCOME
    assert (stop.triggered, stop.primary) == (False, None)


def misreported(w: Wired, plan: SupervisorPlan, subtask: str, reported: str) -> str:
    """The warning of the review of `subtask` that answered the plan hash `reported`."""
    branch = subtasks_of(w, plan)[subtask].branch
    recorded = git(w.repository, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return (
        f"phase 'review' gate 'plan_hash_gate_adapter' warned: review reported plan_hash {reported}, but docs_commit"
        f" recorded {recorded}; the recorded value is authoritative and the report is ignored (the plan file may have"
        " changed after its trailers were written)."
    )


def warned_lane(last_review: Mapping[str, object]) -> tuple[LaneOutcome, list[str]]:
    """The outcome of a lane in a new sandbox whose `s1` review misreports its plan hash, whose first agent of `s2` dies
    once and whose `s2` review misreports its plan hash and answers `last_review`; and the three warnings of these, in
    order."""
    fresh_sandbox()
    w = a_board()
    reviews = [Answers({"plan_hash": "fffffff1"}), Answers({"plan_hash": "fffffff2", **last_review})]
    playing(w, {"review": reviews}, dying=launch_at("s2", "explore"))
    finished: dict[str, LaneOutcome] = {}
    with held_lane(w) as lane:
        try:
            lane.run(StopSignal(), finished)
        except LaneEscalated as escalated:
            finished[w.ids[S]] = escalated.outcome
    return finished[w.ids[S]], [
        misreported(w, lane.plan, "s1", "fffffff1"),
        "phase 'explore': attempt 1 ended harness_error (the harness exited 1); dispatching once more",
        misreported(w, lane.plan, "s2", "fffffff2"),
    ]


def test_the_warnings_of_every_drive_ride_on_the_outcome_in_order():
    done, warnings = warned_lane({})
    escalated, until_the_blocker = warned_lane({"unresolved_blockers": ["b1"]})

    assert (done.kind, list(done.warnings)) == ("done", warnings)
    assert (escalated.kind, list(escalated.warnings)) == ("escalated", until_the_blocker[:2])
    assert len(escalated.completed) == 1


def test_an_escalated_drive_triggers_the_stop_and_escalates_at_its_phase():
    w = a_board()
    agent = playing(w, {"review": [BLOCKED]})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneEscalated) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "escalated", "s1", failed_phase="review", detail=BLOCKED_DETAIL)
    assert lane.written() == [*STARTED, *walked("s1", "escalated"), (S, "escalated")]
    assert lane.stored() == {S: "escalated", "s1": "escalated", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_stopped_drive_parks_the_lane_without_triggering_the_stop():
    w = a_board()
    stop = StopSignal()
    agent = playing(w, calls={launch_at("s1", "review"): partial(stop.request, "pause")})
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1", before_phase="verify")
    assert lane.written() == [*STARTED, *walked("s1", "stopped"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "stopped", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.requested, stop.primary) == ("pause", None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def test_a_lane_between_subtasks_sees_the_stop_and_never_drives_the_next():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w, clock=StoppingClock(stop)) as lane, pytest.raises(LaneStopped) as caught:
        lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s2", completed=["s1"])
    assert caught.value.outcome.before_phase is None
    assert lane.written() == [*STARTED, *walked("s1", "done"), (S, "stopped")]
    assert lane.stored() == {S: "stopped", "s1": "done", "s2": "pending"}
    assert launched(w, agent) == phases("s1")
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def unlit(w: Wired, *args: str) -> None:
    """Run the command line of `w` in its repository, as a person does beside the run."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, list(args), obj=w.app)
    assert result.exit_code == 0, result.output


def without_the_subtask(w: Wired) -> None:
    """The card `s1` deleted from the board."""
    unlit(w, "delete", w.ids["s1"])


def without_the_story(w: Wired) -> None:
    """The card `s1` moved out of its story, and the story deleted from the board."""
    unlit(w, "update", w.ids["s1"], "--parent", w.ids["M"])
    unlit(w, "delete", w.ids[S], "--cascade")


def without_checkpoints(w: Wired) -> None:
    """The store's checkpoints table replaced by one with none of its columns, which no read or write can use."""
    with w.app.run_store.connect() as connection:
        connection.execute("ALTER TABLE checkpoints RENAME TO lost_checkpoints")
        connection.execute("CREATE TABLE checkpoints (unusable TEXT)")
        connection.commit()


def losing_checkpoints_at(subtask: str) -> Arrange:
    """The store's checkpoints unusable once the first agent of `subtask` runs, so its walk cannot save its next turn."""
    return lambda w: playing(w, calls={launch_at(subtask, "explore"): partial(without_checkpoints, w)})


def test_a_lane_that_finds_the_stop_fired_drives_nothing():
    w = a_board()
    agent = playing(w)
    stop = StopSignal()
    stop.trigger(OTHER_STORY)
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        without_the_subtask(w)
        with pytest.raises(LaneStopped) as caught:
            lane.run(stop, finished)

    assert caught.value.outcome == outcome(w, "stopped", "s1")
    assert lane.written() == [(S, "stopped")]
    assert launched(w, agent) == []
    assert (stop.triggered, stop.primary) == (True, OTHER_STORY)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


UNSAVED = "no such column: seq"
UNREAD = "lacks columns this unlit needs: checkpoints.agent"
NO_CARD = "no card, issue, or document with id"


@pytest.mark.parametrize("arrange, error, message, before, subtask, completed", [
    pytest.param(losing_checkpoints_at("s1"), sqlite3.OperationalError, UNSAVED, STARTED, "s1", (),
                 id="the driver raises"),
    pytest.param(without_the_subtask, BoardError, f"{NO_CARD} {{s1}}", [], "s1", (), id="the subtasks board read fails"),
    pytest.param(without_the_story, BoardError, f"{NO_CARD} {{S}}", [], "s1", (), id="the storys board read fails"),
    pytest.param(without_checkpoints, RecordsRefusedError, UNREAD, STARTED, "s1", (), id="the checkpoint read fails"),
    pytest.param(losing_checkpoints_at("s2"), sqlite3.OperationalError, UNSAVED,
                 [*STARTED, *walked("s1", "done"), ("s2", "started")], "s2", ("s1",), id="the second subtasks driver raises"),
])
def test_any_error_inside_a_subtask_escalates_that_subtask_with_its_type_and_message(
    arrange, error, message, before, subtask, completed,
):
    w = a_board()
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane:
        arrange(w)
        with pytest.raises(LaneEscalated) as caught:
            lane.run(stop, finished)

    cause = caught.value.__cause__
    assert type(cause) is error
    assert message.format_map(w.ids) in str(cause)
    assert caught.value.outcome == outcome(w, "escalated", subtask, completed, detail=f"{error.__name__}: {cause}")
    assert caught.value.outcome.failed_phase is None
    assert lane.written() == [*before, (subtask, "escalated"), (S, "escalated")]
    assert (stop.triggered, stop.primary) == (True, w.ids[S])
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def raising(error: BaseException) -> Call:
    def call() -> None:
        raise error

    return call


def test_a_keyboard_interrupt_from_the_driver_is_not_swallowed():
    interrupt = KeyboardInterrupt()
    w = a_board()
    playing(w, calls={launch_at("s1", "explore"): raising(interrupt)})
    stop = StopSignal()
    finished = {OTHER_STORY: OTHERS_OUTCOME}

    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt) as caught:
        lane.run(stop, finished)

    assert caught.value is interrupt
    assert lane.written() == STARTED
    assert w.posts()["s1"] == []
    assert (stop.triggered, stop.primary) == (False, None)
    assert finished == {OTHER_STORY: OTHERS_OUTCOME}


def killed_at_implement(w: Wired) -> None:
    """A first run of `M` whose process died while the agent implementing `s1` ran, a second ago: the newest checkpoint
    of `s1` is its `implement` turn."""
    playing(w, calls={launch_at("s1", "implement"): raising(KeyboardInterrupt())})
    with held_lane(w) as lane, pytest.raises(KeyboardInterrupt):
        lane.run(StopSignal(), {})
    w.fakes.clock.advance(1)


AFRESH = ("explore", "implement", "review")
"""The agents of a walk from the first phase of a branch whose spec and plan are committed."""
NO_TURN = "reason = 'parked', agent = json_set(agent, '$.current_turn', NULL, '$.queue', json('[]'))"


@pytest.mark.parametrize("change, agents, resumed_at", [
    pytest.param(None, ("implement", "review"), "implement", id="a turn under the task digest"),
    pytest.param("UPDATE checkpoints SET digest = 'task-digest-0'", AFRESH, None, id="another digest"),
    pytest.param(f"UPDATE checkpoints SET {NO_TURN}", AFRESH, None, id="no turn left"),
    pytest.param("UPDATE checkpoints SET workflow = 'integrate'", AFRESH, None, id="only an integrate checkpoint"),
    pytest.param("DELETE FROM checkpoints", AFRESH, None, id="none"),
])
def test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh(change, agents, resumed_at):
    w = a_board()
    killed_at_implement(w)
    if change is not None:
        with w.app.run_store.connect() as connection:
            assert connection.execute(change).rowcount > 0
            connection.commit()
    agent = playing(w)
    finished: dict[str, LaneOutcome] = {}

    with held_lane(w) as held:
        lane = replace(held, plan=replace(held.plan, checkpoints={w.ids["s1"]: PLAN_CHECKPOINT}))
        tip = lane.run(StopSignal(), finished)

    [comment] = w.posts()["s1"]
    assert launched(w, agent) == [*phases("s1", agents), *phases("s2")]
    assert [line for line in comment.splitlines() if "resumed" in line] == (
        [] if resumed_at is None else [f"(resumed at {resumed_at})"]
    )
    assert lane.written() == [
        *STARTED, *walked("s1", "done"), ("s2", "started"), *walked("s2", "done"), (S, "done"),
    ]
    assert (tip, finished) == (
        subtasks_of(w, lane.plan)["s2"].branch, {w.ids[S]: outcome(w, "done", completed=["s1", "s2"])},
    )
```

Run:

```bash
timeout 100 uv run pytest -q --durations=10 $F
uv run pytest --collect-only -q $F | grep :: | diff /tmp/rc71a-before.txt - && echo same
```

Expected: `51 passed`, no test over 1 s, then `same`. A traceback on stderr that ends in `KeyboardInterrupt` under `Task
exception was never retrieved` is asyncio's note about the interrupts the tests raise, not a failure.

- [ ] **Step 6: See each test fail for the right reason**

First the flipped expectations. Save as `/tmp/rc71a-flip.py` and run `python3 /tmp/rc71a-flip.py` from the repository's root:

```python
import subprocess, pathlib
T="tests/modules/runs/application/services/test_lane_service.py"; p=pathlib.Path(T); s=p.read_text()
F=[
("clean_lane_drives",'assert tip == rows["s2"].branch','assert tip == rows["s1"].branch',1),
("warnings_of_every",'("done", warnings)','("done", warnings[::-1])',1),
("an_escalated_drive_triggers",'failed_phase="review", detail=BLOCKED_DETAIL','failed_phase="verify", detail=BLOCKED_DETAIL',1),
("a_stopped_drive_parks",'"s1", before_phase="verify"','"s1", before_phase="review"',1),
("between_subtasks",'"stopped", "s2", completed=["s1"]','"stopped", "s1", completed=[]',1),
("finds_the_stop_fired_drives",'assert lane.written() == [(S, "stopped")]','assert lane.written() == [(S, "escalated")]',1),
("any_error_inside",'assert message.format_map(w.ids) in str(cause)','assert message.format_map(w.ids) not in str(cause)',5),
("keyboard_interrupt",'assert lane.written() == STARTED','assert lane.written() == []',1),
("a_relaunch_continues",'phases("s1", agents), *phases("s2")]','phases("s1", agents[1:]), *phases("s2")]',5),
]
for k,o,n,want in F:
    assert s.count(o)==1,(k,s.count(o)); p.write_text(s.replace(o,n))
    try: r=subprocess.run(["timeout","90","uv","run","pytest","-q","-k",k,T],capture_output=True,text=True).stdout
    finally: p.write_text(s)
    print(k, sum(l.startswith("FAILED") for l in r.splitlines()), "of", want)
```

Expected: `1 of 1` for every line, and `5 of 5` for `any_error_inside` and `a_relaunch_continues`.

Then mutants of the code under test. Save as `/tmp/rc71a-mut.py` and run `timeout 400 python3 /tmp/rc71a-mut.py`:

```python
"""Each mutant: (name, file, old, new). Run the first half's tests; print what turns red."""
import subprocess, pathlib
L="unlit/modules/runs/application/services/lane_service.py"; R="unlit/modules/runs/application/services/story_recorder_service.py"
T="tests/modules/runs/application/services/test_lane_service.py"
K="clean_lane_drives or warnings_of_every or an_escalated_drive_triggers or stopped_drive or between_subtasks or finds_the_stop_fired_drives or any_error_inside or keyboard or a_relaunch"
M=[
("warnings dropped",L,"        recorder.add_warnings(result.warnings)\n",""),
("stop not triggered on escalation",L,"""        if result.status == "escalated":
            stop.trigger(story_id)
""","""        if result.status == "escalated":
"""),
("stopped drive triggers the stop",L,"""        if result.status == "stopped":
""","""        if result.status == "stopped":
            stop.trigger(story_id)
"""),
("stop unseen between subtasks",L,"""        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
""",""),
("board read before the stop",L,"""        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
        card = self._board.show(subtask.id, repo_dir=repo_dir)
""","""        card = self._board.show(subtask.id, repo_dir=repo_dir)
        if stop.triggered:
            raise LaneStopped(recorder.stopped(subtask.id, None))
"""),
("error not triggering the stop",L,"""        except Exception as error:
            stop.trigger(story.id)
""","""        except Exception as error:
"""),
("interrupt swallowed",L,"        except Exception as error:\n            stop","        except BaseException as error:\n            stop"),
("digest ignored",L,"is_continuable(found.digest, found.agent, task_digest)","is_continuable(task_digest, found.agent, task_digest)"),
("no turn ignored",L,"is_continuable(found.digest, found.agent, task_digest)","found.digest == task_digest"),
("any workflow",L,"latest_open_checkpoint(card_id, CARD_WORKFLOW)","latest_checkpoint(card_id)"),
("open checkpoint never continued",L,"            return found\n        return None","            return None\n        return None"),
("plan checkpoint on a relaunch",L,"if plan.resuming else self._open_checkpoint(subtask.id, task_digest)","or self._open_checkpoint(subtask.id, task_digest)"),
("story started on every subtask",R,"        if first:\n","        if True:\n"),
("subtask never recorded done",R,"""        self._records.record_subtask(self._story_id, row.model_copy(update={"status": "done"}))
""",""),
("answers the first branch",L,"        return planned.tip","        return planned.bases[remaining[-1].id]"),
("finished replaced",L,"        finished[story.id] = outcome","        finished.clear()\n        finished[story.id] = outcome"),
("story read dropped",L,"parent = self._board.show(story_id, repo_dir=repo_dir)","parent = card"),
]
for name,f,o,n in M:
    p=pathlib.Path(f); s=p.read_text(); assert s.count(o)==1,(name,s.count(o))
    p.write_text(s.replace(o,n))
    try:
        r=subprocess.run(["timeout","90","uv","run","pytest","-q","-k",K,T],capture_output=True,text=True).stdout
    finally: p.write_text(s)
    red=[l.split("::")[1].split(" - ")[0][:75] for l in r.splitlines() if l.startswith("FAILED")]
    print(f"{name}: {len(red)} red", red[:3])
```

Expected: no line says `0 red`. Both scripts put each file back; check with `git status --short unlit` (nothing printed).

- [ ] **Step 7: Update the test map**

Save as `/tmp/rc71a-map.py` and run `python3 /tmp/rc71a-map.py` from the repository's root:

```python
import pathlib
p=pathlib.Path("docs/project/engine-test-map/test_orchestrate.md"); s=p.read_text()
def sub(o,n):
    global s
    assert s.count(o)==1,(s.count(o),o); s=s.replace(o,n)
sub("| the other lane's escalation is the fake driver's trigger |","| the other lane's escalation is a stop triggered while the done comment of the first subtask is queued |")
sub("| each subtask shown, started, driven with its started row and the commands as a tuple, then done, in order; the story `started` once and `done`; `finished` written under the story alone |","| each subtask's row `started`, its agents launched, the suite run in its worktree, then `done`, in order; the second branch stacked on the first; the story `started` once and `done`; `finished` written under the story alone |")
sub("| an escalated drive writes the started rows `escalated`, triggers the stop for the story and reaches no later subtask |","| a review that leaves a blocker: the subtask's and the story's rows `escalated`, the stop triggered for the story, no agent of a later subtask launched |")
sub("| a stop already fired: only the story `stopped`, no board read, `primary` kept |","| a stop already fired: only the story `stopped`, no agent launched, `primary` kept; no board read, since the first subtask's card is gone and nothing fails |")
p.write_text(s)
```

Run: `git diff --stat docs`. Expected: `test_orchestrate.md`, 4 insertions, 4 deletions.

- [ ] **Step 8: Check what nothing names**

```bash
for f in FakeOutboxRecords FakeRunRecords FakeRunsBoard FakeSubtaskDriver FakeSubtaskWalker FakeWorkflowSteps; do
  grep -rlw $f tests | grep -v "tests/fakes/\|/ports/\|tests/architecture" | tr '\n' ' '; echo "<- $f"
done
```

Expected: each is still named by `services/test_lane_service.py` and `services/story_rig.py`, so nothing is deleted and
`LEGACY_RUNS` is unchanged.

- [ ] **Step 9: Gates**

```bash
uv run ruff check
uv run xarch check --strict
timeout 590 uv run pytest -q
```

Expected: `All checks passed!`, `OK: no violations`, all passed (about 5 minutes).

- [ ] **Step 10: Commit**

```bash
git add -A tests docs/project/engine-test-map
git commit -F - <<'MESSAGE'
tests(runs): the first half of lane_service runs the real code

Every test from the top of the file through
test_a_relaunch_continues_a_matching_open_checkpoint_and_starts_the_rest_fresh runs LaneService over the wired program: the
story's cards are on the real board, the run is held and its plan recorded in the real store, each subtask is walked by
the real walker over real git. What the lane wrote is read from the store's events, what it drove from the agent launches.
Wired gains lanes(). No id is dropped. The new helpers stand beside the old rig, which the second half (RC.71b) still uses,
so LEGACY_RUNS is unchanged.

The code wins: the real walk parks only on a fired stop, so the stopped test asserts that the lane adds no primary to it;
an error an agent raises is the walk's own escalation, so the driver rows make the store unusable instead; a board read is
visible only when it fails, so the test of a stop already fired deletes the card a read would need; a walk that ends
writes the subtask's end before the lane does, so the store takes that row twice.

Map: four notes of test_orchestrate.md say what the tests assert now in place of the fakes.

Time: the file's 51 tests in about 3 s with temporary files in RAM, none over 1 s (slowest 0.5 s).
MESSAGE
```

Add the trailers your brief asks for (`Plan-Hash`, `Co-Authored-By`). If the time or the ids you measured differ, write yours.
