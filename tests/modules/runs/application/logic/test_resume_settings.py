from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.resume_settings import refuse_unbounded_run, with_resume_settings
from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run, RunConfig

MILESTONE = Run(
    id="r3",
    workflow="milestone",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    milestone_id="m3",
    config=RunConfig(max_concurrent_stories=3, max_limit_wait_hours=0.0, verify=["uv run pytest"], launcher="bwrap"),
)
BOARD_MILESTONE = MILESTONE.model_copy(update={"id": "r4", "branch_prefix": "sprint9"})
CARD = Run(
    id="r1", workflow="task", repo_dir=Path("/repo"), base_branch="main", branch_prefix="m3", status="stopped",
)
STORY = Run(
    id="r2",
    workflow="milestone",
    repo_dir=Path("/repo"),
    base_branch="main",
    branch_prefix="m3",
    status="stopped",
    milestone_id="m3",
    config=RunConfig(story_id="s1"),
)


def recorded_with(run: Run, **config: object) -> Run:
    return run.model_copy(update={"config": run.config.model_copy(update=config)})


def test_no_value_given_answers_the_run_itself():
    assert with_resume_settings(MILESTONE, max_concurrent=None, max_limit_wait_hours=None) is MILESTONE


def test_the_given_values_replace_the_recorded_ones_and_the_run_is_not_changed():
    answer = with_resume_settings(MILESTONE, max_concurrent=4, max_limit_wait_hours=8.0)

    assert (
        answer.config.max_concurrent_stories,
        answer.config.max_limit_wait_hours,
        MILESTONE.config.max_concurrent_stories,
        MILESTONE.config.max_limit_wait_hours,
        answer,
    ) == (4, 8.0, 3, 0.0, recorded_with(MILESTONE, max_concurrent_stories=4, max_limit_wait_hours=8.0))


@pytest.mark.parametrize("max_concurrent, max_limit_wait_hours, bounds", [
    pytest.param(4, None, (4, 0.0), id="only the concurrency"),
    pytest.param(None, 8.0, (3, 8.0), id="only the wait"),
])
def test_one_value_given_keeps_the_other_recorded_one(max_concurrent, max_limit_wait_hours, bounds):
    answer = with_resume_settings(MILESTONE, max_concurrent=max_concurrent, max_limit_wait_hours=max_limit_wait_hours)

    assert ((answer.config.max_concurrent_stories, answer.config.max_limit_wait_hours), answer.config.verify) == (
        bounds, ["uv run pytest"],
    )


@pytest.mark.parametrize("run, drives", [
    pytest.param(CARD, "one card", id="a card run"),
    pytest.param(STORY, "one story", id="a story run"),
])
def test_a_run_of_one_card_or_story_refuses_a_concurrency(run, drives):
    with pytest.raises(RunFlagError) as caught:
        refuse_unbounded_run(run, 4)

    assert (caught.value.option, caught.value.message) == (
        "'--max-concurrent'", f"applies only to a milestone run; run {run.id} drives {drives}",
    )


@pytest.mark.parametrize("run, max_concurrent", [
    pytest.param(MILESTONE, 4, id="a milestone run"),
    pytest.param(BOARD_MILESTONE, 4, id="a board-started milestone run"),
    pytest.param(CARD, None, id="a card run with no value"),
    pytest.param(STORY, None, id="a story run with no value"),
])
def test_a_milestone_run_and_no_value_are_not_refused(run, max_concurrent):
    assert refuse_unbounded_run(run, max_concurrent) is None
