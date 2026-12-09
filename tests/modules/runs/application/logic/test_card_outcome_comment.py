import pytest

from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.card_outcome_comment import card_outcome_comment
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.domain.published import Card
from unlit.modules.runs.domain.steps import SubtaskDrive

RUN = "20260930T080030Z-0000000b"
CARD = Card(id="c1", title="Card one", status="todo", parent_id="s1")
BRANCH = "m3/task-card-one"
TOKEN = "tok-1"
RESULTS = {"spec": {"path": "docs/specs/c1.md"}, "review": {"unresolved_blockers": ["b1", "", "b2"]}}

DONE = SubtaskDrive("done", results=RESULTS)
ESCALATED = SubtaskDrive("escalated", failed_phase="review", detail="two blockers left", results=RESULTS)
UNPHASED = SubtaskDrive("escalated", detail="the walk gave up")
STOPPED = SubtaskDrive("stopped", before_phase="review")

DONE_COMMENT = compose_done(run_id=RUN, card_id="c1", results=RESULTS, branch=BRANCH, resumed_at=None)
ESCALATED_COMMENT = compose_escalated(
    run_id=RUN, card_id="c1", token=TOKEN, failed_phase="review", detail="two blockers left",
    reason=agent_reason(RESULTS, "review"),
)
UNPHASED_COMMENT = compose_escalated(
    run_id=RUN, card_id="c1", token=TOKEN, failed_phase="", detail="the walk gave up", reason=None,
)
CANCELED_COMMENT = compose_canceled(
    run_id=RUN, card_id="c1", before_phase="review", branch=BRANCH, relaunch="unlit run --card c1",
)


def requested(*commands: str) -> StopSignal:
    stop = StopSignal()
    for command in commands:
        stop.request(command)
    return stop


@pytest.mark.parametrize("drive, stop, expected", [
    pytest.param(DONE, requested(), DONE_COMMENT, id="done"),
    pytest.param(DONE, requested("pause"), DONE_COMMENT, id="done-under-a-pause"),
    pytest.param(DONE, requested("cancel"), DONE_COMMENT, id="done-under-a-cancel"),
    pytest.param(ESCALATED, requested(), ESCALATED_COMMENT, id="escalated"),
    pytest.param(UNPHASED, requested(), UNPHASED_COMMENT, id="escalated-with-no-phase"),
    pytest.param(ESCALATED, requested("cancel"), ESCALATED_COMMENT, id="escalated-under-a-cancel"),
    pytest.param(STOPPED, requested("cancel"), CANCELED_COMMENT, id="stopped-by-a-cancel"),
    pytest.param(STOPPED, requested("pause"), None, id="stopped-by-a-pause"),
    pytest.param(STOPPED, requested(), None, id="stopped-with-no-request"),
])
def test_the_outcome_comment_is_chosen_by_the_walk_s_status_first(drive, stop, expected):
    assert card_outcome_comment(run_id=RUN, card=CARD, drive=drive, stop=stop, branch=BRANCH, token=TOKEN) == expected


def test_a_cancel_comment_relaunches_with_unlit_run_card():
    comment = card_outcome_comment(
        run_id=RUN, card=CARD, drive=STOPPED, stop=requested("cancel"), branch=BRANCH, token=TOKEN,
    )

    assert comment is not None
    assert (comment.card_id, "relaunch: `unlit run --card c1`" in comment.body.splitlines()) == ("c1", True)


def test_an_escalation_of_a_walk_with_no_suite_names_the_relaunch_not_a_resume():
    comment = card_outcome_comment(
        run_id=RUN, card=CARD, drive=SubtaskDrive("escalated", "explore", "no suite"), stop=StopSignal(), branch=BRANCH,
        token=TOKEN, branch_prefix="m9", base_branch="main", gated=False,
    )

    lines = comment.body.splitlines()
    assert "next: `unlit run --card c1 --branch-prefix m9 --base-branch main --verify <command>`" in lines


@pytest.mark.parametrize("drive, stop, gated, line", [
    pytest.param(STOPPED, requested("cancel"), True,
                 "relaunch: `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast`", id="canceled"),
    pytest.param(SubtaskDrive("escalated", "explore", "no suite"), StopSignal(), False,
                 "next: `unlit run --card c1 --branch-prefix m9 --base-branch main --workflow fast --verify <command>`",
                 id="escalated-with-no-suite"),
])
def test_a_card_of_a_named_flow_relaunches_the_same_flow(drive, stop, gated, line):
    comment = card_outcome_comment(
        run_id=RUN, card=CARD, drive=drive, stop=stop, branch=BRANCH, token=TOKEN, branch_prefix="m9",
        base_branch="main", gated=gated, workflow="fast",
    )

    assert line in comment.body.splitlines()
