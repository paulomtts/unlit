from pathlib import Path

import pytest

from tests.fakes.fake_run_records import NO_RUN, FakeRunRecords
from tests.modules.runs.builders import (
    a_checkpoint,
    a_milestone_run,
    a_phase_run,
    a_plan_id,
    a_resume_census,
    a_run,
    a_story_run,
    a_subtask_run,
    an_attempt,
)
from unlit.modules.runs.application.logic.open_cards import open_cards
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, UnknownRunError
from unlit.modules.runs.domain.resume import OpenCard

ROOT = Path("/repo")
RUN_ID = "20260924T120000Z-00000009"
CHECKPOINT_RUN = "r1"
"""The run the builders' checkpoints are saved under."""
DIGESTS = {"task": "task-digest", "integrate": "integrate-digest"}
RESOLVER_C = f"base-{a_plan_id(3)}"
CHANGED = "workflow changed since checkpoint"
RELAUNCH = "start new work with unlit run --milestone"


def the_open_cards() -> list[OpenCard]:
    return open_cards(a_resume_census(), branch_prefix="m3", base_branch="main")


def test_a_resumable_milestone_run_is_the_recorded_run():
    run = a_milestone_run(RUN_ID)
    records = FakeRunRecords(settled=True, caller_holds=True, runs={RUN_ID: run})

    assert (MilestoneResumeService(records).resumable_milestone_run(RUN_ID, ROOT) is run, records.journal) == (True, [])


def test_a_run_the_records_do_not_hold_is_an_unknown_run():
    records = FakeRunRecords(settled=True, caller_holds=True, runs={RUN_ID: a_milestone_run(RUN_ID)})

    with pytest.raises(UnknownRunError) as raised:
        MilestoneResumeService(records).resumable_milestone_run("20260924T120000Z-00000008", ROOT)

    assert (str(raised.value), raised.value.run_id, raised.value.root, records.journal) == (
        "run '20260924T120000Z-00000008' is not in the projection for /repo (`unlit runs` lists the ones that are)",
        "20260924T120000Z-00000008", ROOT, [],
    )


def test_each_open_card_resumes_from_its_newest_row_or_the_turn_it_failed_in():
    failed = a_checkpoint(a_plan_id(12), 2, "turn", phase="review")
    parked = a_checkpoint(a_plan_id(13), 4, "parked", phase="validate_spec")
    resolver = a_checkpoint(RESOLVER_C, 7, "parked", phase="verify", workflow="integrate", digest="integrate-digest")
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[
        a_checkpoint(a_plan_id(12), 1, "turn", phase="implement"),
        failed,
        a_checkpoint(a_plan_id(12), 3, "escalated"),
        parked,
        a_checkpoint(a_plan_id(21), 5, "turn", phase="plan"),
        a_checkpoint(a_plan_id(21), 6, "done", digest="saved-under-another-task"),
        resolver,
    ])

    found = MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), DIGESTS)

    assert (found, list(found), records.journal) == (
        {a_plan_id(12): failed, a_plan_id(13): parked, RESOLVER_C: resolver},
        [a_plan_id(12), a_plan_id(13), RESOLVER_C],
        [],
    )


def test_a_subtask_saved_under_another_task_digest_refuses_naming_the_card_and_both_digests():
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[
        a_checkpoint(a_plan_id(13), 1, "parked", phase="plan", digest="saved-under-another-task"),
    ])

    with pytest.raises(CheckpointMismatchError) as raised:
        MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), DIGESTS)

    assert str(raised.value) == (
        f"{CHANGED}: checkpoint #1 of card {a_plan_id(13)} in run 'r1' was saved under digest saved-under-another-task,"
        f" but workflow 'task' now has digest task-digest; {RELAUNCH}"
    )


def test_a_resolver_is_judged_against_the_integrate_digest_not_the_task_digest():
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[a_checkpoint(RESOLVER_C, 1, "parked", phase="verify")])

    with pytest.raises(CheckpointMismatchError) as raised:
        MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), DIGESTS)

    assert str(raised.value) == (
        f"{CHANGED}: checkpoint #1 of card {RESOLVER_C} in run 'r1' was saved under digest task-digest,"
        f" but workflow 'integrate' now has digest integrate-digest; {RELAUNCH}"
    )


def test_an_escalation_with_no_turn_row_left_starts_the_card_fresh():
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[a_checkpoint(a_plan_id(31), 1, "escalated")])

    assert MilestoneResumeService(records).resume_point(CHECKPOINT_RUN, a_plan_id(31), "task", "task-digest") is None


def test_a_rewound_turn_under_another_digest_is_refused():
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[
        a_checkpoint(a_plan_id(12), 1, "turn", phase="review", digest="old-digest"),
        a_checkpoint(a_plan_id(12), 2, "escalated"),
    ])

    with pytest.raises(CheckpointMismatchError) as raised:
        MilestoneResumeService(records).resume_point(CHECKPOINT_RUN, a_plan_id(12), "task", "task-digest")

    assert str(raised.value) == (
        f"{CHANGED}: checkpoint #1 of card {a_plan_id(12)} in run 'r1' was saved under digest old-digest,"
        f" but workflow 'task' now has digest task-digest; {RELAUNCH}"
    )


def test_resume_point_reads_only_the_named_run():
    own_turn = a_checkpoint(a_plan_id(12), 1, "turn", phase="implement", run_id="r1")
    later_run_turn = a_checkpoint(a_plan_id(12), 2, "turn", phase="review", run_id="r2")
    own_escalated = a_checkpoint(a_plan_id(12), 3, "escalated", run_id="r1")
    later_run_done = a_checkpoint(a_plan_id(12), 4, "done", run_id="r2")
    records = FakeRunRecords(settled=True, caller_holds=True, checkpoints=[own_turn, later_run_turn, own_escalated, later_run_done])
    service = MilestoneResumeService(records)

    assert (
        service.resume_point("r1", a_plan_id(12), "task", "task-digest"),
        service.resume_point("r2", a_plan_id(12), "task", "task-digest"),
        service.resume_point("r3", a_plan_id(12), "task", "task-digest"),
    ) == (own_turn, None, None)


def test_a_held_run_checkpoint_read_outside_a_hold_is_refused():
    records = FakeRunRecords(settled=True, checkpoints=[a_checkpoint(a_plan_id(12), 1, "turn", phase="implement")])

    with pytest.raises(RecordsRefusedError) as raised:
        records.latest_checkpoint(a_plan_id(12))

    assert (raised.value.kind, raised.value.message, records.journal) == ("NoRunOpenError", NO_RUN, [])


def test_a_workflow_with_no_digest_is_refused_before_any_read():
    records = FakeRunRecords(
        settled=True, caller_holds=True, checkpoints=[a_checkpoint(a_plan_id(12), 1, "parked", phase="plan", digest="old-digest")],
    )

    with pytest.raises(ValueError, match="no digest given") as raised:
        MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), {"task": "task-digest"})

    assert str(raised.value) == "no digest given for workflow 'integrate'"


def test_reopening_marks_orphans_harness_error_and_open_rows_started():
    run = a_run([a_story_run("story-a", [
        a_subtask_run("a1", "done"),
        a_subtask_run("a2", "escalated", [a_phase_run("review", "started", [an_attempt(1, "started")])]),
        a_subtask_run("a3", "stopped"),
        a_subtask_run("a4", "started"),
        a_subtask_run("a5", "pending"),
        a_subtask_run("closed", "escalated"),
    ])])
    before = run.model_copy(deep=True)
    records = FakeRunRecords(settled=True, caller_holds=True)

    MilestoneResumeService(records).reopen_rows(run, {"a2", "a3", "a4", "a5"})

    assert records.journal == [
        ("record_attempt", "story-a", "a2", "review", an_attempt(1, "harness_error")),
        ("record_subtask", "story-a",
         a_subtask_run("a2", "started", [a_phase_run("review", "started", [an_attempt(1, "started")])])),
        ("record_subtask", "story-a", a_subtask_run("a3", "started")),
        ("record_subtask", "story-a", a_subtask_run("a4", "started")),
    ]
    assert run == before
