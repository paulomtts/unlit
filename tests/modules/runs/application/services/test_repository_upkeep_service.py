from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import CardSeed, Wired, a_repository, git, wired
from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import CardStatusError, WorkflowStepError

ORIGIN = SANDBOX / "origin.git"
MISSING = a_card_uuid("ffffffff")
STALE_BOARD = [
    CardSeed("1", status="in_progress"),
    CardSeed("11", parent="1", status="done"),
    CardSeed("12", parent="1", status="done"),
    CardSeed("2"),
    CardSeed("21", parent="2", status="done"),
    CardSeed("3", status="done"),
    CardSeed("31", parent="3", status="done"),
]


def a_stale_milestone(ids: dict[str, str], anchor_of_story_1: str | None = None) -> list[StoryPlan]:
    return [
        a_story_plan(ids["1"], status="in_progress", subtasks=[
            a_subtask_plan(ids["11"], "done"), a_subtask_plan(anchor_of_story_1 or ids["12"], "done"),
        ]),
        a_story_plan(ids["2"], subtasks=[a_subtask_plan(ids["21"], "done")]),
        a_story_plan(ids["3"], status="done", subtasks=[a_subtask_plan(ids["31"], "done")]),
    ]


def an_upkeep(w: Wired) -> RepositoryUpkeepService:
    return RepositoryUpkeepService(w.app.ports.runs.steps)


def test_refresh_git_refreshes_the_repository_once():
    a_repository()
    git(REPO, "clone", "-q", "--bare", str(REPO), str(ORIGIN))
    git(REPO, "remote", "add", "origin", str(ORIGIN))
    git(ORIGIN, "branch", "fresh", "main")
    w = wired()

    refreshed = an_upkeep(w).refresh_git(REPO)

    assert (refreshed, git(REPO, "rev-parse", "refs/remotes/origin/fresh")) == (None, git(ORIGIN, "rev-parse", "fresh"))


@pytest.mark.parametrize("origin", [
    pytest.param(SANDBOX / "missing.git", id="a git failure propagates"),
])
def test_a_failed_or_busy_refresh_propagates(origin):
    a_repository()
    git(REPO, "remote", "add", "origin", str(origin))

    with pytest.raises(WorkflowStepError, match=r"fetch', 'origin'") as raised:
        an_upkeep(wired()).refresh_git(REPO)

    assert str(origin) in str(raised.value)


def test_a_relative_root_asks_nothing():
    with pytest.raises(ValueError, match="absolute root") as raised:
        an_upkeep(wired()).refresh_git(Path("repo"))

    assert str(raised.value) == "refresh_git needs an absolute root, got PosixPath('repo')"


def test_a_stale_story_is_rerolled_done_through_its_anchor():
    w = wired(cards=STALE_BOARD)

    warnings = an_upkeep(w).reroll_stale_stories(a_stale_milestone(dict(w.ids)), REPO)

    assert (warnings, w.statuses()) == (
        [], {"1": "done", "11": "done", "12": "done", "2": "done", "21": "done", "3": "done", "31": "done"},
    )


def test_a_failed_reroll_is_a_warning_naming_the_story_and_its_anchor_and_the_next_story_is_rerolled():
    w = wired(cards=STALE_BOARD)

    warnings = an_upkeep(w).reroll_stale_stories(a_stale_milestone(dict(w.ids), MISSING), REPO)

    statuses = w.statuses()
    assert (warnings, statuses["1"], statuses["2"]) == (
        [
            f"could not re-roll stale story {w.ids['1']} through subtask {MISSING}: "
            f"no card, issue, or document with id {MISSING}",
        ],
        "in_progress",
        "done",
    )


def test_a_status_write_the_board_fails_raises_card_status_error():
    w = wired(cards=[CardSeed("M")])

    with pytest.raises(CardStatusError, match="no card, issue, or document with id nope") as raised:
        w.app.ports.runs.steps.set_card_status(w.repository, "nope", "done")

    assert str(raised.value) == "no card, issue, or document with id nope"


def test_reopen_stories_writes_each_and_rolls_the_milestone_up():
    w = wired(cards=[
        CardSeed("M", status="done"),
        CardSeed("1", parent="M", status="done"),
        CardSeed("11", parent="1", status="done"),
        CardSeed("2", parent="M", status="done"),
        CardSeed("21", parent="2", status="done"),
    ])

    warnings = an_upkeep(w).reopen_stories([w.ids["1"], w.ids["2"]], REPO)

    assert (warnings, w.statuses()) == (
        [], {"M": "in_progress", "1": "in_progress", "11": "done", "2": "in_progress", "21": "done"},
    )


def test_a_refused_write_is_a_warning():
    w = wired(cards=[CardSeed("M", status="done"), CardSeed("1", parent="M", status="done")])

    warnings = an_upkeep(w).reopen_stories([MISSING, w.ids["1"]], REPO)

    assert (warnings, w.statuses()["1"]) == (
        [f"could not open story {MISSING} again: no card, issue, or document with id {MISSING}"], "in_progress",
    )
