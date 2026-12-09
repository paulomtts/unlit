import pytest

from tests.modules.runs.builders import a_phase_run, a_run, a_story_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.resume_selection import orphan_attempts, select_resumable
from unlit.modules.runs.domain.errors import NotResumableError
from unlit.modules.runs.domain.models import Run, RunConfig

NOTHING = (
    "run '20261006T120000Z-eee43099' has no subtask recorded 'started' or 'stopped', so there is no work in flight to"
    " pick up (found: {found}); `unlit status 20261006T120000Z-eee43099` shows the run as it stands"
)
MANY = (
    "run '20261006T120000Z-eee43099' has {n} subtasks recorded 'started' or 'stopped' ({cards}), and `resume` drives"
    " one subtask the way `run --card` does; `unlit status 20261006T120000Z-eee43099` shows all of them"
)


ADVICE = (
    "; it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
    " `unlit run --card {card} --branch-prefix m1 --base-branch main --verify <command>`"
)


def a_run_of(*stories: tuple[str, list[tuple[str, str]]]) -> Run:
    return a_run([a_story_run(story, [a_subtask_run(card, status) for card, status in subtasks]) for story, subtasks in stories])


@pytest.mark.parametrize("stories, at, story_id", [
    pytest.param([("story-1", [("card-1", "done")]), ("story-2", [("card-2", "started")])], (1, 0), "story-2",
                 id="started-after-a-done-story"),
    pytest.param([("story-1", [("card-1", "done")]), ("story-2", [("card-2", "stopped")])], (1, 0), "story-2",
                 id="stopped-after-a-done-story"),
    pytest.param([("story-1", [("card-1", "started")])], (0, 0), "story-1", id="a-lone-started"),
])
def test_select_resumable_returns_the_one_subtask_in_flight(stories, at, story_id):
    run = a_run_of(*stories)
    story, subtask = select_resumable(run)
    assert (story.card_id, story is run.stories[at[0]], subtask is run.stories[at[0]].subtasks[at[1]]) == (story_id, True, True)


@pytest.mark.parametrize("config", [
    pytest.param(RunConfig(verify=["uv run pytest"]), id="a suite"),
    pytest.param(RunConfig(allow_no_verification=True), id="the opt-out"),
])
def test_select_resumable_picks_an_escalated_subtask_of_a_run_that_can_be_verified(config):
    run = a_run([a_story_run("story-1", [a_subtask_run("card-1", "escalated")])], config=config)

    story, subtask = select_resumable(run)

    assert (story is run.stories[0], subtask is run.stories[0].subtasks[0]) == (True, True)


@pytest.mark.parametrize("stories, found", [
    pytest.param([("story-1", [("card-1", "done")])], "card-1=done", id="done"),
    pytest.param([("story-1", [("card-1", "escalated")])], "card-1=escalated", id="escalated"),
    pytest.param([("story-1", [("card-1", "done"), ("card-2", "escalated")])], "card-1=done, card-2=escalated",
                 id="done-and-escalated"),
    pytest.param([("story-1", [("card-1", "failed")]), ("story-2", [("card-2", "pending")])], "card-1=failed, card-2=pending",
                 id="failed-and-pending"),
    pytest.param([("story-1", [("card-1", "cancelled")])], "card-1=canceled", id="legacy-cancelled"),
    pytest.param([], "no subtask at all", id="no-story"),
    pytest.param([("story-1", [])], "no subtask at all", id="stories-without-subtasks"),
])
def test_select_resumable_refuses_a_run_with_nothing_in_flight(stories, found):
    with pytest.raises(NotResumableError) as caught:
        select_resumable(a_run_of(*stories))
    message = str(caught.value)
    escalated = [entry.removesuffix("=escalated") for entry in found.split(", ") if entry.endswith("=escalated")]
    expected = NOTHING.format(found=found) + "".join(ADVICE.format(card=card) for card in escalated)
    assert (message, "agent-manager" in message, "run --milestone" in message) == (expected, False, False)


@pytest.mark.parametrize("stories, n, cards", [
    pytest.param([("story-1", [("card-1", "started"), ("card-2", "started")])], 2, "card-1, card-2",
                 id="two-started-in-one-story"),
    pytest.param([("story-1", [("card-1", "started")]), ("story-2", [("card-2", "stopped")])], 2, "card-1, card-2",
                 id="started-and-stopped-across-stories"),
    pytest.param([("story-1", [("card-1", "started"), ("card-2", "stopped")]), ("story-2", [("card-4", "done"), ("card-3", "started")])],
                 3, "card-1, card-2, card-3", id="three-in-flight"),
])
def test_select_resumable_refuses_more_than_one_subtask_in_flight(stories, n, cards):
    with pytest.raises(NotResumableError) as caught:
        select_resumable(a_run_of(*stories))
    assert str(caught.value) == MANY.format(n=n, cards=cards)


@pytest.mark.parametrize("phases, expected", [
    pytest.param(
        [("explore", "done", [(1, "gate_failed"), (2, "ok")]), ("spec", "started", [(1, "started")]),
         ("implement", "started", [(1, "harness_error"), (2, "started")])],
        [(1, 0), (2, 1)], id="am-shape"),
    pytest.param([("plan", "done", [(1, "ok"), (2, "schema_invalid"), (3, "gate_failed"), (4, "harness_error")])], [],
                 id="every-terminal-status"),
    pytest.param([], [], id="no-phases"),
    pytest.param([("plan", "pending", [])], [], id="a-phase-without-attempts"),
])
def test_orphan_attempts_are_exactly_the_attempts_recorded_started(phases, expected):
    subtask = a_subtask_run("card-1", phases=[
        a_phase_run(name, status, [an_attempt(n, outcome) for n, outcome in attempts]) for name, status, attempts in phases
    ])
    found = orphan_attempts(subtask)
    assert [(id(phase), id(attempt)) for phase, attempt in found] == [
        (id(subtask.phases[p]), id(subtask.phases[p].attempts[a])) for p, a in expected
    ]


FAST_ADVICE = (
    "; it has no verification suite, and a resume cannot add one to the walk it continues: start it again with"
    " `unlit run --card card-1 --branch-prefix m1 --base-branch main --workflow fast --verify <command>`"
)


def test_the_advice_for_a_run_of_a_named_flow_relaunches_the_same_flow():
    run = a_run(
        [a_story_run("story-1", [a_subtask_run("card-1", "escalated")])],
        config=RunConfig(task_edits={"name": "fast", "remove": ["spec"]}),
    )

    with pytest.raises(NotResumableError) as caught:
        select_resumable(run)

    assert str(caught.value) == NOTHING.format(found="card-1=escalated") + FAST_ADVICE
