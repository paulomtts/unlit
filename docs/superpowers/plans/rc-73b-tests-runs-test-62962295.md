# RC.73b tests(runs): test_milestone_run_service.py (the rest) runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or
> superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** every test function of `tests/modules/runs/application/services/test_milestone_run_service.py` from
`test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` to the end of the file runs the real code over
`wired(...)`, every id kept, and the old rig's builders that lose their last user go.

**Architecture:** the second half uses the helpers RC.73a left in the file (`two_stories`, `playing`, `run_milestone`, ...). A
real run is steered by what its agents do: `Steering` hands a test the run's own `StopSignal`, so a play pauses or cancels the
run at a known phase. A resume continues a run that really was interrupted. A held call waits at an edge: `git fetch`, or the
clock's reading made while a board call is under way.

**Tech Stack:** Python 3.13, pytest, `uv`, real `git`, SQLite in the sandbox, `xarch`.

**Spec:** this flow has no spec file. The card (`62962295`, summarized below) is the spec. It binds the milestone's spec and
plan, which are not in this tree: `git show f649c345:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` and
`git show f649c345:docs/superpowers/plans/2026-12-09-real-code-tests.md`.

Every code block below was run in this worktree before the plan was written, then taken out again: the file's 64 tests pass in
about 14 s with temporary files in RAM, six runs in a row, the slowest test about 0.6 s, and in 12 copies at once; every mutant
of the table in Task 1 Step 7 turns its tests red; `ruff` and `xarch check --strict` were green; `uv run pytest -q` answered
16028 passed in 309 s on a busy machine.

---

## The card (the spec of this plan)

Card RC.73b, subtask of story "SG Runs onto real code", milestone M09 Real-code tests. Plan: Story G, Task 73, the second card
of its split.

**Deliverable:** every test function from `test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither` to the end
of the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`. RC.73a took the part above it
(commit `7b7ae7b7` names the same boundary). Any old builder whose last user this card moves is removed. A fake or helper with
no user left is deleted with its port test and its `LEGACY_RUNS` entry. Green on its own.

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

**Out of scope:** the first half of this file; the other Story G batches (`test_milestone_engine_service.py` stays on the old
rig until RC.74 and RC.75); other modules' tests; `tests/fakes/`; `tests/scenario/`, `tests/soak/`, `tests/acceptance/`,
`tests/cli/`; any change of `unlit/`.

## Global Constraints

- Tests run real code and fake only the edges (`FakeClock`, `FakeIdSource`, `FakeSleeper`, `FakePolls`, `FakeGitPort`,
  `FakeCommandRunner`, `FakeProcessLauncher`, `FakeProbeRunner`, `FakeDetacher`, `FakeProcesses`, `Mock(spec=Reexec)`); disk
  and SQLite are real, in the sandbox. No fake of `unlit`'s own code is added.
- A test keeps its path, function name and row ids; an id that goes is in the commit body as `Dropped: <id>: ...`.
- No `#` comments in `tests/` (tool directives stay). Docstrings state the contract only: no history, no implementation.
- `tests/scenario/`, `tests/soak/`, `architecture/unlit/unlit.yaml`, `tests/architecture/test_rules.py` are not edited; no
  guard, gate or existing test is loosened; `guards.dead-code.known` is not extended.
- A row of `docs/project/engine-test-map/` whose note no longer holds is updated in this card.
- No test reads or asserts on the wall clock.
- The repository is public: no private name or personal path in code, tests or docs.
- Where the card and the code disagree, the code wins (said in the commit message).
- A card starts no run, never calls `unlit run` or `unlit resume` against the real board, and pushes nothing.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `pkill`, `killall` or `kill` by pattern; stop a stuck test with `timeout`.
- Run the tests with temporary files in RAM (`export TMPDIR=/dev/shm` or another tmpfs); on disk they take several times as
  long.

## Review Focus

All five are exercised by a test of Task 1:

1. A resume after a pause must go on from the saved phase, not start the subtask again:
   `test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on` reads every launch of the resume, the first
   one the review of `a1`.
2. A board that refuses its lock must cost only warnings, and the comments must arrive later, once each:
   `test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows`.
3. A subtask finished by hand must not block a resume because of its stale checkpoint:
   `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` sees the refusal first, then the resume.
4. A crash must leave the run free to be taken again, with no final row and no comment:
   `test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither`.
5. A cancellation must not release the hold while a board call under it still writes:
   `test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released`, its three rows.

## What the old assertions become

| Old (fake) | New (real) |
|---|---|
| `rig.driver.drives[A1] = requesting("cancel", ...)`, `rig.records.controls` | a play that asks the run's own `StopSignal` (`Steering`), or the real controller asked before the lanes start (`run_asked_at_the_start`) |
| `SubtaskDrive("stopped", before_phase="implement")` | a cancel during `validate_plan`: the walk parks before its next phase, `mark_validated` |
| `SubtaskDrive("stopped", before_phase="review")` | a stop during `implement`: the walk parks before `review` |
| `SubtaskDrive("escalated", "review", "gave up")` | a review that leaves the blocker `b1`; the comment's reason is `b1` |
| `drives[A1] = crashing` | the implementing agent raises `Killed` |
| `rig.board.lock_error = LOCK_BUSY` | the board's lock file is a folder, so each take of the lock is refused with `[Errno 21]` |
| `rig.posts()` | `posted(w)`: the card and text of each comment, in the order the board added them |
| `rig.journal`: `hold`, `controlled`, `closed`, `release` | the store's `run_leases` row: its token and its open control window while each subtask walks, and no row at the end |
| `rig.records.checkpoints = (TURN_A1,)`, `a_recorded_milestone_run()` | a fresh run that a pause or an escalation really interrupted |
| `STALE_A1` | the saved checkpoints rewritten under another digest; the resume is refused until `a1` is done |
| `finish_on_board(rig, ...)` | the walks themselves mark their cards; by hand it is `unlit update --status done` |
| `ensure_worktree` entries | the commit of the merged base is the same after the resume |
| `rig.steps.verdict = RED` | the suite's second run fails |
| `setattr(rig.steps, "refresh_repository", held)` | `w.fakes.git.run` waits at `fetch` (an `origin` remote is added) |
| `setattr` on the board, the outbox and the steps | `w.fakes.clock.now` waits at the reading made inside the board call: after the leftover comment is on `M`, while the re-roll holds the board's lock, or after the run-end comment is on `M` |

Where the real code differs from the fakes, the code wins:
- while the board refuses its lock, the walks' own status writes warn too, so the test reads the four `board comment`
  warnings out of the report's warnings and compares the rest of the report whole;
- a pause during the review lets the subtask end `done`, so the `paused` row of the story run pauses during `implement`;
- the resume that finishes both stories resolves the merge of `B`, so its last launch is `("B", "resolve")`.

`Steered` is the real `SuperviseService` with the run's stop noted; it replaces nothing. A control asked through the real
controller inside a drive is applied by a watcher that looks once a second, so a test that needs a known phase asks the stop
itself.

No id is dropped, and no fake loses its last user: `test_milestone_engine_service.py` still runs on the old rig.

## File structure

| File | Change |
|---|---|
| `tests/modules/runs/application/services/test_milestone_run_service.py` | the second half over `wired`; the old rig's imports, constants and helpers go |
| `tests/modules/runs/application/services/story_rig.py` | loses `Rig.milestone_runs`, `Rig.run_milestone`, `Rig.resume_milestone`, `started_run`, `RECORDS` |
| `tests/modules/runs/application/services/board_seeds.py` | loses `branch_of` |
| `docs/project/engine-test-map/test_orchestrate.md` | six notes say what the tests assert now |

---

### Task 1: the second half runs the real code

**Files:**
- Modify and test: `tests/modules/runs/application/services/test_milestone_run_service.py`

**Interfaces:**
- Consumes (in the file since RC.73a): `a_board(*stories) -> Wired`, `a_story(title, *subtasks, blocked_by, done)`,
  `two_stories()`, `two_stories_and_their_dependent()`, `branch(w, title)`, `base(w, title)`, `finished(w, *subtasks)`,
  `playing(w, plays, calls)`, `verifying(w, *answers)`, `run_of_m(w)`, `run_id(w)`, `run_asked_at_the_start(w, *commands)`,
  `stored(w, run=None)`, `written(w, *kinds)`, `run_rows(w)`, `launched(w)`, `driven(w)`, `suites(w)`,
  `merged_into_the_integration(w)`, `integrated(w, resolved=...)`, `the_base_of_c(w)`, `BLOCKED`, `BLOCKED_DETAIL`,
  `GREEN_SUITE`, `RED_SUITE`, `INTEGRATED_WORKTREE`, `HANG_GUARD`; from `wired.py`: `Wired.milestone_runs(supervisors)`,
  `Wired.engine(supervisors)`, `Wired.lanes(run, poster)`, `TASK_PHASES`, `TEMPLATE`.
- Produces: nothing another file uses.

- [ ] **Step 1: Record the ids**

```bash
export TMPDIR=/dev/shm
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py | grep :: | sort > /dev/shm/before.txt
wc -l < /dev/shm/before.txt
```

Expected: `64`.

- [ ] **Step 2: Take out the old half and its helpers**

In `tests/modules/runs/application/services/test_milestone_run_service.py`:

1. Delete everything from `def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():` to the end of the
   file.
2. Replace everything above the line `HANG_GUARD = 30.0` (imports, the constants `C` to `STALE_A1`, and the helpers
   `requesting`, `a_based_rig`, `base_of_c`, `refused`, `finish_on_board`, `driven_on`, `run_ends`) with:

```python
import asyncio
import contextlib
import fcntl
import json
import shlex
import threading
from collections.abc import Callable, Mapping, Sequence
from functools import partial
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, NOW, REPO
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Answers, Garbles, Passes, Play, ScriptedAgent
from tests.modules.runs.application.wired import SPREAD_UUIDS, TASK_PHASES, TEMPLATE, CardSeed, Wired, git, wired
from tests.modules.runs.graph_works import Killed
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated, compose_run_end
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.graph_runner import GraphRunner
from unlit.modules.runs.application.services.lane_service import LaneService
from unlit.modules.runs.application.services.milestone_engine_service import SuperviseFactory
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.story_run_service import StoryRunService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import CheckpointMismatchError, WorkflowStepError
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import CheckConfig, Run
from unlit.modules.runs.domain.supervisor_plan import SupervisorPlan

PREFIX = "m3"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
EARLIER_RUN = "20251231T235900Z-0000beef"
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: `36 passed`. (`ruff` reports the imports the next steps use; it is run once the file is whole.)

- [ ] **Step 3: Add the helpers**

1. Directly above `def a_story(`, add:

```python
class Steering:
    """The stops of the runs of `w` whose supervisor is built by `supervisors`: each is the very signal a pause or a
    cancel of that run is requested on."""

    def __init__(self, w: Wired) -> None:
        self.w = w
        self.stops: list[StopSignal] = []

    @property
    def stop(self) -> StopSignal:
        """The stop of the run whose lanes started last."""
        return self.stops[-1]

    def supervisors(self, run: Run, poster: RunCommentService) -> SuperviseService:
        return Steered(self.w.app.ports.runs.graph, self.w.lanes(run, poster), self.stops)


class Steered(SuperviseService):
    """A supervisor that adds the stop it is given to `stops` before any lane starts."""

    def __init__(self, graph: GraphRunner, lane: LaneService, stops: list[StopSignal]) -> None:
        super().__init__(graph, lane)
        self.stops = stops

    async def supervise(self, plan: SupervisorPlan, *, stop: StopSignal, **given: Any) -> list[LaneOutcome]:
        self.stops.append(stop)
        return await super().supervise(plan, stop=stop, **given)


class Parking:
    """An agent registered with a stop: `paused` is set once the stop fires."""

    def __init__(self) -> None:
        self.paused = threading.Event()

    def pause(self) -> None:
        self.paused.set()
```

2. Replace `run_milestone` with:

```python
def run_milestone(w: Wired, supervisors: SuperviseFactory | None = None, **overrides: Any) -> dict[str, Any]:
    """The report of a fresh run of `M`, its arguments updated with `overrides`."""
    return w.milestone_runs(supervisors).run(**{**run_of_m(w), **overrides})
```

3. Replace `ended` with:

```python
def ended(w: Wired, report: dict[str, Any], total: int, token: str | None = None) -> str:
    """The run-end comment of the run of `M` that answered `report`, `total` subtasks planned, under the lease `token`,
    the only one a run took when none is given."""
    if token is None:
        [token] = tokens(w)
    return compose_run_end(
        run_id=run_id(w), milestone_id=w.ids["M"], token=token, payload={**report, "total": total},
        branch_prefix=PREFIX, base_branch="main",
    ).body
```

4. Directly above `def data_files()`, add:

```python
def resume_milestone(
    w: Wired, supervisors: SuperviseFactory | None = None, *, run: str | None = None, **overrides: Any,
) -> dict[str, Any]:
    """The report of the resume of the run `run`, the run of `M` at `NOW` when none is given, with the suite `true` and
    `overrides`."""
    given = {"root": REPO, "commands": ["true"], "resume_run_id": run_id(w) if run is None else run, **overrides}
    return w.milestone_runs(supervisors).run(None, **given)


def run_story(w: Wired, title: str, supervisors: SuperviseFactory) -> dict[str, Any]:
    """The report of a fresh run of the story `title`, with the arguments of `run_of_m`."""
    given = {key: value for key, value in run_of_m(w).items() if key != "milestone"}
    return asyncio.run(StoryRunService(w.preflights(), w.engine(supervisors)).run(w.ids[title], **given))


def paused_during(w: Wired, title: str, phase: str) -> None:
    """A fresh run of `M` that a pause stopped while the agent of `phase` worked for the subtask `title`."""
    steer = Steering(w)
    playing(w, calls={(title, phase): lambda: steer.stop.request("pause")})
    assert run_milestone(w, steer.supervisors)["paused"] is True


def finished_by_hand(w: Wired, *titles: str) -> None:
    """Each of `titles` set `done` on the board, as a person does."""
    with contextlib.chdir(REPO):
        for title in titles:
            result = CliRunner().invoke(w.app.cli, ["update", w.ids[title], "--status", "done"], obj=w.app)
            assert result.exit_code == 0, result.output


def saved_under_another_digest(w: Wired, title: str) -> None:
    """Every checkpoint of the subtask `title` rewritten as saved under a digest no workflow has."""
    with w.app.run_store.connect() as connection:
        connection.execute("UPDATE checkpoints SET digest = 'task-digest-0' WHERE card_id = ?", (w.ids[title],))
        connection.commit()


def board_lock() -> Path:
    [lock] = DATA.rglob("*.board.lock")
    return lock


def board_lock_refused(w: Wired) -> None:
    """The board's lock file replaced by a folder, so every take of the board's write lock is refused."""
    with w.app.ports.runs.board.write_lock(REPO):
        pass
    lock = board_lock()
    lock.unlink()
    lock.mkdir()


def board_is_locked() -> bool:
    """Whether someone holds the board's write lock."""
    for lock in DATA.rglob("*.board.lock"):
        with lock.open() as file:
            try:
                fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                return True
    return False


def refused(key: str, card: str) -> str:
    """The warning of the first post of the comment `key` on `card` that `board_lock_refused` refused."""
    return (
        f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: [Errno 21] Is a directory:"
        f" '{board_lock()}'"
    )


def a_leftover_comment(w: Wired) -> None:
    """A comment of an earlier run, queued on `M` and never posted."""
    records = w.app.ports.runs.records
    with records.hold(EARLIER_RUN, ()):
        w.app.ports.runs.outbox.enqueue_comment(
            run_id=EARLIER_RUN, card_id=w.ids["M"], key="k1", body="leftover", now=NOW,
        )


def tokens(w: Wired) -> list[str]:
    """The token of each lease a run took, oldest first."""
    return [row["token"] for row in written(w, "lease_acquired")]


def lease_rows(w: Wired) -> list[tuple]:
    """Each lease the store holds now: its run, its token and whether it takes control requests."""
    with w.app.run_store.connect() as connection:
        return [tuple(row) for row in connection.execute("SELECT run_id, token, accepting FROM run_leases").fetchall()]


def posted(w: Wired) -> list[tuple[str, str]]:
    """The card and the text of each comment `unlit` put on the board, in the order the board added them."""
    board = w.app.ports.runs.board
    added = [
        (UUID(found.id), card, found.body)
        for card in w.ids.values() for found in board.comment_list(card, repo_dir=REPO) if found.author == "unlit"
    ]
    return [(card, body) for _, card, body in sorted(added)]


def phases(w: Wired) -> list[tuple[str, str]]:
    """The subtask and the phase of each launch for one, in order."""
    titles = {card: title for title, card in w.ids.items()}
    agent = w.fakes.launcher.agent
    assert agent is not None
    walked = [(launch.brief.parent.parent.name, launch.phase) for launch in agent.launches]
    return [(titles[card], phase) for card, phase in walked if card in titles]


def relaunch(w: Wired) -> str:
    return f"unlit run --milestone {w.ids['M']} --branch-prefix {PREFIX} --base-branch main"
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py`
Expected: `36 passed`.

- [ ] **Step 4: The crash, the cancels, the board that refuses, the token, the slots and the parked lane**

Append to the file:

```python
def test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither():
    w = two_stories()
    steer = Steering(w)

    def crashing() -> None:
        steer.stop.request("pause")
        raise Killed()

    playing(w, calls={("a1", "implement"): crashing})

    with pytest.raises(Killed):
        run_milestone(w, steer.supervisors)

    assert (run_rows(w), stored(w).status, w.posts()["M"], w.app.ports.runs.records.live_lease(run_id(w))) == (
        ["started"], "started", [], None,
    )
    assert (steer.stop.requested, launched(w), merged_into_the_integration(w)) == ("pause", ["a1"], [])


def a_parked_story() -> tuple[Wired, Steering]:
    """One story whose first subtask a cancel parks before `mark_validated`."""
    w = a_board(a_story("A", "a1", "a2"))
    return w, a_cancel_during_the_plan_check(w)


def a_parked_lane_and_a_waiting_one() -> tuple[Wired, Steering]:
    """Two stories, the first subtask of the first parked before `mark_validated` by a cancel."""
    w = two_stories()
    return w, a_cancel_during_the_plan_check(w)


def a_cancel_during_the_plan_check(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("a1", "validate_plan"): lambda: steer.stop.request("cancel")})
    return steer


def a_parked_lane_beside_an_escalated_one() -> tuple[Wired, Steering]:
    """Two stories side by side: the review of `a1` leaves a blocker while a cancel is asked, and `b1`, its implementer
    still running then, is parked before `review`."""
    w = two_stories()
    steer = Steering(w)
    b1_works, canceled = threading.Event(), threading.Event()

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)
        steer.stop.request("cancel")
        canceled.set()

    def implement() -> None:
        b1_works.set()
        assert canceled.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review, ("b1", "implement"): implement})
    return w, steer


def canceled_on(title: str, before_phase: str | None) -> Callable[[Wired], Comment]:
    return lambda w: compose_canceled(
        run_id=run_id(w), card_id=w.ids[title], before_phase=before_phase, branch=branch(w, title), relaunch=relaunch(w),
    )


def escalated_on(title: str) -> Callable[[Wired], Comment]:
    return lambda w: compose_escalated(
        run_id=run_id(w), card_id=w.ids[title], token=tokens(w)[-1], failed_phase="review", detail=BLOCKED_DETAIL,
        reason="b1",
    )


@pytest.mark.parametrize("given, bound, total, comments", [
    pytest.param(a_parked_story, 1, 2, [canceled_on("a1", "mark_validated")], id="parked"),
    pytest.param(a_parked_lane_beside_an_escalated_one, 2, 3, [escalated_on("a1"), canceled_on("b1", "review")],
                 id="beside-an-escalated-lane"),
    pytest.param(a_parked_lane_and_a_waiting_one, 1, 3, [canceled_on("a1", "mark_validated"), canceled_on("b1", None)],
                 id="waiting-for-a-slot"),
])
def test_a_cancel_comments_each_parked_subtask_and_the_milestone(given, bound, total, comments):
    w, steer = given()

    report = run_milestone(w, steer.supervisors, max_concurrent=bound)

    assert (report["canceled"], stored(w).status) == (True, "canceled")
    assert posted(w) == [
        *((comment.card_id, comment.body) for comment in (compose(w) for compose in comments)),
        (w.ids["M"], ended(w, report, total=total)),
    ]


def test_a_cancel_whose_comments_the_board_refuses_is_still_canceled_with_warnings():
    w = a_board(a_story("A", "a1", "a2"))
    steer = Steering(w)

    def cancel_with_the_board_refused() -> None:
        board_lock_refused(w)
        steer.stop.request("cancel")

    playing(w, calls={("a1", "validate_plan"): cancel_with_the_board_refused})

    report = run_milestone(w, steer.supervisors)

    assert (report["canceled"], stored(w).status, posted(w), report["warnings"]) == (True, "canceled", [], [
        refused(canceled_on("a1", "mark_validated")(w).key, w.ids["a1"]),
        refused(f"{run_id(w)}/{w.ids['M']}/run-end:{tokens(w)[-1]}", w.ids["M"]),
    ])


def test_a_board_that_is_down_changes_only_warnings_and_a_relaunch_posts_the_rows():
    w = two_stories()
    board_lock_refused(w)
    first = run_milestone(w)
    while_down = posted(w)
    board_lock().rmdir()
    w.fakes.clock.advance(60)

    again = run_milestone(w)

    order = [w.ids[title] for title in ("a1", "a2", "b1", "M")]
    assert {**first, "warnings": []} == {
        "done": True, "run_id": run_id(w), "levels": [{"level": 0, "stories": [w.ids["A"], w.ids["B"]]}],
        "completed": order[:3],
        "tips": [{"story": w.ids["A"], "tip": branch(w, "a2")}, {"story": w.ids["B"], "tip": branch(w, "b1")}],
        "warnings": [], "integrated": integrated(w, resolved=["B"]),
    }
    assert [warning for warning in first["warnings"] if warning.startswith("board comment")] == [
        refused(f"{run_id(w)}/{card}/{event}", card)
        for card, event in zip(order, ["done", "done", "done", f"run-end:{tokens(w)[0]}"], strict=True)
    ]
    assert (while_down, again["done"], again["warnings"]) == ([], True, [])
    assert [card for card, _body in posted(w)] == [*order, *order]


def test_the_engine_runs_under_the_recorded_stages_token():
    w = two_stories()
    posters: list[tuple[str, str, str]] = []
    leases: list[tuple] = []

    def supervisors(run: Run, poster: RunCommentService) -> SuperviseService:
        posters.append((run.id, poster.run_id, poster.token))
        return w.supervisors(run, poster)

    playing(w, calls={(title, "explore"): lambda: leases.extend(lease_rows(w)) for title in ("a1", "a2", "b1")})

    report = run_milestone(w, supervisors)

    [token] = tokens(w)
    assert (posters, leases, lease_rows(w), report["run_id"]) == (
        [(run_id(w), run_id(w), token)], [(run_id(w), token, 1)] * 3, [], run_id(w),
    )
    assert w.posts()["M"] == [ended(w, report, total=3)]


def test_the_lanes_share_the_callers_slots():
    w = two_stories()
    seen: list[bool] = []
    slots = asyncio.Semaphore(1)
    playing(w, calls={(title, "explore"): lambda: seen.append(slots.locked()) for title in ("a1", "a2", "b1")})

    report = asyncio.run(w.milestone_runs().run_async(**run_of_m(w), max_concurrent=3, slots=slots))

    assert (report["done"], seen, stored(w).config.max_concurrent_stories, slots.locked()) == (
        True, [True, True, True], 3, False,
    )


def test_a_lane_escalation_comments_its_subtask_and_the_run_end_names_the_parked():
    w = two_stories()
    steer = Steering(w)
    b1_works, parking = threading.Event(), Parking()

    def review() -> None:
        assert b1_works.wait(HANG_GUARD)

    def implement() -> None:
        steer.stop.register(parking)
        b1_works.set()
        assert parking.paused.wait(HANG_GUARD)

    playing(w, {"review": [BLOCKED]}, {("a1", "review"): review, ("b1", "implement"): implement})

    report = run_milestone(w, steer.supervisors, max_concurrent=2)

    end = ended(w, report, total=3)
    escalation = escalated_on("a1")(w)
    assert (report["escalated"], report["stopped"], posted(w)) == (
        True, [{"story": w.ids["B"], "subtask": w.ids["b1"], "before_phase": "review"}],
        [(escalation.card_id, escalation.body), (w.ids["M"], end)],
    )
    assert f"parked: [[{w.ids['b1']}]]" in end.splitlines()
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "crash or cancel_comments or refuses or board_that_is_down or stages_token or callers_slots or names_the_parked"`
Expected: `9 passed`.

- [ ] **Step 5: The resumes**

Append to the file:

```python
def test_a_resume_reuses_the_recorded_settings_and_hands_each_open_checkpoint_on():
    w = two_stories()
    paused_during(w, "a1", "implement")
    playing(w)

    report = resume_milestone(w, base_branch="trunk", branch_prefix="other", max_concurrent=0)

    recorded = stored(w)
    assert (recorded.base_branch, recorded.branch_prefix, recorded.config.max_concurrent_stories) == ("main", PREFIX, 1)
    assert (phases(w), report["resumed"], report["done"]) == (
        [("a1", "review"), *((title, phase) for title in ("a2", "b1") for phase in TASK_PHASES), ("B", "resolve")],
        True, True,
    )


def test_a_resume_hands_its_launcher_and_warning_to_the_preflight():
    w = two_stories()
    paused_during(w, "a1", "implement")
    before = stored(w).config

    resume_milestone(w, launcher="bwrap", isolation_warning="bwrap is old")

    after = stored(w).config
    assert [(config.launcher, config.isolation_warning) for config in (before, after)] == [
        ("direct", None), ("bwrap", "bwrap is old"),
    ]


def test_a_resume_reuses_the_interrupted_runs_merged_base():
    w = two_stories_and_their_dependent()
    playing(w, {"review": [Passes(), Passes(), Passes(), BLOCKED]})
    first = run_milestone(w)
    tip = git(REPO, "rev-parse", base(w, "C"))
    playing(w)

    again = resume_milestone(w)

    assert (first["escalated"], first["bases"]) == (True, [the_base_of_c(w)])
    assert (again["done"], again["resumed"], again["completed"], driven(w), again["bases"]) == (
        True, True, [w.ids["c1"]], [("c1", base(w, "C"))], [the_base_of_c(w)],
    )
    assert git(REPO, "rev-parse", base(w, "C")) == tip


def test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven():
    w = a_board(a_story("A", "a1", "a2"))
    paused_during(w, "a1", "implement")
    saved_under_another_digest(w, "a1")
    playing(w)
    with pytest.raises(CheckpointMismatchError):
        resume_milestone(w)
    finished_by_hand(w, "a1")

    report = resume_milestone(w)

    assert (report["done"], report["resumed"], launched(w), report["completed"]) == (
        True, True, ["a2"], [w.ids["a2"]],
    )


def test_a_resume_after_an_integrate_escalation_retries_integrate():
    w = a_board(a_story("A", "a1"))
    verifying(w, GREEN_SUITE, RED_SUITE, GREEN_SUITE)
    first = run_milestone(w)

    again = resume_milestone(w)

    assert (first["phase"], again["done"], again["resumed"], again["completed"], again["run_id"]) == (
        "integrate", True, True, [], first["run_id"],
    )
    assert (phases(w).count(("a1", "implement")), suites(w), run_rows(w)) == (
        1, [str(worktree_for(REPO, branch(w, "a1"))), *[str(INTEGRATED_WORKTREE)] * 2],
        ["started", "escalated", "started", "done"],
    )


def escalated_again(w: Wired) -> Steering:
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def paused_after_the_base(w: Wired) -> Steering:
    steer = Steering(w)
    playing(w, calls={("c1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, shape", [
    pytest.param(escalated_again, {"escalated": True, "detail": BLOCKED_DETAIL}, id="escalated"),
    pytest.param(paused_after_the_base, {"paused": True}, id="paused"),
])
def test_every_resumed_report_says_resumed(arrange, shape):
    w = two_stories_and_their_dependent()
    paused_during(w, "c1", "validate_spec")
    steer = arrange(w)

    report = resume_milestone(w, steer.supervisors)

    assert ({key: report[key] for key in shape}, report["resumed"], report["run_id"], report["bases"]) == (
        shape, True, run_id(w), [the_base_of_c(w)],
    )
    assert list(report)[-2:] == ["resumed", "bases"]


def test_resuming_a_run_recorded_before_milestone_id_stamps_it():
    w = two_stories()
    paused_during(w, "a1", "implement")
    records = w.app.ports.runs.records
    with records.hold(run_id(w), ()):
        records.record_run(stored(w).model_copy(update={"milestone_id": None}))
    before = stored(w).milestone_id
    earlier = len(written(w, "run_upsert"))

    resume_milestone(w)

    assert (before, [row["milestone_id"] for row in written(w, "run_upsert")[earlier:]]) == (None, [w.ids["M"]] * 2)


def test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end():
    w = two_stories()
    first = run_asked_at_the_start(w, "pause")

    again = resume_milestone(w)

    assert (first["paused"], again["done"], len(set(tokens(w)))) == (True, True, 2)
    assert w.posts()["M"] == [
        ended(w, report, total=3, token=token) for report, token in zip((first, again), tokens(w), strict=True)
    ]


def blocked_at_the_review(w: Wired) -> Steering:
    """The review of `a1` leaves a blocker."""
    playing(w, {"review": [BLOCKED]})
    return Steering(w)


def paused_in_the_implementation(w: Wired) -> Steering:
    """A pause parks `a1` once its implementer ends."""
    steer = Steering(w)
    playing(w, calls={("a1", "implement"): lambda: steer.stop.request("pause")})
    return steer


@pytest.mark.parametrize("arrange, status, by_hand, walked", [
    pytest.param(blocked_at_the_review, "escalated", (), ["a1", "a2"], id="escalated"),
    pytest.param(paused_in_the_implementation, "stopped", (), ["a1", "a2"], id="paused"),
    pytest.param(blocked_at_the_review, "escalated", ("a1", "a2"), [], id="finished-by-hand"),
])
def test_resuming_a_story_run_finishes_only_that_story(arrange, status, by_hand, walked):
    w = two_stories()
    story = run_story(w, "A", arrange(w).supervisors)["run_id"]
    interrupted = stored(w, story).status
    finished_by_hand(w, *by_hand)
    playing(w)

    report = resume_milestone(w, run=story)

    assert (interrupted, report["done"], report["resumed"], report["run_id"], launched(w), report["completed"]) == (
        status, True, True, story, walked, [w.ids[title] for title in walked],
    )
    assert ("integrated" in report, merged_into_the_integration(w), stored(w, story).status) == (False, [], "done")
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "resum or finished_by_hand"`
Expected: `12 passed`.

- [ ] **Step 6: The held calls**

Append to the file:

```python
class Held:
    """Holds a call: the first one `when` answers true for sets `entered`, then waits for `go` and adds to `released`
    whether `go` came within `HANG_GUARD`; every other call goes straight on."""

    def __init__(self, when: Callable[..., bool]) -> None:
        self.when = when
        self.entered, self.go = threading.Event(), threading.Event()
        self.released: list[bool] = []

    def before(self, real: Callable[..., Any]) -> Callable[..., Any]:
        def held(*args: Any, **kwargs: Any) -> Any:
            if not self.entered.is_set() and self.when(*args):
                self.entered.set()
                self.released.append(self.go.wait(HANG_GUARD))
            return real(*args, **kwargs)

        return held


def a_board_held_in(where: str, monkeypatch: pytest.MonkeyPatch) -> tuple[Wired, Held]:
    """A board of `M` whose run is held in `where`: at `git fetch origin`, or at the reading of the clock made while the
    board call `where` names is under way."""
    if where == "the re-roll":
        w = a_board(a_story("A", "a1", "a2", done=["a1", "a2"]))
        finished(w, "a2")
    else:
        w = a_board(a_story("A", "a1"))
    if where == "the fetch":
        git(REPO, "remote", "add", "origin", str(TEMPLATE))
        held = Held(lambda argv, *_: "fetch" in argv)
        monkeypatch.setattr(w.fakes.git, "run", held.before(w.fakes.git.run))
        return w, held
    if where == "the start flush":
        a_leftover_comment(w)
    reached = {
        "the start flush": lambda: bool(w.posts()["M"]),
        "the re-roll": board_is_locked,
        "the run-end comment": lambda: bool(w.posts()["M"]),
    }[where]
    held = Held(reached)
    monkeypatch.setattr(w.fakes.clock, "now", held.before(w.fakes.clock.now))
    return w, held


@pytest.mark.parametrize("where", ["the fetch", "the start flush", "the re-roll", "the run-end comment"])
def test_the_loop_keeps_turning_while_a_milestones_board_or_git_call_blocks(where, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def beside_a_sibling() -> dict[str, Any]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        held.go.set()
        return await task

    report = asyncio.run(beside_a_sibling())

    assert (report["done"], held.released) == (True, [True])


@pytest.mark.parametrize("where, rows", [
    pytest.param("the start flush", ["started"], id="the start flush"),
    pytest.param("the re-roll", ["started"], id="the re-roll"),
    pytest.param("the run-end comment", ["started", "done"], id="the run-end comment"),
])
def test_a_cancel_during_a_call_under_the_hold_waits_for_it_before_the_hold_is_released(where, rows, monkeypatch):
    w, held = a_board_held_in(where, monkeypatch)

    async def cancelled() -> tuple[bool, int]:
        task = asyncio.create_task(w.milestone_runs().run_async(**run_of_m(w)))
        assert await asyncio.to_thread(held.entered.wait, HANG_GUARD)
        task.cancel()
        for _ in range(100):
            await asyncio.sleep(0)
        waiting = (task.done(), len(lease_rows(w)))
        held.go.set()
        with pytest.raises(asyncio.CancelledError):
            await task
        return waiting

    waiting = asyncio.run(cancelled())

    assert (waiting, held.released, lease_rows(w), run_rows(w)) == ((False, 1), [True], [], rows)
```

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_milestone_run_service.py -k "call_blocks or under_the_hold"`
Expected: `7 passed`.

- [ ] **Step 7: See the tests fail for the right reason**

The tests describe code that exists, so their RED is a mutant of that code. Put the guard at 3 s while the mutants run, or
each held test waits 30 s. Then, for each row: make the edit, run the file, read the failures, and undo the edit with
`git checkout -q unlit`.

```bash
sed -i 's/^HANG_GUARD = 30.0/HANG_GUARD = 3.0/' tests/modules/runs/application/services/test_milestone_run_service.py
```

`E` is `unlit/modules/runs/application/services/milestone_engine_service.py`, `P` `milestone_preflight_service.py`, `R`
`milestone_run_service.py`, `L` `lane_service.py`, `O` `comment_outbox_service.py`, all in that folder.

| Mutant | Tests that must fail |
|---|---|
| `E`: `warnings = self._comments.flush(pre.root, card_ids=cards)` (no `_to_completion`) | `the start flush` of both held tests |
| `E`: `warnings.extend(self._upkeep.reroll_stale_stories(pre.plan.stories, pre.root))` | `the re-roll` of both held tests |
| `R`: `pre = preflight()` in place of `await asyncio.to_thread(preflight)` | `the fetch` |
| `E`: `while False:` in place of `while not future.done():` | the three rows of the cancelled call |
| `R`: `slots=None` in the call of `self._engine.run` | `..._share_the_callers_slots` |
| `E`: `self._posters(pre.run_id, "other")` | `..._recorded_stages_token`, `[beside-an-escalated-lane]`, `..._names_the_parked` |
| `E`: `pass` in place of the line with `_comment_cancels` in `run` | the three rows of `test_a_cancel_comments_...`, `..._the_board_refuses_...` |
| `O`: `except ZeroDivisionError as error:` in `flush` | `..._the_board_refuses_...`, `test_a_board_that_is_down_...` |
| `L`: `checkpoint = None` in `_run_subtask` | `..._hands_each_open_checkpoint_on`, `test_resuming_a_story_run_...` rows `escalated` and `paused` |
| `P`: `pass` in place of `base_branch = resumed.base_branch` | nine resumes, `..._hands_each_open_checkpoint_on` among them |
| `P`: `"milestone_id": resumed.milestone_id,` in the resume's update | `..._stamps_it` |
| `P`: `if False:` in place of `if launcher is not None:` | `..._hands_its_launcher_and_warning_to_the_preflight` |
| `E`: `resumed=False` in `_report` | every resume that reads `resumed` |
| `E`: `return resumed` in `_report` (no `with_bases`) | `..._merged_base`, both rows of `test_every_resumed_report_says_resumed` |
| `E`: `if False:` in place of `if pre.run_record.config.story_id is not None:` | the three rows of `test_resuming_a_story_run_...` |
| `E`: `"status": "done"` in place of `"status": "stopped"` | the resumes of a paused run |

Two tests have no mutant above; flip their expectation instead, read the real outcome, and put it back:
- `test_a_lane_crash_...`: expect `["started", "stopped"]` in place of `["started"]`; the failure shows `['started']`.
- `test_a_resume_after_an_integrate_escalation_...`: expect `2` in place of `1`; the failure shows one implementing launch.

```bash
sed -i 's/^HANG_GUARD = 3.0/HANG_GUARD = 30.0/' tests/modules/runs/application/services/test_milestone_run_service.py
git status --short unlit
grep -n "^HANG_GUARD" tests/modules/runs/application/services/test_milestone_run_service.py
```

Expected: no line from `git status`; `HANG_GUARD = 30.0`.

- [ ] **Step 8: Check the ids, the times and the old names**

```bash
uv run pytest --collect-only -q tests/modules/runs/application/services/test_milestone_run_service.py | grep :: | sort > /dev/shm/after.txt
diff /dev/shm/before.txt /dev/shm/after.txt && echo same ids
timeout 300 uv run pytest -q --durations=10 tests/modules/runs/application/services/test_milestone_run_service.py
grep -nE "story_rig|board_seeds|\brig\b|Fake(Run|Subtask|Workflow|Graph|Outbox)" tests/modules/runs/application/services/test_milestone_run_service.py
uv run ruff check
```

Expected: `same ids`; `64 passed`, no test over 1 s; the `grep` prints nothing; `All checks passed!`.

- [ ] **Step 9: Commit**

```bash
git add tests/modules/runs/application/services/test_milestone_run_service.py
git commit -F - <<'MESSAGE'
tests(runs): the rest of milestone_run_service runs the real code

Every test from test_a_lane_crash_after_a_pause_propagates_releases_and_records_neither to the end of the file runs
MilestoneRunService over the wired program. A pause or a cancel is asked of the run's own stop by the agent of a known phase; a
resume continues a run that a pause or an escalation really interrupted; a board that refuses is a lock file that is a folder;
a call that blocks waits at git fetch or at the clock's reading inside the board call. No id is dropped.

The code wins: a walk stopped during validate_plan parks before mark_validated; while the board refuses its lock the walks'
status writes warn too, beside the four comments; a pause during the review lets the subtask end, so the paused story run is
paused during implement; the resume that finishes both stories resolves the second merge.

Time: the file's 64 tests in about 14 s with temporary files in RAM, none over 1 s (slowest about 0.6 s, two runs of two
stories). They average about 0.2 s: each is one or two whole milestone runs over real git.
MESSAGE
```

Write the times Step 8 gave when they differ.

---

### Task 2: the old rig loses what only this file used, and the map says what is asserted now

**Files:**
- Modify: `tests/modules/runs/application/services/story_rig.py`
- Modify: `tests/modules/runs/application/services/board_seeds.py`
- Modify: `docs/project/engine-test-map/test_orchestrate.md`

**Interfaces:**
- Consumes: Task 1, which left these names with no user.
- Produces: nothing.

- [ ] **Step 1: See that nothing names them**

```bash
grep -rnE "story_rig import|board_seeds import" tests --include=*.py
grep -rnwE "started_run|RECORDS|resume_milestone|run_milestone" tests/modules/runs --include=*.py | grep -v test_milestone_run_service.py
grep -rnw "branch_of" tests/modules/runs --include=*.py | grep board_seeds
```

Expected: `story_rig` is imported by `test_milestone_engine_service.py` alone; `started_run` and `RECORDS` appear only where
`story_rig.py` defines them, and so do `Rig.run_milestone` and `Rig.resume_milestone` (the `run_milestone` of
`test_detach_run_service.py` is its own); `branch_of` of `board_seeds.py` appears only where it is defined.

- [ ] **Step 2: Delete them**

Apply this diff:

```diff
diff --git a/tests/modules/runs/application/services/board_seeds.py b/tests/modules/runs/application/services/board_seeds.py
index dd8beda0..4c69501c 100644
--- a/tests/modules/runs/application/services/board_seeds.py
+++ b/tests/modules/runs/application/services/board_seeds.py
@@ -3,8 +3,6 @@ from collections.abc import Sequence
 from tests.fakes.fake_board_port import FakeBoardPort
 from tests.modules.runs.builders import a_plan_id
 from unlit.modules.runs.application.logic.card_status import is_finished
-from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
-from unlit.modules.runs.domain.census import SubtaskPlan
 
 PREFIX = "m3"
 MILESTONE = a_plan_id(900)
@@ -37,11 +35,6 @@ def seed_story(
     return story, chain
 
 
-def branch_of(board: FakeBoardPort, card_id: str) -> str:
-    card = board.cards[card_id]
-    return subtask_branch(PREFIX, SubtaskPlan(card.id, card.title, card.status))
-
-
 def shape_refusal(milestone: str, title: str, *problems: str) -> str:
     return (
         f'card shape: milestone "{title}" ({milestone}) has {len(problems)} problem(s) — '
diff --git a/tests/modules/runs/application/services/story_rig.py b/tests/modules/runs/application/services/story_rig.py
index 55b3d507..755a74c1 100644
--- a/tests/modules/runs/application/services/story_rig.py
+++ b/tests/modules/runs/application/services/story_rig.py
@@ -29,7 +29,6 @@ from unlit.modules.runs.application.services.lane_service import LaneService
 from unlit.modules.runs.application.services.milestone_engine_service import MilestoneEngineService
 from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
 from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
-from unlit.modules.runs.application.services.milestone_run_service import MilestoneRunService
 from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
 from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
 from unlit.modules.runs.application.services.run_comment_service import RunCommentService
@@ -71,7 +70,6 @@ MILESTONE_CLEAN = {
     "warnings": [],
     "integrated": INTEGRATED,
 }
-RECORDS = frozenset({"hold", "record_run", "record_story", "record_subtask", "supervisors", "controlled", "closed", "release"})
 
 WorkflowDigests = Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]]
 EDITS: dict[str, object] = {"remove": ["validate_plan"]}
@@ -195,18 +193,6 @@ class Rig:
         given.update(overrides)
         return self.milestone_preflights().preflight(MILESTONE, **given)
 
-    def milestone_runs(self) -> MilestoneRunService:
-        return MilestoneRunService(self.milestone_preflights(), self.engine())
-
-    def run_milestone(self, milestone: str | None = MILESTONE, **overrides: Any) -> dict[str, Any]:
-        given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
-        given.update(overrides)
-        return self.milestone_runs().run(milestone, **given)
-
-    def resume_milestone(self, run: Run, **overrides: Any) -> dict[str, Any]:
-        self.records.runs[run.id] = run
-        return self.milestone_runs().run(None, root=ROOT, resume_run_id=run.id, **overrides)
-
     def resumed_preflight(self, run: Run) -> MilestonePreflight:
         self.records.runs[run.id] = run
         return self.milestone_preflights().preflight(None, root=ROOT, resume_run_id=run.id)
@@ -279,20 +265,6 @@ def a_milestone_rig() -> Rig:
     return rig
 
 
-def started_run(story: str = A, config: RunConfig | None = None) -> Run:
-    return Run(
-        id=mint_run_id(story, NOW),
-        workflow=MILESTONE_WORKFLOW,
-        repo_dir=ROOT,
-        base_branch="main",
-        branch_prefix=PREFIX,
-        status="started",
-        started_at=NOW,
-        config=RunConfig(max_concurrent_stories=1, story_id=story) if config is None else config,
-        milestone_id=MILESTONE,
-    )
-
-
 def a_recorded_milestone_run(stories: Sequence[StoryRun] = ()) -> Run:
     return Run(
         id=MILESTONE_RUN_ID,
```

- [ ] **Step 3: Update the six map notes**

Apply this diff:

```diff
diff --git a/docs/project/engine-test-map/test_orchestrate.md b/docs/project/engine-test-map/test_orchestrate.md
index acd5f1f7..4f08afc6 100644
--- a/docs/project/engine-test-map/test_orchestrate.md
+++ b/docs/project/engine-test-map/test_orchestrate.md
@@ -487 +487 @@ Not built here:
-| `test_the_async_core_awaited_in_a_running_loop_is_bounded_by_the_callers_semaphore:2701` | reshaped | `MN::test_the_lanes_share_the_callers_slots` | each drive sees the caller's semaphore held |
+| `test_the_async_core_awaited_in_a_running_loop_is_bounded_by_the_callers_semaphore:2701` | reshaped | `MN::test_the_lanes_share_the_callers_slots` | the first agent of each subtask sees the caller's semaphore held |
@@ -551,3 +551,3 @@ Not built here:
-| `test_a_merged_base_from_the_interrupted_run_is_reused_and_not_merged_again:5101` | reshaped | `MN::test_a_resume_reuses_the_interrupted_runs_merged_base` | the commits left unmoved are the replay's; here only `c1` is driven, on the base, and the base is cut again from the same tip |
-| `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven:5134` | reshaped | `MN::test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` | the card is finished on the fake board |
-| `test_a_resume_after_an_integrate_escalation_retries_integrate:5154` | moved | `MN::test_a_resume_after_an_integrate_escalation_retries_integrate` | the finished cards are marked on the fake board, as the lanes' rollup would |
+| `test_a_merged_base_from_the_interrupted_run_is_reused_and_not_merged_again:5101` | reshaped | `MN::test_a_resume_reuses_the_interrupted_runs_merged_base` | the merged base ends on the same commit after both runs; the resume drives only `c1`, on it |
+| `test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven:5134` | reshaped | `MN::test_a_card_finished_by_hand_since_the_interrupt_is_neither_checked_nor_driven` | the card is set `done` with `unlit update`; its checkpoint, saved under another digest, refuses the resume until then |
+| `test_a_resume_after_an_integrate_escalation_retries_integrate:5154` | moved | `MN::test_a_resume_after_an_integrate_escalation_retries_integrate` | the first run's walk marked the cards `done`; the resume only integrates |
@@ -604 +604 @@ Not built here:
-| `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end:6920` | reshaped | `MN::test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end` | the resume holds a new lease token, as a new lease would |
+| `test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end:6920` | reshaped | `MN::test_a_paused_then_resumed_run_leaves_a_paused_then_a_done_run_end` | each run-end is keyed by the token of its own lease |
@@ -731 +731 @@ Not built here:
-| `test_run_milestone_hands_the_engine_the_lease_of_the_recorded_stage:9784` | reshaped | `MN::test_the_engine_runs_under_the_recorded_stages_token` | the store is the records' binding |
+| `test_run_milestone_hands_the_engine_the_lease_of_the_recorded_stage:9784` | reshaped | `MN::test_the_engine_runs_under_the_recorded_stages_token` | the poster's token is the one the store's lease row holds while each subtask walks |
```

- [ ] **Step 4: Check the fakes' users**

```bash
for fake in FakeSubtaskWalker FakeWorkflowSteps FakeGraphRunner FakeSubtaskDriver FakeRunRecords FakeOutboxRecords FakeRunsBoard; do
  grep -lw "$fake" tests/modules/runs/application/services/story_rig.py
done
timeout 600 uv run pytest -q tests/architecture tests/modules/runs/application
```

Expected: `story_rig.py` seven times, so `LEGACY_RUNS` stays as it is; all pass.

- [ ] **Step 5: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass. The suite takes about five minutes: give the command a timeout of ten. Report its time beside the
milestone's budget of 300 s.

- [ ] **Step 6: Commit**

```bash
git add tests/modules/runs/application/services/story_rig.py tests/modules/runs/application/services/board_seeds.py docs/project/engine-test-map/test_orchestrate.md
git commit -F - <<'MESSAGE'
tests(runs): the old rig loses what only test_milestone_run_service.py used

Rig.milestone_runs, run_milestone and resume_milestone, started_run, RECORDS and branch_of of board_seeds.py have no user left.
test_milestone_engine_service.py still runs on the rig, so every fake it holds and LEGACY_RUNS stay.

Map: six notes of test_orchestrate.md say what the tests assert now in place of the fakes.
MESSAGE
```

## Self-review

- **Coverage:** every test function of the second half is in Task 1 Steps 4 to 6 with its name and ids; the red check, the ids,
  the times, the orphans, the fakes' users, the map and the gates each have a step.
- **Placeholders:** none; every code step holds the code that was run.
- **Names:** the helpers Steps 4 to 6 use are added in Step 3 or listed under Task 1's Interfaces; `Held` and
  `a_board_held_in` are in Step 6 with the tests that use them.
- **Review Focus:** each of its five lines names the test that pins it.
