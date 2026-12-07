from pathlib import Path

import pytest

from tests.fakes.fake_subtask_walker import FakeSubtaskWalker
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.ports.subtask_walker import SubtaskWalker
from unlit.modules.runs.domain.errors import CheckpointMismatchError, SubtaskWalkError
from unlit.modules.runs.domain.models import SubtaskRun
from unlit.modules.runs.domain.steps import WalkEnd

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
    pytest.param(SubtaskWalkError("a journal write gave up"), id="a refused walk"),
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
