"""Integration: `CheckpointService` over the real run journal of a run held in the sandbox, the run's real attempt
folders and the wired clock; each save read back through the real run records."""

from collections.abc import Iterator
from contextlib import ExitStack
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.modules.workflow.application.wired import Wired, running, wired
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps

RUN_ID = "run-2026-09-26-02"
STORY_ID = "a6c7bff3"
CARD_ID = "921ed349"
FIXED = datetime(2026, 9, 26, tzinfo=UTC)


@dataclass(frozen=True)
class Subtask:
    card_id: str
    branch: str
    base_branch: str
    worktree_path: Path | None


SUBTASK = Subtask(CARD_ID, f"m6/task-checkpoint-every-turn-{CARD_ID}", "m6/story-base", Path("/w"))


def commit():
    return {}


FLOORS = Workflow("floors", (AgentPhase("explore", "explorer", (), None), Step("commit", commit)))


def turn(phase, loop=0):
    return {"kwargs": {"phase": phase, "loop": loop}}


def current(phase, loop=0):
    return {"current_turn": turn(phase, loop), "queue": []}


def explore(n):
    return Path(CARD_ID) / f"explore.{n}"


class RunClock:
    """The run's own clock; counts its calls."""

    def __init__(self) -> None:
        self.calls = 0

    def __call__(self) -> datetime:
        self.calls += 1
        return FIXED


@dataclass
class Rig:
    service: CheckpointService
    w: Wired
    wall: FakeClock
    run_clock: RunClock
    deps: RunDeps


@pytest.fixture
def stack() -> Iterator[ExitStack]:
    with ExitStack() as held:
        yield held


def a_rig(stack, *, folders=(), run=True, adopt=None, recorded=False):
    w = wired(now=FIXED)
    place = stack.enter_context(running(w, RUN_ID))
    for each in folders:
        (place.folder / each).mkdir(parents=True)
    ports = w.app.ports.workflow
    run_clock = RunClock()
    service = CheckpointService(
        journal=ports.journal, attempts=AttemptService(ports.dispatch_files), wall_clock=w.fakes.clock,
        run=place if run else None, **({"recorded": ports.recorded} if recorded else {}),
    )
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=run_clock,
                   adopt=adopt)
    return Rig(service, w, w.fakes.clock, run_clock, deps)


def latest(rig) -> tuple[int, CheckpointRecord]:
    found = rig.w.app.ports.runs.records.run_checkpoint(RUN_ID, CARD_ID)
    assert found is not None
    floor = found.floor
    return found.seq, CheckpointRecord(
        found.workflow, found.digest, found.reason, dict(found.agent), found.saved_at,
        None if floor is None else Adoption(floor.phase, floor.loop, floor.source_run, floor.floor),
    )


def the_one_written(rig) -> CheckpointRecord:
    seq, record = latest(rig)
    assert seq == 0
    return record


def test_an_agent_turn_records_the_highest_attempt_on_disk(stack):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 2)


def test_an_agent_turn_with_no_attempts_records_floor_zero(stack):
    rig = a_rig(stack)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 0)


def test_a_gap_stops_the_attempt_count(stack):
    rig = a_rig(stack, folders=[explore(1), explore(3)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 0, RUN_ID, 1)


def test_a_parked_row_records_the_floor_of_its_queue_head(stack):
    rig = a_rig(stack, folders=[explore(1)])

    rig.service.save(rig.deps, {"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked")

    record = the_one_written(rig)
    assert (record.reason, record.floor) == ("parked", Adoption("explore", 1, RUN_ID, 1))


@pytest.mark.parametrize("state, reason", [
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", id="an in-flight step"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", id="a step head"),
    pytest.param(current("gone"), "turn", id="an unknown phase"),
    pytest.param({"current_turn": None, "queue": []}, "turn", id="no next turn, turn"),
    pytest.param({"current_turn": None, "queue": []}, "parked", id="no next turn, parked"),
])
def test_no_floor_for_a_turn_the_rule_refuses(stack, state, reason):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, state, reason)

    record = the_one_written(rig)
    assert (record.reason, record.floor) == (reason, None)


@pytest.mark.parametrize("reason", [pytest.param("done", id="done"), pytest.param("escalated", id="escalated")])
def test_after_run_rows_record_no_floor(stack, reason):
    rig = a_rig(stack, folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore"), reason)

    record = the_one_written(rig)
    assert (record.reason, record.floor) == (reason, None)


def test_a_walk_without_a_run_records_no_floor(stack):
    rig = a_rig(stack, folders=[explore(1), explore(2)], run=False)

    rig.service.save(rig.deps, current("explore"), "turn")

    assert the_one_written(rig).floor is None


def test_a_walk_without_a_run_ignores_a_carried_adoption(stack):
    adoption = Adoption("explore", 0, "run-earlier", 7)
    rig = a_rig(stack, run=False, adopt=adoption)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert (the_one_written(rig).floor, rig.deps.adopt) == (None, adoption)


def test_a_matching_adoption_is_carried_unchanged(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, "run-earlier", 7)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_stays_for_the_next_save(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)
    reads = rig.wall.reads

    rig.service.save(rig.deps, current("explore", 1), "turn")
    first = latest(rig)
    rig.service.save(rig.deps, current("explore", 1), "turn")
    second = latest(rig)

    assert [(seq, record.floor) for seq, record in (first, second)] == [(0, adoption), (1, adoption)]
    assert (rig.deps.adopt is adoption, rig.wall.reads - reads) == (True, 2)


@pytest.mark.parametrize("adoption", [
    pytest.param(Adoption("explore", 0, "run-earlier", 7), id="another loop"),
    pytest.param(Adoption("commit", 1, "run-earlier", 7), id="another phase"),
])
def test_a_non_matching_adoption_is_recomputed(stack, adoption):
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_whose_source_run_is_not_recorded_is_recomputed(stack):
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(stack, folders=[explore(1), explore(2)], adopt=adoption, recorded=True)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock(stack):
    rig = a_rig(stack)
    reads = rig.wall.reads

    rig.service.save(rig.deps, current("explore"), "turn")

    assert (the_one_written(rig).saved_at, rig.wall.reads - reads, rig.run_clock.calls) == (FIXED, 1, 0)


def test_the_record_carries_the_workflow_and_the_state(stack):
    rig = a_rig(stack)
    state = {"name": "subtask-921ed349", "current_turn": turn("explore"), "queue": [turn("commit")]}

    rig.service.save(rig.deps, state, "turn")

    record = the_one_written(rig)
    assert (record.workflow, record.digest, record.agent, record.reason) == ("floors", FLOORS.digest(), state, "turn")


def test_a_save_outside_a_held_run_propagates_the_journals_refusal():
    w = wired(now=FIXED)
    ports = w.app.ports.workflow
    service = CheckpointService(journal=ports.journal, attempts=AttemptService(ports.dispatch_files),
                                wall_clock=w.fakes.clock, run=None)
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=RunClock())

    with pytest.raises(EngineError) as caught:
        service.save(deps, current("explore"), "turn")

    assert str(caught.value) == (
        "the run journal refused the write: NoRunOpenError: this process holds no run to record into: a run's records"
        " are written by the process that runs it"
    )
