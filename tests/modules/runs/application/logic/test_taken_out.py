"""Unit: which commits of an integration branch's own line bring in a card's work taken out of the run, and what is said."""

from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.taken_out import (
    held_back_detail,
    joined_commits,
    merged_name,
    taken_out,
)
from unlit.modules.runs.domain.integration import JoinedCommit, TakenOut

CARD_A = JoinedCommit("m1", ("base", "a1"), "Merge branch 'm7/task-a' into m7-integrate")
CARD_B = JoinedCommit("m2", ("m1", "b1"), "Merge branch 'm7/task-b' into m7-integrate")
RETOLD = JoinedCommit("m2", ("m1", "b1"), "take b in")
REPAIR = JoinedCommit("r1", ("m2",), "repair the check")
FAST_FORWARDED = JoinedCommit("b1", ("base",), "build b")


@pytest.mark.parametrize("line, unheld, others, works, later", [
    pytest.param([CARD_A, CARD_B], {"m1", "m2"}, {"m1", "m2"}, [], [], id="every parent held"),
    pytest.param([CARD_A, CARD_B, REPAIR], {"m1", "m2", "r1", "b1"}, {"m1", "m2", "r1"}, [CARD_B], [REPAIR],
                 id="a parent a card's branch holds"),
    pytest.param([CARD_A, CARD_B], {"m1", "m2", "b1"}, {"m1", "m2", "b1"}, [CARD_B], [], id="a parent only the subject names"),
    pytest.param([CARD_A, RETOLD], {"m1", "m2", "b1"}, {"m1", "m2", "b1"}, [], [], id="a parent nothing names"),
    pytest.param([FAST_FORWARDED], {"b1"}, set(), [FAST_FORWARDED], [], id="the work itself, fast-forwarded"),
    pytest.param([CARD_A, CARD_B], {"m1", "m2", "a1"}, {"m1", "m2"}, [CARD_A], [CARD_B], id="the first of two"),
])
def test_taken_out(line, unheld, others, works, later):
    assert taken_out(line, unheld, others, "m7") == (works, later)


def test_a_log_is_read_a_commit_a_line_a_tab_of_the_subject_kept():
    assert joined_commits("m1 base a1\tone\ttwo\nroot\tfirst\n") == [
        JoinedCommit("m1", ("base", "a1"), "one\ttwo"), JoinedCommit("root", (), "first"),
    ]


@pytest.mark.parametrize("subject, name", [
    pytest.param("Merge branch 'm7/task-a' into m7-integrate", "m7/task-a", id="a merge git named"),
    pytest.param("take 'a' in", "01234567", id="another subject"),
])
def test_merged_name(subject, name):
    assert merged_name(JoinedCommit("0123456789", ("p", "q"), subject)) == name


def test_with_no_tip_the_detail_names_no_merge():
    detail = held_back_detail("m7-integrate", Path("/wt"), (), TakenOut(("m7/task-a",), "0123456789", commits=("r1 (repair)",)))

    assert detail == (
        "m7-integrate holds m7/task-a, which no story's tip holds any more, and joining the stories again without it would"
        " drop r1 (repair). To leave that work out, in /wt commit or discard what no commit holds, run `git branch"
        " m7-integrate-kept`, then `git reset --hard 01234567`, and take over what you need of m7-integrate-kept. To keep"
        " it, set its card back as it was. Then resume the run."
    )
