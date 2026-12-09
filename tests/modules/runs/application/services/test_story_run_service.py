import pytest

from tests.modules.runs.application.services.board_seeds import MILESTONE, PREFIX, seed_story
from tests.modules.runs.application.services.story_rig import (
    A1,
    A1_BRANCH,
    A2,
    A2_BRANCH,
    B1,
    B1_BRANCH,
    RECORDS,
    RUN_ID,
    TOKEN,
    A,
    B,
    a_bare_rig,
    a_rig,
    post,
    run_end,
    started_run,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.runs.application.logic.comments import compose_canceled
from unlit.modules.runs.domain.errors import StoryBlockedError
from unlit.modules.runs.domain.models import CheckConfig, RunConfig
from unlit.modules.runs.domain.steps import SubtaskDrive

FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}


def cancelling(stop: StopSignal) -> SubtaskDrive:
    stop.request("cancel")
    return SubtaskDrive("stopped", before_phase="implement")


def test_a_preflight_refusal_propagates_with_nothing_held_or_driven():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1)
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[A])

    with pytest.raises(StoryBlockedError):
        rig.run_story(B)

    assert (rig.journal, rig.built, rig.outbox.calls) == ([], [], [])


def test_only_the_selected_storys_subtasks_are_driven_in_order_each_on_the_one_before():
    rig = a_rig()

    rig.run_story()

    drives = rig.driven()
    written = {entry[1].card_id for entry in rig.journal if entry[0] == "record_story"} | {
        entry[2].card_id for entry in rig.journal if entry[0] == "record_subtask"
    }
    assert (
        [entry[1] for entry in drives], [entry[2] for entry in drives], [entry[3].base_branch for entry in drives],
        written,
    ) == ([A1, A2], [A, A], ["main", A1_BRANCH], {A, A1, A2})


def test_a_clean_story_run_reports_and_records_a_milestone_run_without_integrate():
    rig = a_rig()

    report = rig.run_story()

    runs = rig.runs()
    assert list(report.items()) == [
        ("done", True),
        ("run_id", RUN_ID),
        ("levels", [{"level": 0, "stories": [A]}]),
        ("completed", [A1, A2]),
        ("tips", [{"story": A, "tip": A2_BRANCH}]),
        ("warnings", []),
    ]
    assert (runs[0], runs[-1], rig.statuses(), rig.journal[-1]) == (
        started_run(),
        started_run().model_copy(update={"status": "done"}),
        {"run": "done", A: "done", A1: "done", A2: "done"},
        ("release", TOKEN),
    )


@pytest.mark.parametrize("story_status, subtask_status, tips", [
    pytest.param("todo", "done", [{"story": A, "tip": A2_BRANCH}], id="finished"),
    pytest.param("canceled", "todo", [], id="out-of-play"),
])
def test_a_story_with_nothing_to_run_drives_nothing_and_is_recorded_done(story_status, subtask_status, tips):
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status=story_status, subtask_status=subtask_status)

    report = rig.run_story()

    final = rig.runs()[-1]
    assert (
        report["done"], report["levels"], report["completed"], report["tips"], rig.driven(), final.status,
        final.config.story_id,
    ) == (True, [], [], tips, [], "done", A)


def test_behind_a_done_blocker_the_report_names_only_its_own_story_and_roots_on_the_blockers_tip():
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[A])
    rig.steps.refs[f"refs/heads/{A2_BRANCH}"] = True

    report = rig.run_story(B)

    drives = rig.driven()
    assert (
        [entry[1] for entry in drives], drives[0][3].base_branch, report["levels"], report["tips"], report["completed"],
    ) == ([B1], A2_BRANCH, [{"level": 0, "stories": [B]}], [{"story": B, "tip": B1_BRANCH}], [B1])


def test_a_cancel_during_the_first_subtask_records_canceled_and_comments_the_parked_subtask():
    rig = a_rig()
    rig.driver.drives[A1] = cancelling

    report = rig.run_story()

    expected = {
        "canceled": True,
        "run_id": RUN_ID,
        "stopped": [{"story": A, "subtask": A1, "before_phase": "implement"}],
        "completed": [],
        "pending": [],
        "warnings": [],
    }
    cancel = compose_canceled(
        run_id=RUN_ID, card_id=A1, before_phase="implement", branch=A1_BRANCH,
        relaunch=f"unlit run --story {A} --branch-prefix {PREFIX} --base-branch main",
    )
    assert (list(report.items()), [entry[1] for entry in rig.driven()], rig.statuses(), rig.posts()) == (
        list(expected.items()),
        [A1],
        {"run": "canceled", A: "stopped", A1: "stopped", A2: "pending"},
        [post(cancel), post(run_end(expected, story_id=A))],
    )


@pytest.mark.parametrize("overrides, config", [
    pytest.param({}, RunConfig(max_concurrent_stories=1, story_id=A), id="defaults"),
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(max_concurrent_stories=1, story_id=A, launcher="bwrap", isolation_warning=FALLBACK_WARNING),
                 id="launcher-and-warning"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(max_concurrent_stories=1, story_id=A, harness_timeout=600.0,
                           harness_timeouts={"review": 900.0}),
                 id="harness-timeouts"),
    pytest.param({"max_limit_wait_hours": 6.0},
                 RunConfig(max_concurrent_stories=1, story_id=A, max_limit_wait_hours=6.0), id="max-limit-wait"),
    pytest.param({"checks": CHECK}, RunConfig(max_concurrent_stories=1, story_id=A, check=CHECK), id="checker"),
    pytest.param({"task_edits": EDITS}, RunConfig(max_concurrent_stories=1, story_id=A, task_edits=EDITS),
                 id="task-edits"),
])
def test_the_supervisor_is_built_once_from_the_recorded_started_run_row(overrides, config):
    rig = a_rig()

    rig.run_story(**overrides)

    assert (rig.built, rig.names(RECORDS)[:7]) == (
        [started_run(config=config)],
        ["hold", "record_run", "record_story", "record_subtask", "record_subtask", "supervisors", "controlled"],
    )


def test_commands_given_as_a_list_reach_the_lanes_as_a_tuple_and_the_run_row_as_a_list():
    rig = a_rig()

    rig.run_story(commands=["pytest", "ruff check"], allow_no_verification=True)

    drives = rig.driven()
    assert ([entry[5] for entry in drives], [entry[6] for entry in drives], rig.built[0].config.verify) == (
        [("pytest", "ruff check"), ("pytest", "ruff check")], [True, True], ["pytest", "ruff check"],
    )
