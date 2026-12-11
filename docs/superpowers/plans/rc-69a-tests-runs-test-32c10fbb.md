# RC.69a tests(runs): test_supervise_service.py (first half) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** the first five test functions of `tests/modules/runs/application/services/test_supervise_service.py` run the real
code over `wired(...)`, every id kept; the rest of the file stays on its old rig for RC.69b.

**Architecture:** each test records a real milestone run (`MilestonePreflightService`, then `MilestoneEngineService.recorded`)
and calls the real `SuperviseService` of `Wired.supervisors(run, poster)`: the real graph, lanes, walker, store, board and
`git`. Lanes are steered at the one edge they all reach, the agent: `LaneAgents` gives each subtask a `ScriptedAgent` of
its own and calls a hold at the subtask's first launch. `wired.py` is not changed.

**Tech Stack:** Python 3.13, pytest, `uv`, `asyncio`, `threading`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`32c10fbb`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: 31 tests of the file pass, `xarch` and
`ruff` are green, the five tests passed 25 times in a row and 24 times with eight processes at once.

---

## The card (the spec of this plan)

Card RC.69a, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 69, the first
card of its split.

**Deliverable:** every test function from the top of the file through
`test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` runs the real code over `wired(...)`, with its
ids kept or named under `Dropped:`. RC.69b migrates from
`test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` to the end. A module-level builder both halves use gets
its wired version beside the old one under a new name; RC.69b removes the old one. A fake or helper with no user left is
deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded. `FakeGraphRunner.calls` and `.graphs` go.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge
or as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the second half of the file; the other Story G batches; other modules' tests; `tests/fakes/edges.py`,
`tests/fakes/scripted_agent.py`, `tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`,
`tests/acceptance/`, `tests/cli/`; any change of `unlit/` behaviour.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`);
  disk and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited;
  no guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- No test reads or asserts on the wall clock. `HANG_GUARD` only bounds a wait that would otherwise hang.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.

## Review Focus

1. A bound that is never tested because the lanes never overlap: `LaneAgents.seen` counts a subtask from its first launch
   to the end of its review, and the holds make lanes meet on a barrier. Step 6's mutant `one slot too many` must turn
   `test_no_more_than_max_concurrent_lanes_run` red.
2. Two runs of one event loop writing into each other's records: the store binds a write to the run held in the current
   context. `Lanes.supervise` runs in the context its run was held in, and
   `test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots` reads both runs back from the store.
3. An escalation for another reason than the review's blocker (a missing worktree, a failed suite): `lane_blocked`
   compares the whole outcome, phase and detail included.
4. A lane that looks parked but ended by itself:
   `test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending` asserts the phase it stopped before, that
   `b2` and `c1` were never launched, and the seven rows the store holds.
5. A slot leaked on an escalation, or a subtask driven out of order: Step 6's mutants `slot leaked` and
   `reversed subtasks`.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `a_plan(a_story(...))`, hand-built | `a_board(a_milestone(...))` through the real CLI, then `recorded(w, milestone)`: the real preflight, hold and plan rows |
| `a_service(...)` over `FakeGraphRunner` and six more own-code fakes | `w.supervisors(run, poster)`, as `bootstrap/` builds it |
| `drives={"a1": gate}` on `FakeSubtaskDriver` | `agents(w, lanes, holds={"a1": hold})`: the hold is called at `a1`'s first agent launch |
| `ESCALATED` (`"review"`, `"gave up"`) | `plays={"a1": BLOCKED}`: the review answers a blocker, so the real gate escalates |
| `InFlight.seen`, counted inside the gate | `LaneAgents.seen`, counted from the first launch to the end of the review |
| `driven(journal)` | `LaneAgents.driven`, and `stored(w, lanes)`: the statuses the store holds |
| `SubtaskDrive("stopped", before_phase="verify")` | the walker parks by itself before `mark_in_progress`, the step after `explore`, where the hold is |

No case is dropped. The old builders `a_story`, `a_plan`, `a_service`, `supervising`, `done`, `escalated`, `driven`,
`steps_of`, `setting`, `waiting` and `Gate` stay: the second half uses them. `InFlight`, `meeting` and `X` lose their last
user and go. Every fake of the old rig keeps users (the second half, `story_rig.py`, `test_lane_service.py`, ...), so
`LEGACY_RUNS` is unchanged.

## File structure

- Modify: `tests/modules/runs/application/services/test_supervise_service.py` (imports, constants, `InFlight` and `meeting` removed, new helpers, the first five test functions)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:483,510` (two notes)

---

### Task 1: The first half of the supervise tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_supervise_service.py:1-358`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:483,510`

**Interfaces:**
- Consumes, from `tests/modules/runs/application/wired.py`: `wired(cards=..., now=..., uuids=...) -> Wired`,
  `CardSeed(title, parent, blocked_by, status)`, `SPREAD_UUIDS`, `Wired.supervisors(run, poster) -> SuperviseService`,
  `.milestone_preflights()`, `.engine()`, `.run(run_id) -> Run | None`, `.ids`, `.fakes`, `.app.ports.runs`; from
  `tests/fakes/scripted_agent.py`: `Answers`, `Play`, `ScriptedAgent`; from `tests/fakes/edges.py`: `REPO`.
- Produces, for RC.69b, in the test file: `a_milestone(title, stories, blocked_by=None) -> list[CardSeed]`,
  `a_board(*milestones) -> Wired`, `recorded(w, milestone, prefix="m7")` (a context manager yielding `Lanes`),
  `Lanes.supervise(stop, *, max_concurrent=3, slots=None)`, `agents(w, *lanes, holds=, plays=, slots=) -> LaneAgents`,
  `LaneAgents.driven`, `LaneAgents.seen`, `meets(barrier)`, `waits(event)`, `lane_done(w, story, *completed)`,
  `lane_blocked(w, story, subtask)`, `stored(w, lanes) -> dict[str, str]`, `BLOCKED`, `BLOCKED_DETAIL`, `VERIFIED`.

- [ ] **Step 1: Record the ids and the green start**

```bash
mkdir -p /tmp/rc69a-tmp && export TMPDIR=/tmp/rc69a-tmp
F=tests/modules/runs/application/services/test_supervise_service.py
uv run pytest --collect-only -q $F | grep :: > /tmp/rc69a-before.txt
wc -l < /tmp/rc69a-before.txt
timeout 300 uv run pytest -q $F
```

Expected: `31`, then `31 passed`. `TMPDIR` must be in RAM (`/tmp` is a tmpfs here): on disk the same tests take several
times as long.

- [ ] **Step 2: Swap the imports and the constants**

Replace lines 3 to 6 of the file (`from collections.abc ...` to `from typing import Literal`) with:

```python
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal
```

Add, each in its sorted place among the imports:

```python
from tests.fakes.edges import REPO
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, wired
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.logic.worktree_path import worktree_for
```

(`edges` before `fake_clock`; `scripted_agent` and `wired` after `fake_workflow_steps`; the two `logic` imports after
`unlit.kernel.stop`.) Do not import `Outcome` from `unlit.modules.harness`: `xarch` refuses it in this folder, which is why
`LaneAgents.play` answers `Any`.

Delete the line `REPO = Path("/w/repo")`; the old half now gets the sandbox `REPO`, which its fakes only pass on.

Replace `J, N, Q, S, X = (a_card_uuid(digit * 8) for digit in "12345")` with:

```python
J, N, Q, S = (a_card_uuid(digit * 8) for digit in "1234")
```

After the line `Gate = Callable[[StopSignal], SubtaskDrive]` add:

```python
Hold = Callable[[], None]
VERIFIED = ("true",)
BLOCKED: Mapping[str, Sequence[Play]] = {"review": [Answers({"unresolved_blockers": ["b1"]})]}
"""The plays of a subtask whose review leaves a blocker, so its walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
```

Delete the class `InFlight` and the function `meeting(barrier)`, whole. Leave `CountingSlots`, `Parking`, `setting`,
`waiting` and every other old builder as they are.

- [ ] **Step 3: Add the new helpers**

Insert, after `steps_of(...)` and before `test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order`:

```python
def a_milestone(
    title: str, stories: Mapping[str, Sequence[str]], blocked_by: Mapping[str, Sequence[str]] | None = None,
) -> list[CardSeed]:
    """The seeds of the milestone `title`, its `stories` (each title with its subtasks' titles), a story blocked by the
    stories `blocked_by` names and each subtask by the one before it."""
    seeds = [CardSeed(title)]
    for name, subtasks in stories.items():
        seeds.append(CardSeed(name, parent=title, blocked_by=(blocked_by or {}).get(name, ())))
        seeds.extend(
            CardSeed(subtask, parent=name, blocked_by=subtasks[k - 1:k] if k else ())
            for k, subtask in enumerate(subtasks)
        )
    return seeds


def a_board(*milestones: list[CardSeed]) -> Wired:
    """The program over `REPO` at `NOW` with `milestones` on its board, every card with its own short id; `REPO` is
    located."""
    w = wired(cards=[seed for seeds in milestones for seed in seeds], now=NOW, uuids=SPREAD_UUIDS)
    w.app.ports.runs.records.locate(REPO)
    return w


class LaneAgents(ScriptedAgent):
    """A scripted agent of its own for each subtask of `worktrees` (each worktree with its subtask's title), playing that
    subtask's `plays`.

    At a subtask's first launch its title is added to `driven`, then its hold of `holds`, when it has one, is called
    before the launch is played. `seen` has, for each first launch, how many subtasks were between their first launch and
    the end of their review, this one included, and how many slots `slots` had given out (`None` without `slots`). The
    launches are each subtask's agent's, in `agents`; `launches` stays empty."""

    def __init__(
        self,
        worktrees: Mapping[Path, str],
        holds: Mapping[str, Hold],
        plays: Mapping[str, Mapping[str, Sequence[Play]]],
        slots: CountingSlots | None,
    ) -> None:
        super().__init__()
        self.worktrees = worktrees
        self.holds = holds
        self.agents = {title: ScriptedAgent(plays.get(title)) for title in worktrees.values()}
        self.slots = slots
        self.lock = threading.Lock()
        self.flying: set[str] = set()
        self.driven: list[str] = []
        self.seen: list[tuple[int, int | None]] = []

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        title = self.worktrees[cwd]
        agent = self.agents[title]
        if not agent.launches:
            with self.lock:
                self.flying.add(title)
                self.driven.append(title)
                self.seen.append((len(self.flying), None if self.slots is None else self.slots.held))
            self.holds.get(title, lambda: None)()
        try:
            return agent.play(argv, cwd, stdout_path)
        finally:
            if agent.launches[-1].phase == "review":
                with self.lock:
                    self.flying.discard(title)


@dataclass(frozen=True)
class Lanes:
    """The lanes of one recorded milestone run, not started. `context` is the one its run is held in: what is written
    there is that run's."""

    service: SuperviseService
    plan: SupervisorPlan
    digest: str
    run_id: str
    context: Context

    async def supervise(
        self, stop: StopSignal, *, max_concurrent: int = 3, slots: asyncio.Semaphore | None = None,
    ) -> list[LaneOutcome]:
        supervising = self.service.supervise(
            self.plan, repo_dir=REPO, commands=VERIFIED, allow_no_verification=False, task_digest=self.digest,
            max_concurrent=max_concurrent, stop=stop, slots=slots,
        )
        return await asyncio.create_task(supervising, context=self.context)


@contextmanager
def recorded(w: Wired, milestone: str, prefix: str = "m7") -> Iterator[Lanes]:
    """The lanes of a fresh run of `milestone`, its branches under `prefix`, as the engine builds them: the run is held
    and its plan recorded in the real store, and its subtasks' worktrees are directories of the command runner."""
    pre = w.milestone_preflights().preflight(
        w.ids[milestone], root=REPO, base_branch="main", branch_prefix=prefix, max_concurrent=3, commands=VERIFIED,
    )
    ports = w.app.ports.runs
    with w.engine().recorded(pre) as held:
        poster = RunCommentService(
            CommentOutboxService(ports.outbox, ports.board, w.fakes.clock), w.fakes.clock, pre.run_id, held.token,
        )
        plan = supervisor_plan(pre.plan.stories, pre.levels, held.rows, branch_prefix=prefix, base_branch="main")
        w.fakes.commands.directories.update(str(worktree) for worktree in worktrees(w, plan))
        digest = ports.steps.workflow_digests(None, None)["task"]
        yield Lanes(w.supervisors(pre.run_record, poster), plan, digest, pre.run_id, copy_context())


def worktrees(w: Wired, *plans: SupervisorPlan) -> dict[Path, str]:
    """The worktree of each subtask `plans` record, with the subtask's title."""
    titles = {card: title for title, card in w.ids.items()}
    return {
        worktree_for(REPO, row.branch): titles[card]
        for plan in plans for _story, subtasks in plan.rows.values() for card, row in subtasks.items()
    }


def agents(
    w: Wired,
    *lanes: Lanes,
    holds: Mapping[str, Hold] | None = None,
    plays: Mapping[str, Mapping[str, Sequence[Play]]] | None = None,
    slots: CountingSlots | None = None,
) -> LaneAgents:
    """The agents of every subtask of `lanes`, which `w` launches from now on."""
    playing = LaneAgents(worktrees(w, *(each.plan for each in lanes)), holds or {}, plays or {}, slots)
    w.fakes.launcher.agent = playing
    return playing


def meets(barrier: threading.Barrier) -> Hold:
    def hold() -> None:
        barrier.wait(HANG_GUARD)

    return hold


def waits(event: threading.Event) -> Hold:
    def hold() -> None:
        assert event.wait(HANG_GUARD)

    return hold


def lane_done(w: Wired, story: str, *completed: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that finished its subtasks `completed`."""
    return done(w.ids[story], 0, *(w.ids[subtask] for subtask in completed))


def lane_blocked(w: Wired, story: str, subtask: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that led the escalation, at the review of its `subtask`."""
    return LaneOutcome(
        kind="escalated", story=w.ids[story], level=0, subtask=w.ids[subtask], failed_phase="review",
        detail=BLOCKED_DETAIL, primary=True,
    )


def stored(w: Wired, lanes: Lanes) -> dict[str, str]:
    """The title of each story and subtask of the run of `lanes` with its status as the store holds it now."""
    titles = {card: title for title, card in w.ids.items()}
    run = w.run(lanes.run_id)
    assert run is not None
    return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}
```

- [ ] **Step 4: Replace the five tests**

Replace everything from `def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():` up to, not
including, `def holding_until_stopped(event: threading.Event) -> Gate:` with:

```python
def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():
    w = a_board(a_milestone("M", {"A": ["a1", "a2"], "B": ["b1"], "C": ["c1"]}))
    together = meets(threading.Barrier(3))
    stop = StopSignal()
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": together, "b1": together, "c1": together})

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [lane_done(w, "A", "a1", "a2"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")]
    assert playing.driven.index("a1") < playing.driven.index("a2")
    assert sorted(playing.driven) == ["a1", "a2", "b1", "c1"]
    assert stored(w, lanes) == dict.fromkeys(["A", "a1", "a2", "B", "b1", "C", "c1"], "done")
    assert (stop.triggered, stop.primary) == (False, None)


def test_no_more_than_max_concurrent_lanes_run():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"], "D": ["d1"]}))
    pairs = meets(threading.Barrier(2))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds=dict.fromkeys(["a1", "b1", "c1", "d1"], pairs))

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=2))

    assert max(flying for flying, _ in playing.seen) == 2
    assert len(playing.seen) == 4
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1"), lane_done(w, "D", "d1"),
    ]


def test_two_calls_sharing_one_semaphore_never_exceed_it_combined():
    w = a_board(
        a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}),
        a_milestone("N", {"D": ["d1"], "E": ["e1"], "F": ["f1"]}),
    )
    slots = CountingSlots(2)
    pairs = meets(threading.Barrier(2))
    with recorded(w, "M") as first, recorded(w, "N", "m8") as second:
        playing = agents(
            w, first, second, holds=dict.fromkeys(["a1", "b1", "c1", "d1", "e1", "f1"], pairs), slots=slots,
        )

        async def both() -> list[list[LaneOutcome]]:
            return await asyncio.gather(
                first.supervise(StopSignal(), max_concurrent=3, slots=slots),
                second.supervise(StopSignal(), max_concurrent=3, slots=slots),
            )

        outcomes = asyncio.run(both())

    assert outcomes == [
        [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")],
        [lane_done(w, "D", "d1"), lane_done(w, "E", "e1"), lane_done(w, "F", "f1")],
    ]
    assert len(playing.seen) == 6
    assert all(flying <= held <= 2 for flying, held in playing.seen)
    assert (slots.peak, slots.acquired, slots.held) == (2, 6, 0)


def test_an_escalation_in_one_sharing_call_leaves_the_other_its_slots():
    w = a_board(a_milestone("M", {"X": ["x1"]}), a_milestone("N", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}))
    y_running = threading.Event()
    slots = CountingSlots(2)
    x_stop, y_stop = StopSignal(), StopSignal()
    with recorded(w, "M") as x_lanes, recorded(w, "N", "m8") as y_lanes:
        agents(
            w, x_lanes, y_lanes, plays={"x1": BLOCKED}, slots=slots,
            holds={"x1": waits(y_running), "a1": y_running.set, "b1": y_running.set, "c1": y_running.set},
        )

        async def both() -> list[list[LaneOutcome]]:
            return await asyncio.gather(
                x_lanes.supervise(x_stop, max_concurrent=3, slots=slots),
                y_lanes.supervise(y_stop, max_concurrent=3, slots=slots),
            )

        x_outcomes, y_outcomes = asyncio.run(both())

    assert x_outcomes == [lane_blocked(w, "X", "x1")]
    assert y_outcomes == [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1")]
    assert (stored(w, x_lanes)["X"], stored(w, y_lanes)["C"]) == ("escalated", "done")
    assert (x_stop.primary, y_stop.triggered, y_stop.primary) == (w.ids["X"], False, None)
    assert (slots.peak, slots.held) == (2, 0)


def test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1", "b2"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    b_running = threading.Event()
    agent = Parking()
    stop = StopSignal()

    def b1() -> None:
        stop.register(agent)
        b_running.set()
        assert agent.paused.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"a1": waits(b_running), "b1": b1}, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3))

    assert outcomes == [
        lane_blocked(w, "A", "a1"),
        LaneOutcome(kind="stopped", story=w.ids["B"], level=0, subtask=w.ids["b1"], before_phase="mark_in_progress"),
        LaneOutcome(kind="pending", story=w.ids["C"], level=1),
    ]
    assert sorted(playing.driven) == ["a1", "b1"]
    assert stored(w, lanes) == {
        "A": "escalated", "a1": "escalated", "B": "stopped", "b1": "stopped", "b2": "pending", "C": "pending",
        "c1": "pending",
    }
    assert (stop.triggered, stop.primary) == (True, w.ids["A"])
```

- [ ] **Step 5: Run the file**

```bash
timeout 300 uv run pytest -q --durations=6 $F
```

Expected: `31 passed`; the five new tests between 0.2 and 0.8 s, none over 1 s.

- [ ] **Step 6: See each test fail for the right reason**

Flip one expectation at a time, run the file with `timeout 300 uv run pytest -q $F`, read the failure, put it back:

| Test | Flip | The failure shows |
|---|---|---|
| `test_every_ready_story_...` | `lane_done(w, "A", "a1", "a2")` to `lane_done(w, "A", "a1")` | `kind='done'` with both subtask ids in `completed` |
| `test_no_more_than_max_concurrent_lanes_run` | `playing.seen) == 2` to `== 3` | `assert 2 == 3` |
| `test_two_calls_sharing_...` | `(2, 6, 0)` to `(3, 6, 0)` | `(2, 6, 0) == (3, 6, 0)` |
| `test_an_escalation_in_one_sharing_call_...` | `("escalated", "done")` to `("done", "done")` | `'escalated' != 'done'` |
| `test_an_escalation_parks_...` | `before_phase="mark_in_progress"` to `before_phase="verify"` | `kind='stopped'` with `before_phase='mark_in_progress'` |

Then break the code under test, one mutant at a time, run the file, and restore with `git checkout -- unlit`:

| Mutant | Edit | Red tests |
|---|---|---|
| one slot too many | `supervise_service.py`: `asyncio.Semaphore(max_concurrent)` to `asyncio.Semaphore(max_concurrent + 1)` | `test_no_more_than_max_concurrent_lanes_run` |
| slots ignored | `supervise_service.py`: `if slots is None else slots` to `if True else slots` | both sharing tests |
| slot leaked | `supervise_service.py`: `lambda _: slots.release()` to `lambda t: None if t.exception() else slots.release()` | `test_an_escalation_in_one_sharing_call_...` (`(2, 1) == (2, 0)`) |
| reversed subtasks | `lane_service.py`: `enumerate(remaining)` to `enumerate(remaining[::-1])` | `test_every_ready_story_...`, `test_an_escalation_parks_...` (takes 30 s: a hold runs into `HANG_GUARD`) |
| escalation asks a pause | `lane_service.py`, in `if result.status == "escalated":`: `stop.trigger(story_id)` to `stop.request("pause")` | both escalation tests |

The second half of the file may turn red too under a mutant; that is fine. Check after the last one:

```bash
git status --short
```

Expected: only the test file is modified.

- [ ] **Step 7: Update the two map notes**

In `docs/project/engine-test-map/test_orchestrate.md`:
- line 483 (`test_at_most_max_concurrent_lanes_run:2434`): replace the note `the window is a barrier` with
  `the window is a barrier at each subtask's first agent launch; a subtask counts until its review ends`;
- line 510 (`test_an_escalation_parks_running_lanes_and_blocks_new_ones:3559`): replace the note
  `the parked agent is a registered stand-in; real pygents agents are the replay's` with
  `the parked lane's agent is held at its first launch until the stop pauses a registered stand-in; real pygents agents are the replay's`.

- [ ] **Step 8: Check the ids, the leftovers and the stability**

```bash
uv run pytest --collect-only -q $F | grep :: > /tmp/rc69a-after.txt; diff /tmp/rc69a-before.txt /tmp/rc69a-after.txt && echo same
grep -nw "InFlight\|meeting" $F
for f in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do echo "$f $(grep -rlw $f tests | wc -l)"; done
for i in 1 2 3 4 5 6 7 8 9 10; do timeout 120 uv run pytest -q $F | tail -1; done
```

Expected: `same`; no `grep` line; every fake still named by five or more files, so nothing is deleted; ten times
`31 passed`.

- [ ] **Step 9: Gates**

```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green (the suite takes about five minutes: run it once, in the background if the shell's limit is
shorter).

- [ ] **Step 10: Commit**

```bash
git add tests/modules/runs/application/services/test_supervise_service.py docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'MSG'
tests(runs): the first half of supervise_service runs the real code

Every test from the top of the file through
test_an_escalation_parks_the_running_lane_and_its_dependent_stays_pending runs SuperviseService over the wired program: the
milestones are on the real board, each run is held and its plan recorded in the real store, and the real graph, lanes and
walker drive every subtask over real git. The lanes are steered at the agent: each subtask has a scripted agent of its own,
held at its first launch, and an escalation is a review that leaves a blocker. The new helpers stand beside the old rig,
which the second half (RC.69b) still uses, so LEGACY_RUNS is unchanged. No id is dropped.

The code wins: a write goes to the run held in the current context, so each call is supervised in the context its run was
held in; the parked lane stops before mark_in_progress, the step after the launch it was held at.

Map: two notes of test_orchestrate.md say where the lanes are held now.

Time: the five tests in about 2.5 s with temporary files in RAM, about 500 ms each, over the 150 ms mark; none over 1 s
(slowest 0.8 s). The time is the walks: one to six whole task walks a test, each with its worktree, its commits and its git
checks.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

If this run's flow gives a `Plan-Hash` trailer for the commit, add it as the last line. Report the times of the five tests
(over 150 ms each, none over 1 s) and that no id was dropped.
