from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.subtask_drive_service import SubtaskDriveService
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive

REPO = Path("/w/repo")
STORY = Card(id="s1", title="Story one", status="in_progress")
CARD = Card(id="c1", title="Card one", status="todo", parent_id="s1")
OTHER = Card(id="c2", title="Card two", status="todo", parent_id="s1")
ROW = SubtaskRun(card_id="c1", branch="m3/task-card-one", base_branch="main", status="started")
OTHER_ROW = SubtaskRun(card_id="c2", branch="m3/task-card-two", base_branch="m3/task-card-one", status="started")
CHECKPOINT = a_checkpoint("c1", 4, "parked", phase="review")


def a_service(*drives: SubtaskDrive | Exception) -> tuple[SubtaskDriver, FakeSubtaskWalker]:
    walker = FakeSubtaskWalker(drives=drives or [SubtaskDrive("done")])
    return SubtaskDriveService(walker), walker


def drive(
    driver: SubtaskDriver,
    stop: StopSignal,
    *,
    card: Card = CARD,
    row: SubtaskRun = ROW,
    commands=("pytest",),
    allow_no_verification: bool = False,
    resume_from=None,
) -> SubtaskDrive:
    return driver.drive(
        card=card, parent=STORY, subtask=row, repo_dir=REPO, commands=commands,
        allow_no_verification=allow_no_verification, stop=stop, resume_from=resume_from,
    )


@pytest.mark.parametrize("commands, allow, walked_commands, context", [
    pytest.param(["pytest"], False, ("pytest",),
                 {"suite_cmds": ["pytest"], "allow_no_verification": False, "caller_provided": False,
                  "provided_verification": None},
                 id="with-suite"),
    pytest.param((), True, (),
                 {"suite_cmds": [], "allow_no_verification": True, "caller_provided": False,
                  "provided_verification": None},
                 id="opted-out"),
])
def test_the_drive_walks_task_with_the_gate_parameters(commands, allow, walked_commands, context):
    driver, walker = a_service()
    stop = StopSignal()

    drive(driver, stop, commands=commands, allow_no_verification=allow)

    assert walker.journal == [
        ("walk_task", "s1", ROW, REPO, walked_commands, CARD, STORY, context, stop, None),
    ]
    assert list(walker.journal[0][7]) == ["suite_cmds", "allow_no_verification", "caller_provided", "provided_verification"]


def test_the_walk_s_drive_comes_back_unchanged():
    walked = SubtaskDrive(
        "escalated", failed_phase="review", detail="red", before_phase=None, resumed_at="implement",
        results={"review": {"findings": []}}, warnings=("w1", "w2"), skipped=("plan",),
    )
    driver, _walker = a_service(walked)

    assert drive(driver, StopSignal()) == walked


def a_triggered_stop() -> StopSignal:
    stop = StopSignal()
    stop.trigger("s1")
    return stop


@pytest.mark.parametrize("stop", [
    pytest.param(StopSignal(), id="untriggered"),
    pytest.param(a_triggered_stop(), id="triggered"),
])
def test_the_stop_handed_to_the_walk_is_the_one_given(stop):
    driver, walker = a_service()
    triggered = stop.triggered

    drive(driver, stop)

    assert (walker.journal[0][8] is stop, stop.triggered) == (True, triggered)


def test_two_drives_each_hand_their_own_stop():
    driver, walker = a_service(SubtaskDrive("done"), SubtaskDrive("done"))
    first, second = StopSignal(), StopSignal()

    drive(driver, first)
    drive(driver, second)

    assert (walker.journal[0][8] is first, walker.journal[1][8] is second) == (True, True)


@pytest.mark.parametrize("resume_from", [
    pytest.param(CHECKPOINT, id="checkpoint"),
    pytest.param(None, id="none"),
])
def test_a_checkpoint_reaches_the_walk_beside_the_stop(resume_from):
    driver, walker = a_service()
    stop = StopSignal()

    drive(driver, stop, resume_from=resume_from)

    assert (walker.journal[0][8] is stop, walker.journal[0][9]) == (True, resume_from)


def test_two_subtasks_each_walk_their_own_row_and_card():
    driver, walker = a_service(SubtaskDrive("done"), SubtaskDrive("done"))
    stop = StopSignal()

    drive(driver, stop)
    drive(driver, stop, card=OTHER, row=OTHER_ROW)

    assert [(entry[1], entry[2], entry[5], entry[6]) for entry in walker.journal] == [
        ("s1", ROW, CARD, STORY), ("s1", OTHER_ROW, OTHER, STORY),
    ]


@pytest.mark.parametrize("raised", [
    pytest.param(CheckpointMismatchError("saved under another digest"), id="checkpoint-mismatch"),
    pytest.param(SubtaskWalkError("the workflow refused the walk"), id="walk-refused"),
    pytest.param(RecordsRefusedError("StoreBusyError", "record_attempt: the database stayed busy or locked"),
                 id="journal-busy"),
    pytest.param(RuntimeError("the walk crashed"), id="runtime-error"),
])
def test_a_walk_failure_propagates_as_the_same_object(raised):
    driver, walker = a_service(raised)

    with pytest.raises(type(raised)) as caught:
        drive(driver, StopSignal())

    assert (caught.value, len(walker.journal)) == (raised, 1)
