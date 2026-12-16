"""Use case: an agent phase that finished before a crash is adopted on resume instead of dispatched again, exactly once,
on the real controller over the edge fakes, in a held run whose head is recorded."""

import dataclasses
import json

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    GREEN,
    PLAN_PATH,
    STORY,
    TASK_AGENT_ROLES,
    Crash,
    Kept,
    agent_rows,
    attempt_statuses,
    crash,
    head_seq,
    headed,
    roles,
    saved,
    steps_after,
    summary,
    task_plays,
    tasking,
    turn_phase,
    walk,
)
from tests.modules.workflow.application.wired import WT
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.adoption import reused_warning
from unlit.modules.workflow.contract import Adoption, SavedCheckpoint
from unlit.modules.workflow.domain.dispatch import RESULT_NAME

SPEC_FLOOR = Adoption("spec", 0, "run-1", 0)
KILLED_AT_VALIDATE_SPEC = {"validate_spec": [Acts(crash), Passes()]}


def with_floor(checkpoint: SavedCheckpoint, floor: Adoption | None) -> SavedCheckpoint:
    """`checkpoint`, its floor replaced by `floor`."""
    return dataclasses.replace(checkpoint, checkpoint=dataclasses.replace(checkpoint.checkpoint, floor=floor))


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def kept_at_spec(**given):
    """A walk whose `spec` launch is kept and whose `validate_spec` launch dies once, its run's head recorded, and the
    capture: the spec turn is `kept.saved[0]` once the walk has died."""
    kept = Kept()
    w = tasking(plays={"spec": [Acts(kept)], **KILLED_AT_VALIDATE_SPEC}, **given)
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    return w, kept


def test_a_crash_after_the_dispatch_returned_adopts_on_resume():
    w, kept = kept_at_spec()

    result, run = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    reused = json.loads((run.folder / CARD_ID / "spec.1" / RESULT_NAME).read_text(encoding="utf-8"))
    assert (turn_phase(kept.saved[0]), kept.saved[0].checkpoint.floor) == ("spec", SPEC_FLOOR)
    assert (found.status, found.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert (roles(w).count("spec_author"), found.results["spec"]) == (1, reused)


def test_a_crash_after_the_done_row_does_not_dispatch_again():
    w, kept = kept_at_spec()
    rows = agent_rows(w, "spec")

    result, _ = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    assert rows == ["started", "done"]
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_crash_after_the_last_agent_phase_adopts_and_the_walk_completes():
    kept = Kept()
    w = tasking(plays={"review": [Acts(kept, task_plays()["review"][0])]}, commands=[(["uv"], Crash())])
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=kept.saved[0])

    found = summary(result)
    assert (found.status, found.warnings) == ("done", [reused_warning("review", 1, "run-1")])
    assert (roles(w).count("reviewer"), steps_after(w, mark)) == (1, ["verify", "mark_done"])


def test_a_second_crash_before_the_adopted_phase_finishes_still_adopts():
    w, kept = kept_at_spec()
    walk(w, resume_from=kept.saved[0], stop=triggered())
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    found = summary(result)
    assert (parked.checkpoint.reason, turn_phase(parked), parked.checkpoint.floor) == ("parked", "spec", SPEC_FLOOR)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_relaunch_adopts_once_from_the_earlier_run():
    w, kept = kept_at_spec()
    headed(w, "run-2")

    result, _ = walk(w, run_id="run-2", resume_from=kept.saved[0])

    found = summary(result)
    assert (found.status, found.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert (agent_rows(w, "spec", "run-2"), attempt_statuses(w, "spec", "run-2")) == (["done"], [])
    assert roles(w).count("spec_author") == 1


def test_a_damaged_result_is_declined_and_dispatched_again():
    w, kept = kept_at_spec()
    (w.app.ports.harness.run_folders.run_folder("run-1") / CARD_ID / "spec.1" / RESULT_NAME).write_bytes(b"not json")

    result, _ = walk(w, resume_from=kept.saved[0])

    [warning] = summary(result).warnings
    assert (summary(result).status, roles(w).count("spec_author")) == ("done", 2)
    assert warning.startswith("phase 'spec': attempt 1 of run run-1 was not reused (")
    assert warning.endswith("); dispatching again")


def test_a_step_caught_in_the_window_runs_again():
    w = tasking(commands=[(["uv"], Crash())])
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (turn_phase(killed), killed.checkpoint.floor) == ("verify", None)
    assert (summary(result).status, steps_after(w, mark)[0]) == ("done", "verify")
    assert roles(w) == list(TASK_AGENT_ROLES)


def test_a_carried_adoption_does_not_outlive_a_step_head():
    stop = StopSignal()
    w = tasking(plays={"explore": [Passes(), Acts(lambda: stop.trigger(STORY))]})
    headed(w)
    walk(w)
    (WT / PLAN_PATH).unlink()
    headed(w, "run-2")
    walk(w, run_id="run-2", stop=stop)
    parked = saved(w, "run-2")

    result, _ = walk(w, run_id="run-2", resume_from=with_floor(parked, SPEC_FLOOR))

    found = summary(result)
    assert turn_phase(parked) == "mark_in_progress"
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_crash_mid_dispatch_dispatches_again():
    w = tasking(plays={"spec": [Acts(crash), Passes()]})
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    attempts = attempt_statuses(w, "spec")

    result, _ = walk(w, resume_from=killed)

    found = summary(result)
    assert (killed.checkpoint.floor, attempts) == (SPEC_FLOOR, ["started"])
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again():
    kept = Kept(run_id="run-2")
    w = tasking(plays={"spec": [Acts(crash), Acts(kept)], **KILLED_AT_VALIDATE_SPEC})
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    headed(w, "run-2")
    with pytest.raises(Crash):
        walk(w, run_id="run-2", resume_from=saved(w))

    result, _ = walk(w, run_id="run-2", resume_from=kept.saved[0])

    found = summary(result)
    assert kept.saved[0].checkpoint.floor == Adoption("spec", 0, "run-2", 0)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-2")], 2)


def test_a_looped_phase_dispatches_every_iteration_and_is_never_adopted():
    w = tasking(plays={
        "validate_spec": [Answers({"blockers": True, "reason": "the spec skips the read shim"}), Passes()],
        "spec": [Passes(), Acts(crash), Passes()],
    })
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=killed)

    found = summary(result)
    assert killed.checkpoint.floor == Adoption("spec", 1, "run-1", 1)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 3)


def test_a_checkpoint_with_no_floor_dispatches_again():
    w, kept = kept_at_spec()

    result, _ = walk(w, resume_from=with_floor(kept.saved[0], None))

    found = summary(result)
    assert (found.status, found.warnings, roles(w).count("spec_author")) == ("done", [], 2)


def test_a_floorless_record_is_saved_again_with_a_fresh_floor():
    kept = Kept()
    w = tasking(plays={"spec": [Acts(kept), Acts(kept)], **KILLED_AT_VALIDATE_SPEC})
    kept.w = w
    headed(w)
    with pytest.raises(Crash):
        walk(w)

    result, _ = walk(w, resume_from=with_floor(kept.saved[0], None))

    assert summary(result).status == "done"
    assert kept.saved[1].checkpoint.floor == Adoption("spec", 0, "run-1", 1)


def test_a_parked_walk_dispatches_the_next_phase_once():
    stop = StopSignal()
    w = tasking(plays={"spec": [Acts(lambda: stop.trigger(STORY))]})
    headed(w)
    parked_result, _ = walk(w, stop=stop)
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    found = summary(result)
    assert (summary(parked_result).before_phase, parked.checkpoint.floor) == (
        "validate_spec", Adoption("validate_spec", 0, "run-1", 0))
    assert (found.status, found.warnings) == ("done", [])
    assert (roles(w).count("spec_critic"), roles(w).count("spec_author")) == (1, 1)


def test_a_mismatched_adoption_is_discarded():
    w = tasking(plays=KILLED_AT_VALIDATE_SPEC)
    headed(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=with_floor(killed, SPEC_FLOOR))

    found = summary(result)
    assert turn_phase(killed) == "validate_spec"
    assert (found.status, found.warnings, roles(w).count("spec_critic")) == ("done", [], 2)
