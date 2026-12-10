from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.wired import CardSeed, wired
from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import CardStatusError, RepositoryBusyError, WorkflowStepError

ROOT = Path("/w/repo")
FETCH_FAILED = (
    "fatal: unable to access 'https://example.invalid/repo.git/': Could not resolve host"
    " (argv=['-C', '/w/repo', 'fetch', 'origin'], exit_code=128)"
)


def a_stale_milestone() -> list[StoryPlan]:
    return [
        a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="in_progress"),
        a_plan_story(2, [a_plan_subtask(21, "done")]),
        a_plan_story(3, [a_plan_subtask(31, "done")], status="done"),
    ]


def test_refresh_git_refreshes_the_repository_once():
    steps = FakeWorkflowSteps(refreshed=True)

    assert (RepositoryUpkeepService(steps).refresh_git(ROOT), steps.journal) == (None, [("refresh_repository", ROOT)])


@pytest.mark.parametrize("failure", [
    pytest.param(WorkflowStepError(FETCH_FAILED), id="a git failure propagates"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"),
                 id="a busy lock propagates"),
])
def test_a_failed_or_busy_refresh_propagates(failure):
    steps = FakeWorkflowSteps(refreshed=failure)

    with pytest.raises(type(failure)) as raised:
        RepositoryUpkeepService(steps).refresh_git(ROOT)

    assert (raised.value is failure, steps.journal) == (True, [("refresh_repository", ROOT)])


def test_a_relative_root_asks_nothing():
    steps = FakeWorkflowSteps()

    with pytest.raises(ValueError, match="absolute root") as raised:
        RepositoryUpkeepService(steps).refresh_git(Path("repo"))

    assert (str(raised.value), steps.journal) == ("refresh_git needs an absolute root, got PosixPath('repo')", [])


def test_a_stale_story_is_rerolled_done_through_its_anchor():
    steps = FakeWorkflowSteps()

    warnings = RepositoryUpkeepService(steps).reroll_stale_stories(a_stale_milestone(), ROOT)

    assert (warnings, steps.journal) == (
        [], [("set_card_status", ROOT, a_plan_id(12), "done"), ("set_card_status", ROOT, a_plan_id(21), "done")],
    )


def test_a_failed_reroll_is_a_warning_naming_the_story_and_its_anchor_and_the_next_story_is_rerolled():
    steps = FakeWorkflowSteps(status_failures={a_plan_id(12): CardStatusError("board is down")})

    warnings = RepositoryUpkeepService(steps).reroll_stale_stories(a_stale_milestone(), ROOT)

    assert (warnings, steps.journal) == (
        [f"could not re-roll stale story {a_plan_id(1)} through subtask {a_plan_id(12)}: board is down"],
        [("set_card_status", ROOT, a_plan_id(12), "done"), ("set_card_status", ROOT, a_plan_id(21), "done")],
    )


def test_a_failure_that_is_not_the_boards_propagates():
    bug = RuntimeError("not the board")
    steps = FakeWorkflowSteps(status_failures={a_plan_id(12): bug})

    with pytest.raises(RuntimeError) as raised:
        RepositoryUpkeepService(steps).reroll_stale_stories(a_stale_milestone(), ROOT)

    assert (raised.value is bug, steps.journal) == (True, [("set_card_status", ROOT, a_plan_id(12), "done")])


def test_a_status_write_the_board_fails_raises_card_status_error():
    w = wired(cards=[CardSeed("M")])

    with pytest.raises(CardStatusError, match="no card, issue, or document with id nope") as raised:
        w.app.ports.runs.steps.set_card_status(w.repository, "nope", "done")

    assert str(raised.value) == "no card, issue, or document with id nope"
