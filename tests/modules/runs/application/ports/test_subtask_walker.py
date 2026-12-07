from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive, WalkEnd

REPO = Path("/w/repo")
SUBTASK = SubtaskRun(card_id="base-s9", branch="m7/base", base_branch="m7/a", status="started")
STOP = StopSignal()


def walk(port: SubtaskWalker, tip: str, resume_from: object | None = None) -> WalkEnd:
    return port.walk_integrate(
        story_id="bases", subtask=SUBTASK, repo_dir=REPO, commands=("pytest",), extra_context={"merge_tip": tip},
        stop=STOP, resume_from=resume_from,
    )


def test_ends_are_answered_in_order_and_each_walk_is_journalled():
    journal: list[tuple] = []
    port = FakeSubtaskWalker([WalkEnd("done"), WalkEnd("escalated", "verify", "red")], journal)
    answers = (walk(port, "m7/b"), walk(port, "m7/c", "checkpoint 7"))
    assert (answers, journal) == (
        (WalkEnd("done"), WalkEnd("escalated", "verify", "red")),
        [
            ("walk_integrate", "bases", SUBTASK, REPO, ("pytest",), {"merge_tip": "m7/b"}, STOP, None),
            ("walk_integrate", "bases", SUBTASK, REPO, ("pytest",), {"merge_tip": "m7/c"}, STOP, "checkpoint 7"),
        ],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(SubtaskWalkError("the workflow refused the walk"), id="a refused walk"),
    pytest.param(RecordsRefusedError("StoreBusyError", "record_attempt: the database stayed busy or locked"),
                 id="a busy journal"),
    pytest.param(CheckpointMismatchError("saved under another digest"), id="a checkpoint of another digest"),
])
def test_a_scripted_exception_is_raised(raised):
    port = FakeSubtaskWalker([raised])
    with pytest.raises(type(raised)) as caught:
        walk(port, "m7/b")
    assert (caught.value, len(port.journal)) == (raised, 1)


def test_a_walk_past_the_last_end_is_a_bug_of_the_test():
    port = FakeSubtaskWalker([WalkEnd("done")])
    walk(port, "m7/b")
    with pytest.raises(LookupError) as raised:
        walk(port, "m7/c")
    assert str(raised.value) == "no walk end scripted for walk 2"


CARD = Card(id="base-s9", title="Base", status="todo", parent_id="bases")
STORY_CARD = Card(id="bases", title="Merged bases", status="in_progress")
CHECKPOINT = a_checkpoint("base-s9", 3, "parked", phase="review")


def walk_task(port: SubtaskWalker, resume_from=None) -> SubtaskDrive:
    return port.walk_task(
        story_id="bases", subtask=SUBTASK, repo_dir=REPO, commands=("pytest",), card=CARD, parent_story=STORY_CARD,
        extra_context={"suite_cmds": ["pytest"]}, stop=STOP, resume_from=resume_from,
    )


def test_task_walks_answer_their_drives_in_order_and_are_journalled():
    journal: list[tuple] = []
    first, second = SubtaskDrive("done", skipped=("plan",)), SubtaskDrive("stopped", before_phase="review")
    port = FakeSubtaskWalker(journal=journal, drives=[first, second])

    answers = (walk_task(port), walk_task(port, CHECKPOINT))

    assert (answers, journal) == (
        (first, second),
        [
            ("walk_task", "bases", SUBTASK, REPO, ("pytest",), CARD, STORY_CARD, {"suite_cmds": ["pytest"]}, STOP, None),
            ("walk_task", "bases", SUBTASK, REPO, ("pytest",), CARD, STORY_CARD, {"suite_cmds": ["pytest"]}, STOP,
             CHECKPOINT),
        ],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(SubtaskWalkError("the workflow refused the walk"), id="a refused walk"),
    pytest.param(RecordsRefusedError("StoreBusyError", "record_attempt: the database stayed busy or locked"),
                 id="a busy journal"),
    pytest.param(CheckpointMismatchError("saved under another digest"), id="a checkpoint of another digest"),
])
def test_a_scripted_task_walk_exception_is_raised(raised):
    port = FakeSubtaskWalker(drives=[raised])

    with pytest.raises(type(raised)) as caught:
        walk_task(port)

    assert (caught.value, len(port.journal)) == (raised, 1)


def test_a_task_walk_past_the_last_drive_is_a_bug_of_the_test():
    port = FakeSubtaskWalker(drives=[SubtaskDrive("done")])
    walk_task(port)

    with pytest.raises(LookupError) as raised:
        walk_task(port)

    assert str(raised.value) == "no drive scripted for task walk 2"


def test_task_walks_leave_the_integrate_ends_alone():
    port = FakeSubtaskWalker([WalkEnd("escalated", "verify", "red")], drives=[SubtaskDrive("done")])

    assert (walk_task(port), walk(port, "m7/b")) == (SubtaskDrive("done"), WalkEnd("escalated", "verify", "red"))
