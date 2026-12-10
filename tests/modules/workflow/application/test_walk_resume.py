"""Use case: a walk killed or parked part-way through `task`, resumed from its last checkpoint, on the real controller
over the edge fakes in a held run."""

import dataclasses

import pytest

from tests.fakes.scripted_agent import Acts, Answers, Passes
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    COMMANDS,
    GREEN,
    PLAN_HASH,
    STORY,
    TASK_AGENT_ROLES,
    Crash,
    crash,
    events_after,
    head_seq,
    rebuilt,
    roles,
    saved,
    steps_after,
    summary,
    tasking,
    turn_phase,
    walk,
)
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import CheckpointMismatched
from unlit.modules.workflow.domain.checkpoint import NextTurn

OTHER_DIGEST = "0" * 64
BLOCKED = {"blockers": True, "reason": "the spec skips the read shim"}
IMPLEMENTED = Answers({"plan_hash": PLAN_HASH})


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


def triggered() -> StopSignal:
    stop = StopSignal()
    stop.trigger(STORY)
    return stop


def test_a_killed_walk_resumes_at_the_phase_it_died_in():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (summary(result).status, summary(result).resumed_at, turn_phase(killed)) == ("done", "plan", "plan")
    assert roles(w) == [*TASK_AGENT_ROLES[:4], *TASK_AGENT_ROLES[3:]]
    assert steps_after(w, mark) == ["mark_validated", "docs_commit", "verify", "mark_done"]


def test_a_walk_killed_in_a_step_resumes_at_that_step():
    w = tasking(commands=[(["uv"], Crash())])
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    w.fakes.commands.answers = [(["uv"], GREEN)]
    mark = head_seq(w)

    result, _ = walk(w, resume_from=killed)

    assert (summary(result).status, turn_phase(killed), steps_after(w, mark)[0]) == ("done", "verify", "verify")


def test_a_loop_count_survives_a_resume():
    w = tasking(plays={"validate_spec": [Answers(BLOCKED)], "spec": [Passes(), Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)

    result, _ = walk(w, resume_from=killed)

    assert NextTurn.of(killed.checkpoint.agent) == NextTurn("spec", 1)
    assert (summary(result).status, summary(result).failed_phase) == ("escalated", "validate_spec")
    assert (roles(w).count("spec_author"), roles(w).count("spec_critic")) == (3, 2)


def test_a_walk_killed_twice_resumes_each_time_from_its_own_turn():
    w = tasking(plays={"spec": [Acts(crash), Passes()], "implement": [Acts(crash, IMPLEMENTED), IMPLEMENTED]})
    with pytest.raises(Crash):
        walk(w)
    first = saved(w)
    with pytest.raises(Crash):
        walk(w, resume_from=first)
    second = saved(w)

    result, _ = walk(w, resume_from=second)

    assert (turn_phase(first), turn_phase(second), summary(result).status) == ("spec", "implement", "done")
    assert [roles(w).count(role) for role in TASK_AGENT_ROLES] == [1, 2, 1, 1, 1, 2, 1]


def test_a_resume_by_a_newly_built_controller_walks_its_own_services():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    start = head_seq(w)
    with pytest.raises(Crash):
        walk(w)
    killed = saved(w)
    mark = head_seq(w)
    killed_steps = steps_after(w, start)

    result, _ = walk(rebuilt(w), resume_from=killed)

    latest = saved(w)
    turn = w.app.ports.runs.records.run_checkpoint("run-1", CARD_ID, turn_only=True)
    digest = killed.checkpoint.digest
    assert (summary(result).status, latest.checkpoint.digest, turn.digest, latest.seq > killed.seq) == (
        "done", digest, digest, True)
    assert (killed_steps, steps_after(w, mark)) == (
        ["worktree", "mark_in_progress", "plan_check"], ["mark_validated", "docs_commit", "verify", "mark_done"])


def test_a_parked_walk_resumes_to_done():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY))]})
    walk(w, stop=stop)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=saved(w))

    assert (summary(result).status, summary(result).resumed_at, saved(w).checkpoint.reason) == (
        "done", "mark_in_progress", "done")
    assert steps_after(w, mark)[0] == "mark_in_progress"
    assert roles(w) == list(TASK_AGENT_ROLES)


def test_a_walk_parked_before_it_began_resumes_to_done():
    w = tasking()
    walk(w, stop=triggered())
    parked = saved(w)

    result, _ = walk(w, resume_from=parked)

    assert (parked.checkpoint.agent["is_paused"], parked.checkpoint.reason, parked.seq) == (True, "parked", 0)
    assert (summary(result).status, summary(result).resumed_at, roles(w)) == ("done", "worktree", list(TASK_AGENT_ROLES))


def test_a_parked_walk_resumed_under_a_fired_stop_parks_again():
    stop = StopSignal()
    w = tasking(plays={"explore": [Acts(lambda: stop.trigger(STORY))]})
    walk(w, stop=stop)
    parked = saved(w)
    mark = head_seq(w)

    result, _ = walk(w, resume_from=parked, stop=triggered())

    again = saved(w)
    found = summary(result)
    assert (found.status, found.before_phase, found.resumed_at) == ("stopped", "mark_in_progress", "mark_in_progress")
    assert (again.seq - parked.seq, again.checkpoint.reason, steps_after(w, mark), roles(w)) == (
        1, "parked", [], ["explorer"])


def test_resuming_a_done_checkpoint_launches_nothing():
    w = tasking()
    first, _ = walk(w)
    done = saved(w)
    mark = head_seq(w)

    again, _ = walk(w, resume_from=done)

    latest = saved(w)
    assert (summary(again).status, summary(again).resumed_at, summary(again).results) == (
        "done", None, summary(first).results)
    assert (steps_after(w, mark), roles(w), latest.seq - done.seq, latest.checkpoint.reason) == (
        [], list(TASK_AGENT_ROLES), 1, "done")


def test_a_refused_resume_leaves_the_card_walkable_and_never_registers():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    with pytest.raises(Crash):
        walk(w)
    kept = saved(w)
    forged = dataclasses.replace(kept, checkpoint=dataclasses.replace(kept.checkpoint, digest=OTHER_DIGEST))
    spy = SpyStop()
    mark = head_seq(w)

    refused, _ = walk(w, resume_from=forged, stop=spy)
    left = (events_after(w, mark), saved(w).seq)
    fresh, _ = walk(w)

    assert isinstance(refused, CheckpointMismatched)
    assert (left, spy.calls) == (([], kept.seq), [])
    assert summary(fresh).status == "done"


def test_a_crashed_checkpoint_keeps_the_walks_commands():
    w = tasking(plays={"plan": [Acts(crash)]})
    with pytest.raises(Crash):
        walk(w)

    assert saved(w).kept_commands() == list(COMMANDS)
