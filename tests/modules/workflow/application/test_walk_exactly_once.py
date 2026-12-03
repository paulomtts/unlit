"""Use case: an agent phase that finished before a crash is adopted on resume instead of dispatched again, exactly once."""

import dataclasses
import json
from pathlib import Path

import pytest

from tests.modules.workflow.walk_rig import (
    CARD_ID,
    CLEAN,
    CLEAN_END,
    OTHER_RUN,
    PLAN_PATH,
    RUN,
    STORY,
    WT,
    Crash,
    Faults,
    Rig,
    criticised,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.application.logic.adoption import reused_warning
from unlit.modules.workflow.contract import Adoption
from unlit.modules.workflow.domain.checkpoint import NextTurn
from unlit.modules.workflow.domain.dispatch import RESULT_NAME

BEFORE_VALIDATE_SPEC = 6
BEFORE_SPEC = 5
BEFORE_PLAN = 7
BEFORE_VERIFY = 13
SPEC_FLOOR = Adoption("spec", 0, "run-1", 0)


def crashing_at(save: int) -> Faults:
    """The walk dies at its `save`-th checkpoint save, before the turn it would save runs."""
    return Faults(checkpoint={save: Crash()})


def crashed(rig: Rig, faults: Faults = Faults(), **changes):
    """Walk `rig` until it dies; the walk that died."""
    with pytest.raises(Crash):
        rig.walk(faults=faults, **changes)
    return rig.last


def with_floor(walked, floor: Adoption | None):
    """`walked`'s latest checkpoint, its floor replaced by `floor`."""
    saved = walked.latest()
    return dataclasses.replace(saved, checkpoint=dataclasses.replace(saved.checkpoint, floor=floor))


def stop_on_launch(stop: StopSignal):
    def trigger() -> None:
        stop.trigger(STORY)

    return trigger


def test_a_crash_after_the_dispatch_returned_adopts_on_resume():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))

    resumed = rig.walk(resume_from=died.latest())

    assert (NextTurn.of(died.latest().checkpoint.agent).phase, died.latest().checkpoint.floor) == ("spec", SPEC_FLOOR)
    assert (resumed.summary.status, resumed.summary.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert (rig.launcher.count("spec_author"), resumed.summary.results["spec"]) == (1, json.loads(CLEAN["spec_author"]))


def test_a_crash_after_the_done_row_does_not_dispatch_again():
    rig = Rig()
    died = crashed(rig, Faults(after_agent={("spec", "done"): Crash()}))

    resumed = rig.walk(resume_from=died.latest())

    assert (died.latest().checkpoint.floor, died.agent_phases[-1]) == (SPEC_FLOOR, ("spec", "done"))
    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_crash_after_the_last_agent_phase_adopts_and_the_walk_completes():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VERIFY))

    resumed = rig.walk(resume_from=died.latest())

    assert (resumed.summary.status, resumed.summary.warnings) == ("done", [reused_warning("review", 1, "run-1")])
    assert (rig.launcher.count("reviewer"), resumed.step_names()) == (1, ["verify", "mark_done"])


def test_a_second_crash_before_the_adopted_phase_finishes_still_adopts():
    rig = Rig()
    first = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))
    second = crashed(rig, crashing_at(2), resume_from=first.latest())

    third = rig.walk(resume_from=second.latest())

    assert (second.checkpoints[0].floor, second.latest().checkpoint.floor) == (SPEC_FLOOR, SPEC_FLOOR)
    assert (third.summary.status, third.summary.warnings, rig.launcher.count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-1")], 1)


def test_a_relaunch_adopts_once_from_the_earlier_run():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))

    relaunched = rig.walk(run=OTHER_RUN, resume_from=died.latest())

    assert (relaunched.summary.status, relaunched.summary.warnings) == ("done", [reused_warning("spec", 1, "run-1")])
    assert [row for row in relaunched.agent_phases if row[0] == "spec"] == [("spec", "done")]
    assert [name for name, _ in relaunched.attempts if name == "spec"] == []
    assert rig.launcher.count("spec_author") == 1


def test_an_adoption_whose_record_fails_escalates_at_the_phase():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))

    resumed = rig.walk(resume_from=died.latest(), faults=Faults(agent={("spec", "done"): RuntimeError("journal vanished")}))

    summary = resumed.summary
    assert (summary.status, summary.failed_phase, summary.detail) == ("escalated", "spec", "RuntimeError: journal vanished")
    assert (rig.launcher.count("spec_author"), resumed.reasons()[-1]) == (1, "escalated")


def test_a_damaged_result_is_declined_and_dispatched_again():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))
    rig.dispatch_files.files[RUN.folder / CARD_ID / "spec.1" / RESULT_NAME] = b"not json"

    resumed = rig.walk(resume_from=died.latest())

    [warning] = resumed.summary.warnings
    assert (resumed.summary.status, rig.launcher.count("spec_author")) == ("done", 2)
    assert warning.startswith("phase 'spec': attempt 1 of run run-1 was not reused (")
    assert warning.endswith("); dispatching again")


def test_a_step_caught_in_the_window_runs_again():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_SPEC))

    resumed = rig.walk(resume_from=died.latest())

    assert (NextTurn.of(died.latest().checkpoint.agent).phase, died.latest().checkpoint.floor) == ("plan_check", None)
    assert (resumed.summary.status, resumed.step_names()[0]) == ("done", "plan_check")
    assert rig.launcher.launched() == ["explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder",
                                       "reviewer"]


def test_a_carried_adoption_does_not_outlive_a_step_head():
    rig = Rig()
    rig.walk()
    del rig.files.files[Path(WT) / PLAN_PATH]
    died = crashed(rig, crashing_at(BEFORE_SPEC), run=OTHER_RUN)

    resumed = rig.walk(run=OTHER_RUN, resume_from=with_floor(died, SPEC_FLOOR))

    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_author")) == ("done", [], 2)


def test_a_crash_mid_dispatch_dispatches_again():
    rig = Rig(ends={"spec_author": [Crash(), CLEAN_END]})
    died = crashed(rig)

    resumed = rig.walk(resume_from=died.latest())

    assert died.latest().checkpoint.floor == SPEC_FLOOR
    assert [attempt.status for name, attempt in died.attempts if name == "spec"] == ["started"]
    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_author")) == ("done", [], 2)


def test_a_phase_finished_in_the_relaunch_is_adopted_from_it_not_dispatched_again():
    rig = Rig(ends={"spec_author": [Crash(), CLEAN_END]})
    died = crashed(rig)
    relaunched = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC - BEFORE_SPEC + 1), run=OTHER_RUN, resume_from=died.latest())

    third = rig.walk(run=OTHER_RUN, resume_from=relaunched.latest())

    assert relaunched.latest().checkpoint.floor == Adoption("spec", 0, "run-2", 0)
    assert (third.summary.status, third.summary.warnings, rig.launcher.count("spec_author")) == (
        "done", [reused_warning("spec", 1, "run-2")], 2)


def test_a_looped_phase_dispatches_every_iteration_and_is_never_adopted():
    rig = Rig(results={"spec_critic": [criticised(blockers=True), criticised()]},
              ends={"spec_author": [CLEAN_END, Crash(), CLEAN_END]})
    died = crashed(rig)

    resumed = rig.walk(resume_from=died.latest())

    assert died.latest().checkpoint.floor == Adoption("spec", 1, "run-1", 1)
    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_author")) == ("done", [], 3)


def test_a_checkpoint_with_no_floor_dispatches_again():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))

    resumed = rig.walk(resume_from=with_floor(died, None))

    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_author")) == ("done", [], 2)


def test_a_floorless_record_is_saved_again_with_a_fresh_floor():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_VALIDATE_SPEC))

    resumed = rig.walk(resume_from=with_floor(died, None))

    assert resumed.summary.status == "done"
    assert resumed.checkpoints[0].floor == Adoption("spec", 0, "run-1", 1)


def test_a_parked_walk_dispatches_the_next_phase_once():
    stop = StopSignal()
    rig = Rig(on_launch={"spec_author": stop_on_launch(stop)})
    parked = rig.walk(stop=stop)

    resumed = rig.walk(resume_from=parked.latest())

    assert (parked.summary.before_phase, parked.latest().checkpoint.floor) == (
        "validate_spec", Adoption("validate_spec", 0, "run-1", 0))
    assert (resumed.summary.status, resumed.summary.warnings) == ("done", [])
    assert (rig.launcher.count("spec_critic"), rig.launcher.count("spec_author")) == (1, 1)


def test_a_mismatched_adoption_is_discarded():
    rig = Rig()
    died = crashed(rig, crashing_at(BEFORE_PLAN))

    resumed = rig.walk(resume_from=with_floor(died, SPEC_FLOOR))

    assert NextTurn.of(died.latest().checkpoint.agent).phase == "validate_spec"
    assert (resumed.summary.status, resumed.summary.warnings, rig.launcher.count("spec_critic")) == ("done", [], 2)
