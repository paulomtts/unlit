from pathlib import Path

import pytest

from tests.fakes.fake_subtask_driver import FakeSubtaskDriver
from tests.modules.runs.builders import a_checkpoint
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.resume import RunCheckpoint
from unlit.modules.runs.domain.steps import SubtaskDrive

REPO = Path("/w/repo")
STORY_CARD = Card(id="S", title="story S", status="in_progress")
ROW = SubtaskRun(card_id="s1", branch="m7/s1", base_branch="m7/a", status="started")
ESCALATED = SubtaskDrive("escalated", "review", "gave up", warnings=("w1",))


def drive(port: SubtaskDriver, card_id: str, stop: StopSignal, resume_from: RunCheckpoint | None = None) -> SubtaskDrive:
    return port.drive(
        card=Card(id=card_id, title=f"subtask {card_id}", status="todo", parent_id="S"), parent=STORY_CARD, subtask=ROW,
        repo_dir=REPO, commands=("pytest",), allow_no_verification=True, stop=stop, resume_from=resume_from,
    )


def test_a_drive_is_journalled_and_answers_the_scripted_drive():
    journal: list[tuple] = [("before",)]
    stop = StopSignal()
    checkpoint = a_checkpoint("s1", 3, "turn", phase="review")
    fake = FakeSubtaskDriver({"s1": ESCALATED}, journal)
    port: SubtaskDriver = fake

    answers = (drive(port, "s1", stop, checkpoint), drive(port, "s2", stop))

    assert answers == (ESCALATED, SubtaskDrive("done"))
    assert answers[0] is ESCALATED
    assert fake.journal is journal
    assert journal == [
        ("before",),
        ("drive", "s1", "S", ROW, REPO, ("pytest",), True, stop, checkpoint),
        ("drive", "s2", "S", ROW, REPO, ("pytest",), True, stop, None),
    ]
    assert (stop.triggered, stop.primary) == (False, None)


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("harness vanished"), id="a RuntimeError"),
    pytest.param(KeyboardInterrupt(), id="a KeyboardInterrupt"),
])
def test_a_scripted_exception_is_raised(raised):
    port = FakeSubtaskDriver({"s1": raised})

    with pytest.raises(type(raised)) as caught:
        drive(port, "s1", StopSignal())

    assert (caught.value is raised, len(port.journal)) == (True, 1)


def test_a_trigger_fires_the_stop_during_the_drive():
    stop, untouched = StopSignal(), StopSignal()
    port = FakeSubtaskDriver({"s1": RuntimeError("raised after the trigger")}, triggers={"s1": "K"})

    with pytest.raises(RuntimeError):
        drive(port, "s1", stop)
    answer = drive(port, "s2", untouched)

    assert (stop.triggered, stop.primary) == (True, "K")
    assert (answer, untouched.triggered, untouched.primary) == (SubtaskDrive("done"), False, None)


def test_a_callable_answer_is_called_with_the_stop_after_the_journal_entry():
    journal: list[tuple] = []
    stop = StopSignal()
    interrupt = KeyboardInterrupt()
    seen: list[tuple[int, StopSignal, str | None]] = []

    def answering(given: StopSignal) -> SubtaskDrive:
        seen.append((len(journal), given, given.primary))
        return ESCALATED

    def interrupting(given: StopSignal) -> SubtaskDrive:
        raise interrupt

    port = FakeSubtaskDriver({"s1": answering, "s2": interrupting}, journal, triggers={"s1": "K"})

    answer = drive(port, "s1", stop)
    with pytest.raises(KeyboardInterrupt) as caught:
        drive(port, "s2", stop)

    assert answer is ESCALATED
    assert seen == [(1, stop, "K")]
    assert seen[0][1] is stop
    assert caught.value is interrupt
    assert [entry[1] for entry in journal] == ["s1", "s2"]
