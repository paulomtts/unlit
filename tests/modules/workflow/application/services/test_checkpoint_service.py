"""Integration: `CheckpointService` driven through its ports: a mocked journal, fake attempt folders and a fake clock."""

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from unittest.mock import Mock

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_dispatch_files import FakeDispatchFiles
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.checkpoint_service import CheckpointService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointRecord
from unlit.modules.workflow.domain.errors import JournalBusy
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace

RUN_ID = "run-2026-09-26-02"
STORY_ID = "a6c7bff3"
CARD_ID = "921ed349"
FIXED = datetime(2026, 9, 26, tzinfo=UTC)
RUN_FOLDER = Path("/d/unlit/runs") / RUN_ID
PLACE = RunPlace(RUN_ID, RUN_FOLDER)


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
    return RUN_FOLDER / CARD_ID / f"explore.{n}"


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
    journal: Mock
    wall: FakeClock
    run_clock: RunClock
    deps: RunDeps


def a_rig(*, folders=(), run=PLACE, adopt=None):
    journal = Mock(spec=CheckpointJournal)
    wall = FakeClock(FIXED)
    run_clock = RunClock()
    service = CheckpointService(
        journal=journal, attempts=AttemptService(FakeDispatchFiles(folders)), wall_clock=wall, run=run
    )
    deps = RunDeps(workflow=FLOORS, store=None, story_id=STORY_ID, subtask=SUBTASK, agent_runner=None, clock=run_clock,
                   adopt=adopt)
    return Rig(service, journal, wall, run_clock, deps)


def written(journal) -> list[CheckpointRecord]:
    calls = [c.args for c in journal.save_checkpoint.call_args_list]
    assert all(card_id == CARD_ID for card_id, _ in calls)
    return [record for _, record in calls]


def the_one_written(journal) -> CheckpointRecord:
    [record] = written(journal)
    return record


def test_an_agent_turn_records_the_highest_attempt_on_disk():
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 2)


def test_an_agent_turn_with_no_attempts_records_floor_zero():
    rig = a_rig()

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 0)


def test_a_gap_stops_the_attempt_count():
    rig = a_rig(folders=[explore(1), explore(3)])

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 0, RUN_ID, 1)


def test_a_parked_row_records_the_floor_of_its_queue_head():
    rig = a_rig(folders=[explore(1)])

    rig.service.save(rig.deps, {"current_turn": None, "queue": [turn("explore", 1), turn("commit", 1)]}, "parked")

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == ("parked", Adoption("explore", 1, RUN_ID, 1))


@pytest.mark.parametrize("state, reason", [
    pytest.param({"current_turn": turn("commit"), "queue": [turn("explore")]}, "turn", id="an in-flight step"),
    pytest.param({"current_turn": None, "queue": [turn("commit")]}, "parked", id="a step head"),
    pytest.param(current("gone"), "turn", id="an unknown phase"),
    pytest.param({"current_turn": None, "queue": []}, "turn", id="no next turn, turn"),
    pytest.param({"current_turn": None, "queue": []}, "parked", id="no next turn, parked"),
])
def test_no_floor_for_a_turn_the_rule_refuses(state, reason):
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, state, reason)

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == (reason, None)


@pytest.mark.parametrize("reason", [pytest.param("done", id="done"), pytest.param("escalated", id="escalated")])
def test_after_run_rows_record_no_floor(reason):
    rig = a_rig(folders=[explore(1), explore(2)])

    rig.service.save(rig.deps, current("explore"), reason)

    record = the_one_written(rig.journal)
    assert (record.reason, record.floor) == (reason, None)


def test_a_walk_without_a_run_records_no_floor():
    rig = a_rig(folders=[explore(1), explore(2)], run=None)

    rig.service.save(rig.deps, current("explore"), "turn")

    assert [record.floor for record in written(rig.journal)] == [None]


def test_a_walk_without_a_run_ignores_a_carried_adoption():
    adoption = Adoption("explore", 0, "run-earlier", 7)
    rig = a_rig(run=None, adopt=adoption)

    rig.service.save(rig.deps, current("explore", 0), "turn")

    assert (the_one_written(rig.journal).floor, rig.deps.adopt) == (None, adoption)


def test_a_matching_adoption_is_carried_unchanged():
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 1, "run-earlier", 7)
    assert rig.deps.adopt is adoption


def test_a_carried_adoption_stays_for_the_next_save():
    adoption = Adoption("explore", 1, "run-earlier", 7)
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")
    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert [record.floor for record in written(rig.journal)] == [adoption, adoption]
    assert (rig.deps.adopt is adoption, rig.wall.reads) == (True, 2)


@pytest.mark.parametrize("adoption", [
    pytest.param(Adoption("explore", 0, "run-earlier", 7), id="another loop"),
    pytest.param(Adoption("commit", 1, "run-earlier", 7), id="another phase"),
])
def test_a_non_matching_adoption_is_recomputed(adoption):
    rig = a_rig(folders=[explore(1), explore(2)], adopt=adoption)

    rig.service.save(rig.deps, current("explore", 1), "turn")

    assert the_one_written(rig.journal).floor == Adoption("explore", 1, RUN_ID, 2)
    assert rig.deps.adopt is adoption


def test_a_checkpoint_is_stamped_by_the_wall_clock_never_the_run_clock():
    rig = a_rig()

    rig.service.save(rig.deps, current("explore"), "turn")

    assert (the_one_written(rig.journal).saved_at, rig.wall.reads, rig.run_clock.calls) == (FIXED, 1, 0)


def test_the_record_carries_the_workflow_and_the_state():
    rig = a_rig()
    state = {"name": "subtask-921ed349", "current_turn": turn("explore"), "queue": [turn("commit")]}

    rig.service.save(rig.deps, state, "turn")

    record = the_one_written(rig.journal)
    assert (record.workflow, record.digest, record.agent, record.reason) == ("floors", FLOORS.digest(), state, "turn")


def test_a_busy_journal_propagates():
    rig = a_rig()
    busy = JournalBusy("busy")
    rig.journal.save_checkpoint.side_effect = busy

    with pytest.raises(JournalBusy) as caught:
        rig.service.save(rig.deps, current("explore"), "turn")

    assert caught.value is busy
