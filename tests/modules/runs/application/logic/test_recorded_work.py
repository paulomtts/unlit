import pytest

from tests.modules.runs.builders import a_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.recorded_work import recorded_work
from unlit.modules.runs.domain.census import RecordedWork
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, INTEGRATE_STORY_ID
from unlit.modules.runs.domain.models import SubtaskRun


def a_row(card_id: str, status: str, base_branch: str = "main") -> SubtaskRun:
    return a_subtask_run(card_id, status).model_copy(update={"base_branch": base_branch})


@pytest.mark.parametrize("stories, expected", [
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "started", "m1/task-t1"),
                            a_row("t3", "failed", "m1/task-t2")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="done_rows_only",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]),
         a_story_run(INTEGRATE_STORY_ID, [a_row("s1", "done"), a_row(CHECK_CARD_ID, "done")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="the_integrate_story_is_left_out",
    ),
    pytest.param(
        [],
        RecordedWork(branches={}, kept=frozenset(), stories=frozenset()),
        id="a_run_with_no_rows",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "done"), a_row("t3", "done", "m1/task-t2"),
                            a_row("t4", "started")])],
        RecordedWork(branches={"t1": "m1/task-t1", "t2": "m1/task-t2", "t3": "m1/task-t3"}, kept=frozenset({"t3"}),
                     stories=frozenset({"s1"})),
        id="two_done_rows_on_one_base_are_not_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]), a_story_run("s2", [a_row("t2", "done")])],
        RecordedWork(branches={"t1": "m1/task-t1", "t2": "m1/task-t2"}, kept=frozenset({"t1", "t2"}),
                     stories=frozenset({"s1", "s2"})),
        id="the_same_base_in_two_stories_is_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done")]), a_story_run("s2", [a_row("t2", "pending")]),
         a_story_run("s3", [])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1", "s2", "s3"})),
        id="a_story_with_no_done_row_is_in_stories",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "pending"), a_row("t3", "started"),
                            a_row("t4", "failed"), a_row("t5", "escalated"), a_row("t6", "stopped"),
                            a_row("t7", "canceled")])],
        RecordedWork(branches={"t1": "m1/task-t1"}, kept=frozenset({"t1"}), stories=frozenset({"s1"})),
        id="a_done_row_sharing_its_base_with_unfinished_rows_is_kept",
    ),
    pytest.param(
        [a_story_run("s1", [a_row("t1", "done"), a_row("t2", "failed", "m1/task-t1")]).model_copy(
            update={"status": "done"}),
         a_story_run("s2", [a_row("t3", "done")]).model_copy(update={"status": "failed"})],
        RecordedWork(branches={"t1": "m1/task-t1", "t3": "m1/task-t3"}, kept=frozenset({"t1", "t3"}),
                     stories=frozenset({"s1", "s2"})),
        id="the_story_status_does_not_count",
    ),
])
def test_recorded_work_reads_what_the_run_built(stories, expected):
    result = recorded_work(a_run(stories))

    assert result == expected
    assert type(result.kept) is frozenset
    assert type(result.stories) is frozenset


def test_recorded_work_does_not_change_the_run():
    run = a_run([a_story_run("s1", [a_row("t1", "done"), a_row("t2", "done")]),
                 a_story_run(INTEGRATE_STORY_ID, [a_row("s1", "done")])])
    before = run.model_copy(deep=True)

    recorded_work(run)

    assert run == before
