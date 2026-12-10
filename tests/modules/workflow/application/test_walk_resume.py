"""Use case: a walk killed or parked part-way through `task`, resumed from its last checkpoint by a new controller."""

import dataclasses

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.fakes.scripted_agent import Acts, Passes
from tests.modules.workflow.application import task_walk
from tests.modules.workflow.walk_rig import (
    CLEAN_END,
    COMMANDS,
    STORY,
    TASK_AGENT_ROLES,
    Crash,
    Rig,
    criticised,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import CheckpointMismatched
from unlit.modules.workflow.domain.checkpoint import NextTurn

OTHER_DIGEST = "0" * 64


class CrashingBoard(FakeBoardPort):
    """A board whose first `set_status` to `in_progress` raises `Crash`, as a process dying mid-step would."""

    def __init__(self) -> None:
        super().__init__()
        self.crashed = False

    def set_status(self, card_id, status, *, repo_dir=None):
        if status == "in_progress" and not self.crashed:
            self.crashed = True
            raise Crash()
        return super().set_status(card_id, status, repo_dir=repo_dir)


class SpyStop(StopSignal):
    """A `StopSignal` recording every `register` and `unregister` in `calls`."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    def register(self, agent) -> None:
        self.calls.append("register")
        super().register(agent)

    def unregister(self, agent) -> None:
        self.calls.append("unregister")
        super().unregister(agent)


def stop_on_launch(stop: StopSignal):
    def trigger() -> None:
        stop.trigger(STORY)

    return trigger


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def head(walked) -> str | None:
    turn = NextTurn.of(walked.latest().checkpoint.agent)
    return None if turn is None else turn.phase


def test_a_killed_walk_resumes_at_the_phase_it_died_in():
    w = task_walk.tasking(plays={"plan": [Acts(task_walk.crash), Passes()]})
    with pytest.raises(task_walk.Crash):
        task_walk.walk(w)
    killed = task_walk.saved(w)
    mark = task_walk.head_seq(w)

    result, _ = task_walk.walk(w, resume_from=killed)

    summary = task_walk.summary(result)
    assert (summary.status, summary.resumed_at, task_walk.turn_phase(killed)) == ("done", "plan", "plan")
    assert task_walk.roles(w) == [*TASK_AGENT_ROLES[:4], *TASK_AGENT_ROLES[3:]]
    assert task_walk.steps_after(w, mark) == ["mark_validated", "docs_commit", "verify", "mark_done"]


def test_a_walk_killed_in_a_step_resumes_at_that_step():
    rig = Rig(board=CrashingBoard())
    with pytest.raises(Crash):
        rig.walk()
    killed = rig.last

    resumed = rig.walk(resume_from=killed.latest())

    assert (resumed.summary.status, head(killed), resumed.step_names()[0]) == ("done", "mark_in_progress", "mark_in_progress")


def test_a_loop_count_survives_a_resume():
    rig = Rig(results={"spec_critic": [criticised(blockers=True)]}, ends={"spec_author": [CLEAN_END, Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk()
    killed = rig.last

    resumed = rig.walk(resume_from=killed.latest())

    assert NextTurn.of(killed.latest().checkpoint.agent) == NextTurn("spec", 1)
    assert (resumed.summary.status, resumed.summary.failed_phase) == ("escalated", "validate_spec")
    assert (rig.launcher.count("spec_author"), rig.launcher.count("spec_critic")) == (3, 2)


def test_a_walk_killed_twice_resumes_each_time_from_its_own_turn():
    rig = Rig(ends={"spec_author": [Crash(), CLEAN_END], "coder": [Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk()
    first = rig.last
    with pytest.raises(Crash):
        rig.walk(resume_from=first.latest())
    second = rig.last

    resumed = rig.walk(resume_from=second.latest())

    assert (head(first), head(second), resumed.summary.status) == ("spec", "implement", "done")
    assert [rig.launcher.count(role) for role in TASK_AGENT_ROLES] == [1, 2, 1, 1, 1, 2, 1]


def test_a_resume_by_a_newly_built_controller_walks_its_own_services():
    rig = Rig(ends={"planner": [Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk()
    killed = rig.last

    resumed = rig.walk(resume_from=killed.latest())

    assert {record.digest for record in resumed.checkpoints} == {killed.latest().checkpoint.digest}
    assert (killed.step_names(), resumed.step_names()) == (
        ["worktree", "mark_in_progress", "plan_check"], ["mark_validated", "docs_commit", "verify", "mark_done"])


def test_a_parked_walk_resumes_to_done():
    stop = StopSignal()
    rig = Rig(on_launch={"explorer": stop_on_launch(stop)})
    parked = rig.walk(stop=stop)

    resumed = rig.walk(resume_from=parked.latest())

    assert (resumed.summary.status, resumed.summary.resumed_at, resumed.reasons()[-1]) == ("done", "mark_in_progress", "done")
    assert resumed.step_names()[0] == "mark_in_progress"
    assert rig.launcher.launched() == list(TASK_AGENT_ROLES)


def test_a_walk_parked_before_it_began_resumes_to_done():
    rig = Rig()
    parked = rig.walk(stop=triggered())

    resumed = rig.walk(resume_from=parked.latest())

    assert (parked.latest().checkpoint.agent["is_paused"], parked.reasons()) == (True, ["parked"])
    assert (resumed.summary.status, resumed.summary.resumed_at, rig.launcher.launched()) == (
        "done", "worktree", list(TASK_AGENT_ROLES))


def test_a_parked_walk_resumed_under_a_fired_stop_parks_again():
    stop = StopSignal()
    rig = Rig(on_launch={"explorer": stop_on_launch(stop)})
    parked = rig.walk(stop=stop)

    again = rig.walk(resume_from=parked.latest(), stop=triggered())

    summary = again.summary
    assert (summary.status, summary.before_phase, summary.resumed_at) == ("stopped", "mark_in_progress", "mark_in_progress")
    assert (again.reasons(), again.steps, rig.launcher.launched()) == (["parked"], [], ["explorer"])


def test_resuming_a_done_checkpoint_launches_nothing():
    w = task_walk.tasking()
    first, _ = task_walk.walk(w)
    done = task_walk.saved(w)
    mark = task_walk.head_seq(w)

    again, _ = task_walk.walk(w, resume_from=done)

    latest = task_walk.saved(w)
    assert (task_walk.summary(again).status, task_walk.summary(again).resumed_at, task_walk.summary(again).results) == (
        "done", None, task_walk.summary(first).results)
    assert (task_walk.steps_after(w, mark), task_walk.roles(w), latest.seq - done.seq, latest.checkpoint.reason) == (
        [], list(TASK_AGENT_ROLES), 1, "done")


def test_a_refused_resume_leaves_the_card_walkable_and_never_registers():
    rig = Rig(ends={"planner": [Crash(), CLEAN_END]})
    with pytest.raises(Crash):
        rig.walk()
    saved = rig.last.latest()
    forged = dataclasses.replace(saved, checkpoint=dataclasses.replace(saved.checkpoint, digest=OTHER_DIGEST))
    spy = SpyStop()

    refused = rig.walk(resume_from=forged, stop=spy)
    fresh = rig.walk()

    assert isinstance(refused.result, CheckpointMismatched)
    assert (refused.checkpoints, refused.steps, refused.agent_phases, refused.statuses, spy.calls) == ([], [], [], [], [])
    assert fresh.summary.status == "done"


def test_a_crashed_checkpoint_keeps_the_walks_commands():
    rig = Rig(ends={"planner": [Crash()]})
    with pytest.raises(Crash):
        rig.walk()

    assert rig.last.latest().kept_commands() == list(COMMANDS)
