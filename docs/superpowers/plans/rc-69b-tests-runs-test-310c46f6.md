# RC.69b tests(runs): test_supervise_service.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_supervise_service.py` from
`test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` to the end runs the real code over `wired(...)`, every id
kept, and the file's old rig is gone.

**Architecture:** the tests use the helpers RC.69a left in the file: `a_board(a_milestone(...))` puts the cards on the real
board, `recorded(w, "M")` holds a real run and records its plan, `agents(w, lanes, holds=, plays=)` steers each subtask at
the agent, and `Lanes.supervise(...)` runs the real `SuperviseService` with the real graph, lanes, walker, store and `git`.
This card teaches those helpers closed stories and merged bases, adds five small readers and builders, moves the tests and
deletes the old builders. `wired.py` and `unlit/` are not changed.

**Tech Stack:** Python 3.13, pytest, `uv`, `asyncio`, `threading`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`310c46f6`, summarized below) is the spec. It binds the milestone's spec
and plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written: the file's 31 tests pass, in every one of
over ten runs; `tests/architecture`, `ruff` and `xarch check --strict` are green with it; every flip and mutant of Step 7 was
run. The whole suite was not run: Step 10 does.

---

## The card (the spec of this plan)

Card RC.69b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 69, the second
card of its split.

**Deliverable:** every test function from `test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped` to the end of
the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`. An old builder whose last user
this card moves is removed. A fake or helper with no user left is deleted with its port test and its `LEGACY_RUNS` entry.
Green on its own.

**Story G rules for each batch:**
- An assertion on a fake's calls or journal becomes an assertion on what the store recorded, what the board holds, what
  the repository holds, or what an edge recorded. `FakeGraphRunner.calls` and `.graphs` go: the order in which lanes ran is
  read from the store's events.
- A scripted exception of a fake of own code becomes the condition that makes the real code raise it; where no edge
  reaches it, the case is `fake-only`.
- A test over 1 s is reported with where the time goes; a file whose tests average over 150 ms is reported too.

**The migration recipe:** (1) record the ids; (2) read the file; (3) swap the wiring to `wired`, paths under `SANDBOX`;
(4) see each test fail for the right reason; (5) move the assertions off own-code fakes; (6) inject failures at the edge
or as a real condition, else drop the case by name; (7) delete what nothing names; (8) check times, ids and
`tests/architecture`; (9) gates and commit.

**Out of scope:** the other Story G batches; other modules' tests; `tests/fakes/edges.py`, `tests/fakes/scripted_agent.py`,
`tests/fakes/fake_board_port.py`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`, `tests/cli/`; any change of
`unlit/` behaviour.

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

1. A merged base built before its blockers finished: `test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it`
   reads the order from the store's events and checks that the base's branch holds both blockers' last commits.
2. An interrupted run that ends while a lane's agent still works, or whose agents are never told to stop: the base-exception
   and cancel tests hold the agent past the abort; Step 7's mutants `abort dropped` and `threads not waited for` turn both red.
3. A queued lane that keeps waiting for another run's slot after a pause, a cancel or an escalation: the six rows of
   `test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it`; mutant `queued lane ignores the stop`.
4. A `git` command or a suite that blocks the event loop: the thread test fails on any edge call made on the loop's thread,
   and asserts which edges the base reached, so an empty record cannot pass.
5. A plan with a hole (a story with no root, a blocker that is no story) that runs half its lanes:
   the last two tests assert nothing was launched and every stored row is still `pending`.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `a_plan(a_story(..., status="done"))` | `a_milestone(..., closed=[...])`: the cards are `done` on the board, and `a_finished_branch` makes the branch a dependent stacks on |
| a subtask-less open story | `reopened(w, lanes, "J")`: the real preflight refuses one (`CardShapeError`), so the plan's closed `J` is opened before the real service gets the plan. Where `J` only has to pass its blocker on, it stays closed |
| `steps_of(journal)` | `marks(w, lanes)`, from the store's `subtask_upsert` events; a base's resolver is `("base C", "started")` |
| `("ensure_worktree", ...)`, `("merge_tip", ...)` | `branch_exists(base)`, the base's worktree folder, `holds_work_of(base, *tips)` |
| `graph.graphs`, `graph.calls[C]` | the repository: each story's branch holds the work of the tips it is stacked on |
| a gate that raises | a hold that raises at the agent: the very object comes out of `supervise` |
| `SubtaskDrive("stopped", before_phase="verify")` | the walker parks before `mark_in_progress`, the step after the launch it was held at |
| `FakeWorkflowSteps` and `FakeSubtaskWalker` patched to note their thread | the three edges (`git`, the command runner, the launcher) wrapped to note theirs |

Three differences to know, none of them a dropped id:
- A parked lane no longer answers `done` after the stop, as a fake drive could: the real walker checks the stop before its
  next step, so the running sibling ends `stopped`.
- The names the graph forwards tips under (`tip_<short id>`) were only visible in `FakeGraphRunner`; no lane reads them. The
  forwarding itself is proved by the adapter's tests (`GG` in the test map).
- Waves count open stories only, so a story behind closed ones is at level 0 where the hand-built plan said 1 or 2.

Every scripted `implement` writes the same file, so two open blockers always conflict and their base goes through the
`resolve` agent. Blockers closed through `a_finished_branch` each add their own file and merge clean.

## File structure

- Modify: `tests/modules/runs/application/services/test_supervise_service.py` (imports and constants, old rig removed,
  helpers grown, the second half's tests)
- Modify: `docs/project/engine-test-map/test_orchestrate.md:501,505,533,923,924` (five notes)

No file is created. No fake is deleted: each of the seven old fakes is still named by `story_rig.py` (RC.70a to RC.76 use
it), so `LEGACY_RUNS` is unchanged.

---

### Task 1: The rest of the supervise tests runs the real code

**Files:**
- Modify: `tests/modules/runs/application/services/test_supervise_service.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md:501,505,533,923,924`

**Interfaces:**
- Consumes, already in the test file: `a_board(*milestones) -> Wired`, `recorded(w, milestone, prefix="m7")` (a context
  manager yielding `Lanes`), `Lanes.supervise(stop, *, max_concurrent=3, slots=None)`,
  `agents(w, *lanes, holds=, plays=, slots=) -> LaneAgents`, `LaneAgents.driven`, `waits(event)`,
  `stored(w, lanes) -> dict[str, str]`, `CountingSlots`, `Parking`, `BLOCKED`, `BLOCKED_DETAIL`, `VERIFIED`; from
  `tests/modules/runs/application/wired.py`: `git(repository, *args) -> str`.
- Produces, in the test file only: `a_milestone(..., closed=())`, `titled(w) -> dict[str, str]`,
  `lane_done(w, story, *completed, level=0, base=None)`, `marks(w, lanes) -> list[tuple[str, str]]`,
  `a_finished_branch(w, lanes, story, base="main") -> str`, `reopened(w, lanes, story) -> Lanes`,
  `branch_exists(branch) -> bool`, `holds_work_of(branch, *tips) -> bool`.

- [ ] **Step 1: Record the ids and the green start**

```bash
df -i /tmp | tail -1
mkdir -p /tmp/rc69b-run && export TMPDIR=/tmp/rc69b-run
F=tests/modules/runs/application/services/test_supervise_service.py
uv run pytest --collect-only -q $F | grep :: > /tmp/rc69b-before.txt
wc -l < /tmp/rc69b-before.txt
timeout 100 uv run pytest -q $F
```

Expected: `31`, then `31 passed`. `TMPDIR` must be in RAM (`/tmp` is a tmpfs here). `/tmp` has few free inodes, and each
run of the file takes about 4000: when they run out, tests end in setup errors or hang, which says nothing about the code.
Free them by emptying your own folder only: `rm -rf /tmp/rc69b-run && mkdir /tmp/rc69b-run`.

- [ ] **Step 2: Replace the imports and the constants**

Replace everything from the first line of the file up to, not including, `class CountingSlots(asyncio.Semaphore):` with
(two blank lines before the class):

```python
import asyncio
import json
import threading
from collections.abc import Callable, Collection, Iterator, Mapping, Sequence
from contextlib import contextmanager
from contextvars import Context, copy_context
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Literal

import pytest

from tests.fakes.edges import REPO
from tests.fakes.scripted_agent import Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, git, wired
from tests.modules.runs.builders import a_card_uuid
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

HANG_GUARD = 30.0
GHOST = a_card_uuid("99999999")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
Hold = Callable[[], None]
VERIFIED = ("true",)
BLOCKED: Mapping[str, Sequence[Play]] = {"review": [Answers({"unresolved_blockers": ["b1"]})]}
"""The plays of a subtask whose review leaves a blocker, so its walk escalates."""
BLOCKED_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
```

- [ ] **Step 3: Delete the old rig**

Delete everything from `def setting(event: threading.Event, answer: SubtaskDrive = DONE) -> Gate:` up to, not including,
`def a_milestone(`. That removes `setting`, `waiting`, `a_story`, `tip_of`, `root_of`, `planned_of`, `rows_of`, `a_plan`,
`a_service`, `supervising`, `done`, `escalated`, `driven` and `steps_of`. `CountingSlots` and `Parking` stay.

- [ ] **Step 4: Teach the helpers closed stories and merged bases**

Replace the function `a_milestone`, whole, with:

```python
def a_milestone(
    title: str,
    stories: Mapping[str, Sequence[str]],
    blocked_by: Mapping[str, Sequence[str]] | None = None,
    closed: Collection[str] = (),
) -> list[CardSeed]:
    """The seeds of the milestone `title`, its `stories` (each title with its subtasks' titles), a story blocked by the
    stories `blocked_by` names and each subtask by the one before it; a story of `closed` is `done`, its subtasks too."""
    seeds = [CardSeed(title)]
    for name, subtasks in stories.items():
        status = "done" if name in closed else None
        seeds.append(CardSeed(name, parent=title, blocked_by=(blocked_by or {}).get(name, ()), status=status))
        seeds.extend(
            CardSeed(subtask, parent=name, blocked_by=subtasks[k - 1:k] if k else (), status=status)
            for k, subtask in enumerate(subtasks)
        )
    return seeds
```

In the class `LaneAgents`, replace the `class` line and the docstring with:

```python
class LaneAgents(ScriptedAgent):
    """A scripted agent of its own for each subtask of `worktrees` (each worktree with its subtask's title), playing that
    subtask's `plays`; a merged base's resolver is the subtask titled `base <story's title>`.

    At a subtask's first launch its title is added to `driven`, then its hold of `holds`, when it has one, is called
    before the launch is played. `seen` has, for each first launch, how many subtasks were between their first launch and
    the end of their review (a resolver, of its `resolve`), this one included, and how many slots `slots` had given out
    (`None` without `slots`). The launches are each subtask's agent's, in `agents`; `launches` stays empty."""
```

and, at the end of its `play`, replace `if agent.launches[-1].phase == "review":` with:

```python
            if agent.launches[-1].phase in ("review", "resolve"):
```

Replace the `def` line and the docstring of `recorded` (the `@contextmanager` line above and the body below stay) with:

```python
def recorded(w: Wired, milestone: str, prefix: str = "m7") -> Iterator[Lanes]:
    """The lanes of a fresh run of `milestone`, its branches under `prefix`, as the engine builds them: the run is held
    and its plan recorded in the real store, and the worktrees of its subtasks and merged bases are directories of the
    command runner."""
```

Replace the function `worktrees`, whole, with:

```python
def worktrees(w: Wired, *plans: SupervisorPlan) -> dict[Path, str]:
    """The worktree of each subtask `plans` record, with the subtask's title, and of each merged base they root a story
    on, with `base <story's title>`."""
    titles = titled(w)
    found = {
        worktree_for(REPO, row.branch): titles[card]
        for plan in plans for _story, subtasks in plan.rows.values() for card, row in subtasks.items()
    }
    bases = {
        worktree_for(REPO, root.branch): f"base {titles[story]}"
        for plan in plans for story, root in plan.roots.items() if root.kind == "merged"
    }
    return {**found, **bases}


def titled(w: Wired) -> dict[str, str]:
    """The title of each seeded card by its id."""
    return {card: title for title, card in w.ids.items()}
```

Replace everything from `def lane_done(w: Wired, story: str, *completed: str) -> LaneOutcome:` up to, not including,
`def test_every_ready_story_runs_at_once_and_each_keeps_its_subtask_order():` with (two blank lines before the test):

```python
def lane_done(
    w: Wired, story: str, *completed: str, level: int | None = 0, base: RootPlan | None = None,
) -> LaneOutcome:
    """The outcome of the story `story` of the wave `level` that finished its subtasks `completed`, on the merged base
    `base` when it has one."""
    return LaneOutcome(
        kind="done", story=w.ids[story], level=level, completed=tuple(w.ids[subtask] for subtask in completed), base=base,
    )


def lane_blocked(w: Wired, story: str, subtask: str) -> LaneOutcome:
    """The outcome of the first-wave story `story` that led the escalation, at the review of its `subtask`."""
    return LaneOutcome(
        kind="escalated", story=w.ids[story], level=0, subtask=w.ids[subtask], failed_phase="review",
        detail=BLOCKED_DETAIL, primary=True,
    )


def stored(w: Wired, lanes: Lanes) -> dict[str, str]:
    """The title of each story and subtask of the run of `lanes` with its status as the store holds it now."""
    titles = titled(w)
    run = w.run(lanes.run_id)
    assert run is not None
    return {titles[row.card_id]: row.status for story in run.stories for row in (story, *story.subtasks)}


def marks(w: Wired, lanes: Lanes) -> list[tuple[str, str]]:
    """Each subtask of the run of `lanes` the store recorded `started` or `done`, with that status, once each, in the
    order of its events; a merged base's resolver is `base <story's title>`."""
    titles = titled(w)
    names = {**titles, **{f"base-{card}": f"base {title}" for card, title in titles.items()}}
    with w.app.run_store.connect() as connection:
        rows = connection.execute(
            "SELECT card_id, payload FROM events WHERE run_id = ? AND kind = 'subtask_upsert' ORDER BY seq",
            (lanes.run_id,),
        ).fetchall()
    seen = [(names[row["card_id"]], json.loads(row["payload"])["status"]) for row in rows]
    return [mark for mark in dict.fromkeys(seen) if mark[1] in ("started", "done")]


def a_finished_branch(w: Wired, lanes: Lanes, story: str, base: str = "main") -> str:
    """The branch the closed story `story` ends on, made from `base` with one commit that adds `<story>.txt`."""
    branch = lanes.plan.tips[w.ids[story]]
    git(REPO, "checkout", "-q", "-b", branch, base)
    (REPO / f"{story}.txt").write_text(f"{story}\n", encoding="utf-8")
    git(REPO, "add", "--all")
    git(REPO, "commit", "-q", "-m", f"finish {story}")
    git(REPO, "checkout", "-q", "main")
    return branch


def reopened(w: Wired, lanes: Lanes, story: str) -> Lanes:
    """`lanes` with the closed story `story` of its plan open: one with no subtasks, which no preflight plans."""
    stories = tuple(
        replace(each, status="todo") if each.id == w.ids[story] else each for each in lanes.plan.stories
    )
    return replace(lanes, plan=replace(lanes.plan, stories=stories))


def branch_exists(branch: str) -> bool:
    return bool(git(REPO, "branch", "--list", branch).strip())


def holds_work_of(branch: str, *tips: str) -> bool:
    """Whether `branch` holds every commit each of `tips` ends on."""
    held = git(REPO, "rev-list", branch).split()
    return all(git(REPO, "rev-parse", tip).strip() in held for tip in tips)
```

- [ ] **Step 5: Replace the tests**

Replace everything from `def holding_until_stopped(event: threading.Event) -> Gate:` to the end of the file with:

```python
@pytest.mark.parametrize("answer, plays, primary, requested", [
    pytest.param(lambda stop: None, {"f1": BLOCKED}, "F", None, id="an escalation"),
    pytest.param(lambda stop: stop.request("pause"), {}, None, "pause", id="a pause"),
])
def test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped(answer, plays, primary, requested):
    w = a_board(a_milestone("M", {"F": ["f1"], "N": ["n1"], "Q": ["q1"]}))
    slots = CountingSlots(2)
    second_running = threading.Event()
    agent = Parking()
    stop = StopSignal()

    def f1() -> None:
        assert slots.someone_waits.wait(HANG_GUARD)
        assert second_running.wait(HANG_GUARD)
        answer(stop)

    def n1() -> None:
        stop.register(agent)
        second_running.set()
        assert agent.paused.wait(HANG_GUARD)

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, holds={"f1": f1, "n1": n1}, plays=plays, slots=slots)

        outcomes = asyncio.run(lanes.supervise(stop, max_concurrent=3, slots=slots))

    parked = [
        LaneOutcome(kind="stopped", story=w.ids[story], level=0, subtask=w.ids[subtask], before_phase="mark_in_progress")
        for story, subtask in (("F", "f1"), ("N", "n1"))
    ]
    assert outcomes == [
        parked[0] if primary is None else lane_blocked(w, "F", "f1"),
        parked[1],
        LaneOutcome(kind="stopped", story=w.ids["Q"], level=0, subtask=w.ids["q1"], before_phase=None),
    ]
    assert sorted(playing.driven) == ["f1", "n1"]
    assert (stored(w, lanes)["Q"], stored(w, lanes)["q1"]) == ("stopped", "pending")
    assert (stop.triggered, stop.primary, stop.requested) == (True, primary and w.ids[primary], requested)
    assert (slots.acquired, slots.held, slots.waiting) == (2, 0, 0)


@pytest.mark.parametrize("fire", [
    pytest.param(lambda stop: stop.request("pause"), id="a pause"),
    pytest.param(lambda stop: stop.request("cancel"), id="a cancel"),
    pytest.param(lambda stop: stop.trigger(GHOST), id="an escalation"),
])
@pytest.mark.parametrize("fired", [pytest.param("while it waits", id="queued"), pytest.param("before", id="already fired")])
def test_a_lane_queued_on_a_slot_another_run_holds_ends_stopped_without_it(fire, fired):
    w = a_board(a_milestone("M", {"Q": ["q1"]}))
    slots = CountingSlots(1)
    stop = StopSignal()

    async def beside_another_run(lanes: Lanes) -> tuple[bool, list[LaneOutcome]]:
        await slots.acquire()
        if fired == "before":
            fire(stop)
        task = asyncio.create_task(lanes.supervise(stop, slots=slots))
        if fired != "before":
            assert await asyncio.to_thread(slots.someone_waits.wait, HANG_GUARD)
            fire(stop)
        ended, _ = await asyncio.wait({task}, timeout=HANG_GUARD)
        ended_while_held = task in ended
        slots.release()
        return ended_while_held, await task

    with recorded(w, "M") as lanes:
        playing = agents(w, lanes, slots=slots)

        ended_while_held, outcomes = asyncio.run(beside_another_run(lanes))

    assert ended_while_held is True
    assert outcomes == [LaneOutcome(kind="stopped", story=w.ids["Q"], level=0, subtask=w.ids["q1"])]
    assert stored(w, lanes) == {"Q": "stopped", "q1": "pending"}
    assert (playing.driven, slots.acquired, slots.held, slots.waiting) == ([], 1, 0, 0)


def holding_until_aborted(
    stop: StopSignal, running: threading.Event, aborted: threading.Event, release: threading.Event, seen: list[str],
) -> Hold:
    def hold() -> None:
        stop.on_abort(aborted.set)
        running.set()
        assert aborted.wait(HANG_GUARD)
        seen.append("aborted")
        assert release.wait(HANG_GUARD)
        seen.append("returned")

    return hold


async def turns(count: int = 100) -> None:
    for _ in range(count):
        await asyncio.sleep(0)


@pytest.mark.parametrize("raised", [
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
    pytest.param(Killed(), id="a plain BaseException"),
])
def test_a_base_exception_in_one_lane_stops_the_others_agents_and_waits_for_its_thread(raised):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}))
    b_running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []
    stop = StopSignal()

    def a1() -> None:
        assert b_running.wait(HANG_GUARD)
        raise raised

    def releasing() -> None:
        assert aborted.wait(HANG_GUARD)
        seen.append("releasing")
        release.set()

    helper = threading.Thread(target=releasing)

    async def supervised(lanes: Lanes) -> None:
        helper.start()
        try:
            await lanes.supervise(stop, max_concurrent=2)
        finally:
            seen.append("ended")

    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"a1": a1, "b1": holding_until_aborted(stop, b_running, aborted, release, seen)})

        try:
            with pytest.raises(type(raised)) as caught:
                asyncio.run(supervised(lanes))
        finally:
            release.set()
            helper.join(HANG_GUARD)

    assert caught.value is raised
    assert [mark for mark in seen if mark != "aborted"] == ["releasing", "returned", "ended"]
    assert stored(w, lanes) == dict.fromkeys(["A", "a1", "B", "b1"], "started")
    assert (stop.aborted, stop.primary) == (True, None)


def test_a_cancelled_supervise_stops_its_lanes_agents_and_ends_only_after_their_threads():
    w = a_board(a_milestone("M", {"A": ["a1"]}))
    running, aborted, release = threading.Event(), threading.Event(), threading.Event()
    seen: list[str] = []
    slots = CountingSlots(1)
    stop = StopSignal()

    async def cancelled(lanes: Lanes) -> tuple[bool, bool, int]:
        task = asyncio.create_task(lanes.supervise(stop, slots=slots))
        assert await asyncio.to_thread(running.wait, HANG_GUARD)
        task.cancel()
        assert await asyncio.to_thread(aborted.wait, HANG_GUARD)
        await turns()
        ended_on_one, held = task.done(), slots.held
        task.cancel()
        await turns()
        ended_on_two = task.done()
        release.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        seen.append("ended")
        return ended_on_one, ended_on_two, held

    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"a1": holding_until_aborted(stop, running, aborted, release, seen)})

        try:
            answered = asyncio.run(cancelled(lanes))
        finally:
            release.set()

    assert seen == ["aborted", "returned", "ended"]
    assert (answered, slots.held, stop.aborted) == ((False, False, 1), 0, True)


def test_a_story_starts_when_its_blocker_finishes_not_after_its_wave():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A"]}))
    c_started = threading.Event()
    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"b1": waits(c_started), "c1": c_started.set})

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3))

    assert outcomes == [lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1)]


def test_a_chain_finishes_with_one_slot():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"B": ["A"], "C": ["B"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=1))

    assert playing.driven == ["a1", "b1", "c1"]
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1", level=1), lane_done(w, "C", "c1", level=2),
    ]


def test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath():
    w = a_board(
        a_milestone("M", {"A": ["a1"], "J": [], "C": ["c1"]}, blocked_by={"J": ["A"], "C": ["J"]}, closed=["J"]),
    )
    with recorded(w, "M") as lanes:
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3))

    assert marks(w, lanes) == [("a1", "started"), ("a1", "done"), ("c1", "started"), ("c1", "done")]
    assert outcomes == [lane_done(w, "A", "a1"), lane_done(w, "C", "c1")]


def test_a_story_with_nothing_left_takes_no_slot():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "J": [], "D": ["d1"], "S": ["s1"]}, blocked_by={"J": ["A", "B"], "D": ["A"]},
        closed=["A", "B", "J", "D"],
    ))
    slots = CountingSlots(1)
    with recorded(w, "M") as held:
        lanes = reopened(w, held, "J")
        tips = [a_finished_branch(w, lanes, story) for story in ("A", "B")]
        playing = agents(w, lanes, slots=slots)

        outcomes = asyncio.run(lanes.supervise(StopSignal(), max_concurrent=3, slots=slots))

    root = lanes.plan.roots[w.ids["J"]]
    assert slots.acquired == 2
    assert playing.driven == ["s1"]
    assert holds_work_of(root.branch, *tips)
    assert outcomes == [lane_done(w, "S", "s1"), lane_done(w, "J", level=None, base=root)]


def test_a_milestone_with_no_stories_has_nothing_to_run():
    w = a_board(a_milestone("M", {}))
    with recorded(w, "M") as lanes:
        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    assert (outcomes, stored(w, lanes), w.fakes.launcher.calls, w.fakes.commands.calls) == ([], {}, [], [])


def test_each_story_is_a_node_forwarding_its_tip_to_its_dependents():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"B": ["A"], "C": ["A", "B"]}, closed=["A"],
    ))
    with recorded(w, "M") as lanes:
        a_finished_branch(w, lanes, "A")
        agents(w, lanes)

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    tips = {story: lanes.plan.tips[w.ids[story]] for story in ("A", "B", "C")}
    root = lanes.plan.roots[w.ids["C"]]
    assert holds_work_of(tips["B"], tips["A"])
    assert holds_work_of(root.branch, tips["A"], tips["B"])
    assert holds_work_of(tips["C"], root.branch)
    assert outcomes == [lane_done(w, "B", "b1"), lane_done(w, "C", "c1", level=1, base=root)]


@pytest.mark.parametrize("stories, blocked_by, closed, expected", [
    pytest.param(
        {"A": ["a1"], "B": ["b1"], "C": ["c1"], "E": ["e1"]}, {"C": ["A", "B"], "E": ["C"]}, ["B"],
        [("A", "escalated"), ("C", "pending"), ("E", "pending")], id="a merged story",
    ),
    pytest.param(
        {"A": ["a1"], "B": ["b1"], "J": [], "D": ["d1"]}, {"J": ["A", "B"], "D": ["J"]}, ["B", "J"],
        [("A", "escalated"), ("D", "pending")], id="a subtask-less merged story",
    ),
])
def test_a_failed_blocker_leaves_the_stories_behind_it_pending_and_builds_no_base(stories, blocked_by, closed, expected):
    w = a_board(a_milestone("M", stories, blocked_by=blocked_by, closed=closed))
    stop = StopSignal()
    with recorded(w, "M") as held:
        lanes = reopened(w, held, "J") if "J" in stories else held
        a_finished_branch(w, lanes, "B")
        playing = agents(w, lanes, plays={"a1": BLOCKED})

        outcomes = asyncio.run(lanes.supervise(stop))

    [base] = [root.branch for root in lanes.plan.roots.values() if root.kind == "merged"]
    titles = titled(w)
    assert [(titles[outcome.story], outcome.kind) for outcome in outcomes] == expected
    assert outcomes[0] == lane_blocked(w, "A", "a1")
    assert playing.driven == ["a1"]
    assert (branch_exists(lanes.plan.tips[w.ids["A"]]), branch_exists(base)) == (True, False)
    assert not worktree_for(REPO, base).exists()
    assert stop.primary == w.ids["A"]


def test_a_merged_story_runs_after_every_blocker_and_its_dependent_after_it():
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "D": ["d1"], "C": ["c1"]}, blocked_by={"D": ["A"], "C": ["B", "D"]},
    ))
    b_driving = threading.Event()
    with recorded(w, "M") as lanes:
        agents(w, lanes, holds={"b1": b_driving.set, "a1": waits(b_driving)})

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    order = marks(w, lanes)
    root = lanes.plan.roots[w.ids["C"]]
    base = order.index(("base C", "started"))
    assert order.index(("b1", "done")) < base
    assert order.index(("d1", "done")) < base < order.index(("c1", "started"))
    assert holds_work_of(root.branch, *(lanes.plan.tips[w.ids[story]] for story in ("B", "D")))
    assert outcomes == [
        lane_done(w, "A", "a1"), lane_done(w, "B", "b1"), lane_done(w, "D", "d1", level=1),
        lane_done(w, "C", "c1", level=2, base=root),
    ]


@pytest.mark.parametrize("closed, expected", [
    pytest.param(["A", "B"], {"git", "suite"}, id="clean merges"),
    pytest.param([], {"agent", "git", "suite"}, id="a conflict resolved by the integrate walk"),
])
def test_a_merged_bases_git_and_verify_calls_run_off_the_event_loop_thread(monkeypatch, closed, expected):
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"], "C": ["c1"]}, blocked_by={"C": ["A", "B"]}, closed=closed))
    calls: list[tuple[str, int, str]] = []

    def spied(edge: str, real: Callable[..., object]) -> Callable[..., object]:
        def call(*args: object, **kwargs: object) -> object:
            calls.append((edge, threading.get_ident(), str((args, kwargs))))
            return real(*args, **kwargs)

        return call

    with recorded(w, "M") as lanes:
        for story in closed:
            a_finished_branch(w, lanes, story)
        agents(w, lanes)
        monkeypatch.setattr(w.fakes.git, "run", spied("git", w.fakes.git.run))
        monkeypatch.setattr(w.fakes.commands, "run", spied("suite", w.fakes.commands.run))
        monkeypatch.setattr(w.fakes.launcher, "launch", spied("agent", w.fakes.launcher.launch))

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    root = lanes.plan.roots[w.ids["C"]]
    worktree = str(worktree_for(REPO, root.branch))
    assert outcomes[-1] == lane_done(w, "C", "c1", level=0 if closed else 1, base=root)
    assert {edge for edge, _, given in calls if worktree in given} == expected
    assert [given for _, thread, given in calls if thread == threading.get_ident()] == []


@pytest.mark.parametrize("plays, order, escalated", [
    pytest.param({}, [("b1", "started"), ("b1", "done"), ("e1", "started"), ("e1", "done")], False, id="B finishes"),
    pytest.param({"b1": BLOCKED}, [("b1", "started")], True, id="B escalates"),
])
def test_a_done_merged_storys_dependent_waits_for_its_blockers(plays, order, escalated):
    w = a_board(a_milestone(
        "M", {"A": ["a1"], "B": ["b1"], "C": ["c1"], "E": ["e1"]}, blocked_by={"C": ["A", "B"], "E": ["C"]},
        closed=["A", "C"],
    ))
    with recorded(w, "M") as lanes:
        a_finished_branch(w, lanes, "C")
        agents(w, lanes, plays=plays)

        outcomes = asyncio.run(lanes.supervise(StopSignal()))

    assert marks(w, lanes) == order
    assert outcomes == (
        [lane_blocked(w, "B", "b1"), LaneOutcome(kind="pending", story=w.ids["E"], level=0)] if escalated
        else [lane_done(w, "B", "b1"), lane_done(w, "E", "e1")]
    )


def test_a_story_missing_from_the_plans_roots_raises_before_any_lane():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}, blocked_by={"B": ["A"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)
        lanes.plan.roots.pop(w.ids["B"])

        with pytest.raises(KeyError, match=w.ids["B"]):
            asyncio.run(lanes.supervise(StopSignal()))

    assert (playing.driven, set(stored(w, lanes).values())) == ([], {"pending"})


def test_a_blocker_that_is_no_story_raises_before_any_lane():
    w = a_board(a_milestone("M", {"A": ["a1"], "B": ["b1"]}, blocked_by={"B": ["A"]}))
    with recorded(w, "M") as lanes:
        playing = agents(w, lanes)
        lanes.plan.roots[w.ids["B"]] = RootPlan(kind="tip", branch="m7/elsewhere", blockers=(GHOST,))

        with pytest.raises(KeyError, match=GHOST):
            asyncio.run(lanes.supervise(StopSignal()))

    assert (playing.driven, set(stored(w, lanes).values())) == ([], {"pending"})
```

- [ ] **Step 6: Run the file**

```bash
timeout 100 uv run pytest -q --durations=31 $F
uv run ruff check
```

Expected: `31 passed` in 7 to 10 s; every test under 1 s (slowest about 0.7 s); ruff `All checks passed!`.

- [ ] **Step 7: See each test fail for the right reason**

Flip one expectation at a time, run `timeout 90 uv run pytest -q $F -k <test>`, read the failure, put it back:

| `-k` | Flip | The failure shows |
|---|---|---|
| `test_a_lane_waiting_for_a_slot` | `("stopped", "pending")` to `("done", "done")` | `('stopped', 'pending') == ('done', 'done')`, both rows |
| `test_a_lane_queued_on_a_slot` | `{"Q": "stopped", "q1": "pending"}` to `{"Q": "done", "q1": "done"}` | `'Q': 'stopped'`, six rows |
| `test_a_base_exception_in_one_lane` | `["releasing", "returned", "ended"]` to `["releasing", "ended", "returned"]` | `'returned' != 'ended'`, both rows |
| `test_a_cancelled_supervise` | `((False, False, 1), 0, True)` to `((True, True, 0), 0, True)` | `(False, False, 1) != (True, True, 0)` |
| `test_a_story_starts_when` | `level=1` to `level=0` | `kind='done'` at `level=1` |
| `test_a_chain_finishes` | `playing.driven == ["a1", "b1", "c1"]` to `["a1", "c1", "b1"]` | `'b1' != 'c1'` |
| `test_a_story_behind` | swap `("a1", "done")` and `("c1", "started")` | `('a1', 'done') != ('c1', 'started')` |
| `test_a_story_with_nothing_left` | `slots.acquired == 2` to `== 1` | `assert 2 == 1` |
| `test_a_milestone_with_no_stories` | `([], {}, [], [])` to `([], {"A": "done"}, [], [])` | `{} != {'A': 'done'}` |
| `test_each_story_is_a_node` | `assert holds_work_of(root.branch, ...)` to `assert not ...` | `assert not True` |
| `test_a_failed_blocker` | `(True, False)` to `(True, True)` | `(True, False) == (True, True)`, both rows |
| `test_a_merged_story_runs_after` | `order.index(("b1", "done")) < base` to `> base` | `assert 2 > 6` |
| `test_a_merged_bases_git` | `== expected` to `== {"git"}` | `{'git', 'suite'} == {'git'}`, and with `'agent'` in the other row |
| `test_a_done_merged_storys` | `== order` to `== order[:-1]` | the left side has one more mark, both rows |
| `raises_before_any_lane` | `{"pending"}` to `{"started"}` in both tests | `{'pending'} != {'started'}` |

Then break the code under test, one mutant at a time, run the file, and restore with `git checkout -- unlit`. To keep it
short, set `HANG_GUARD = 3.0` meanwhile and put `30.0` back after the last one. `S` is
`unlit/modules/runs/application/services/supervise_service.py`, `G` is `unlit/modules/runs/adapters/grafo_graph_runner.py`:

| Mutant | Edit | Red tests of this half |
|---|---|---|
| queued lane ignores the stop | `S`: `shared_stop = None if slots is None else stop` to `shared_stop = None` | the eight rows of the two slot tests |
| abort dropped | `S`: delete `stop.abort()` | both base-exception rows, the cancel test |
| threads not waited for | `S`: delete `await _returned(threads)` | both base-exception rows, the cancel test |
| every story takes a slot | `S`: `if takes_a_slot(story, plan) else` to `if True else` | `test_a_story_with_nothing_left_takes_no_slot` |
| base-only takes no slot | `unlit/modules/runs/application/logic/lane_slot.py`: delete ` or builds_a_base_alone(story, plan.roots[story.id])` | `test_a_story_with_nothing_left_takes_no_slot` |
| blockers dropped | `S`: `GraphNode(id=story.id, blockers=blockers,` to `GraphNode(id=story.id, blockers=(),` | ten, the subtask-less, merged and failed-blocker tests among them |
| failure opens the gates | `G`: delete `if self._failed:` and its `return None` | both failed-blocker rows, row `B escalates` |
| base from first tip only | `unlit/modules/runs/application/services/lane_service.py`, in `_build_base`: `tips,` to `tips[:1],` in the `self._bases.build(` call | `test_each_story_is_a_node_...`, `test_a_merged_story_runs_after_...`, the conflict row |
| missing root skipped | `S`: `for story in plan.stories:` to `for story in (each for each in plan.stories if each.id in plan.roots):` | `test_a_story_missing_from_the_plans_roots_...` |
| unknown blocker ignored | `G`: `self._dependents[blocker].append(node.id)` to `self._dependents.setdefault(blocker, []).append(node.id)` | `test_a_blocker_that_is_no_story_...` |

Check after the last one:

```bash
grep -n "^HANG_GUARD" $F
git status --short
```

Expected: `HANG_GUARD = 30.0`; under `unlit/` nothing is modified.

- [ ] **Step 8: Update the five map notes**

In `docs/project/engine-test-map/test_orchestrate.md`:
- line 501 (`test_a_story_behind_a_subtask_less_story_waits_for_the_blocker_beneath:3279`): the empty note becomes
  `the subtask-less story is a closed one: the preflight refuses an open one`;
- line 505 (`test_each_blocker_forwards_its_tip_to_its_dependent:3371`): the empty note becomes
  `read from the repository: each branch holds the work of the tips it is stacked on`;
- line 533 (`test_a_subtask_less_merged_storys_dependent_stays_pending_when_a_blocker_failed:4480`): after
  ``row `a subtask-less merged story` `` add `; the story is opened in the plan, since the preflight refuses an open one`;
- line 923 (`SU::test_a_story_missing_from_the_plans_roots_raises_before_any_lane`): `nothing journalled` becomes
  ``nothing launched and every row still `pending` ``;
- line 924 (`SU::test_a_blocker_that_is_no_story_raises_before_any_lane`): `nothing journalled` becomes
  ``nothing launched and every row still `pending` ``.

- [ ] **Step 9: Check the ids, the leftovers and the stability**

```bash
uv run pytest --collect-only -q $F | grep :: > /tmp/rc69b-after.txt; diff /tmp/rc69b-before.txt /tmp/rc69b-after.txt && echo same
grep -n "Fake\|Gate\|SubtaskDrive\|a_plan\|a_service" $F
for f in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do grep -lw $f tests/modules/runs/application/services/story_rig.py > /dev/null && echo "$f kept"; done
for i in 1 2 3 4 5; do timeout 60 uv run pytest -q $F | tail -1; done
```

Expected: `same`; no `grep` line for the old rig; seven `kept` lines, so no fake, port test or `LEGACY_RUNS` entry is
deleted; five times `31 passed`.

- [ ] **Step 10: Gates**

```bash
rm -rf /tmp/rc69b-run && mkdir /tmp/rc69b-run
df -i /tmp | tail -1
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. The suite takes about five minutes: run it once, in the background if the shell's limit is shorter.

- [ ] **Step 11: Commit**

```bash
git add tests/modules/runs/application/services/test_supervise_service.py docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'MSG'
tests(runs): the rest of supervise_service runs the real code

Every test from test_a_lane_waiting_for_a_slot_when_the_stop_fires_ends_stopped to the end of the file runs
SuperviseService over the wired program, with the helpers the first half left: the cards are on the real board, the run is
held and its plan recorded in the real store, and the real graph, lanes and walker work over real git. The order of the
lanes is read from the store's events, a merged base from its branch, and the threads from the three edges a base reaches.
The file's old rig is gone. No id is dropped. Every fake it used is still named by story_rig.py, so LEGACY_RUNS is
unchanged.

The code wins: the preflight refuses an open story with no subtasks, so the two cases that need one open it in the plan the
real preflight made, and the third keeps it closed; a lane running when the stop fires parks before its next step, where the
fake drive answered done; waves count open stories only. The names the graph forwards tips under were visible in the fake
graph alone and no lane reads them: the stacked branches are asserted instead.

Map: five notes of test_orchestrate.md say what the tests read now.

Time: the file's 31 tests in about 8 s with temporary files in RAM, slowest 0.7 s, over the 150 ms average; none over 1 s.
The time is the walks: each has its worktree, its commits and its git checks.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
MSG
```

If this run's flow gives a `Plan-Hash` trailer for the commit, add it as the last line. Put the times you measured in the
message. Report those times, that the file averages over 150 ms a test, and that no id was dropped. Then remove your own
temporary folder: `rm -rf /tmp/rc69b-run`.
