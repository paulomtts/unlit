"""Use case: walk one subtask through the whole `task` workflow, on the real controller over the edge fakes, in a held
run."""

from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

import pytest

from tests.fakes.edges import NOW, wired_app
from tests.fakes.fake_sleeper import FakeSleeper
from tests.fakes.scripted_agent import Acts, Answers, Exits, Passes, Play
from tests.modules.workflow.application.services.governed_host import fixed
from tests.modules.workflow.application.services.integrate_answers import counted, origin_probe, refs_argv
from tests.modules.workflow.application.task_walk import (
    CARD_ID,
    COMMANDS,
    PLAN_HASH,
    STORY,
    TASK_AGENT_ROLES,
    TASK_STEPS,
    Kept,
    briefs,
    events_after,
    roles,
    saved,
    statuses,
    steps_after,
    summary,
    task_git,
    task_plays,
    tasking,
    turn_phase,
    walk,
)
from tests.modules.workflow.application.wired import REPO, WT, Wired
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings
from unlit.modules.workflow.domain.errors import GitError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN

TASK_AGENT_PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
BROKEN_REFS = GitError("fatal: not a git repository", argv=list(refs_argv(str(REPO))), exit_code=128)
LINTED = Answers({"verification": {"full_suite": list(COMMANDS), "typecheck": "uv run mypy", "lint": ["uv run ruff check"]}})
LIMIT_LINE = "You've hit your session limit\n"


class StoppingSleeper(FakeSleeper):
    """A sleeper that triggers `stop` for the story on its first sleep."""

    def __init__(self, stop: StopSignal) -> None:
        super().__init__()
        self.stop = stop

    def sleep(self, seconds: float) -> None:
        super().sleep(seconds)
        self.stop.trigger(STORY)


def acting(effect: Callable[[], None]) -> dict[str, list[Play]]:
    """Every agent phase of `task` calling `effect` at its launch, then playing its `task_plays()` play (or passing)."""
    base = task_plays()
    return {phase: [Acts(effect, base[phase][0] if phase in base else Passes())] for phase in TASK_AGENT_PHASES}


def stamps(w: Wired, status: str, key: str) -> list[datetime]:
    """The `key` time of every step event recorded `status` in the run, in order."""
    return [
        datetime.fromisoformat(row.payload[key]) for row in events_after(w, 0)
        if row.kind == "phase_upsert" and row.payload.get("kind") == "deterministic" and row.payload["status"] == status
    ]


def turn_timeout(agent: dict[str, Any]) -> float:
    return (agent.get("current_turn") or agent["queue"][0])["timeout"]


def named_base(brief: str) -> str:
    return brief.split("\n## base_branch\n", 1)[1].split("\n", 1)[0]


def test_a_task_walk_runs_every_phase_in_order_and_ends_done():
    w = tasking()

    result, _ = walk(w)

    found = summary(result)
    assert (found.status, found.warnings, found.failed_phase) == ("done", [], None)
    assert (roles(w), steps_after(w, 0)) == (list(TASK_AGENT_ROLES), list(TASK_STEPS))
    assert (saved(w).checkpoint.reason, saved(w).seq, statuses(w)) == ("done", 14, ["done"])
    assert w.app.workflow_board.show(CARD_ID, repo_dir=REPO).status == "done"


_ORIGIN = {
    origin_probe(str(REPO)): f"{'a' * 40}\n",
    counted(str(WT), "origin/main"): "1\n",
}


@pytest.mark.parametrize("git, named", [
    pytest.param({}, "main", id="with no origin the briefs name the base"),
    pytest.param(_ORIGIN, "origin/main", id="the briefs name the ref the card was cut from"),
])
def test_the_coder_and_the_reviewer_measure_the_card_against_the_ref_it_was_cut_from(git, named):
    w = tasking(git={**task_git(), **git})

    result, _ = walk(w)

    found = [named_base(text) for text in briefs(w, "implement") + briefs(w, "review")]
    assert (summary(result).status, found) == ("done", [named, named])


def test_verify_runs_the_cards_commands_then_the_explore_phases_own():
    w = tasking(plays={"explore": [LINTED]})

    result, _ = walk(w)

    assert (summary(result).status, [argv for argv, _, _ in w.fakes.commands.calls]) == (
        "done", [["uv", "run", "pytest", "-q"], ["uv", "run", "mypy"], ["uv", "run", "ruff", "check"]])


def test_every_step_is_stamped_by_the_walks_clock():
    w = tasking(plays=acting(lambda: w.fakes.clock.advance(60)))

    result, _ = walk(w)

    expected = [NOW + timedelta(seconds=seconds) for seconds in (0, 60, 60, 300, 300, 420, 420)]
    assert (summary(result).status, stamps(w, "started", "started_at"), stamps(w, "done", "ended_at")) == (
        "done", expected, expected)


def test_every_agent_turn_outlives_the_launcher_timeout():
    kept = Kept()
    w = tasking(plays=acting(kept))
    kept.w = w

    result, _ = walk(w, agents=AgentSettings("direct", harness_timeout=3600.0))

    assert (summary(result).status, [turn_phase(each) for each in kept.saved]) == ("done", list(TASK_AGENT_PHASES))
    assert min(turn_timeout(each.checkpoint.agent) for each in kept.saved) >= 3600.0 + LAUNCHER_MARGIN.total_seconds()
    assert [call[3] for call in w.fakes.launcher.calls] == [3600.0] * 7


BEFORE_IMPLEMENT = ["explorer", "spec_author", "spec_critic", "planner", "plan_critic", "coder"]
STEPS_BEFORE_IMPLEMENT = ["worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit"]
BLOCKED_CODER = Answers({"blocked": True, "blocked_reason": "the baseline suite was already red", "plan_hash": PLAN_HASH})
REVIEW_BLOCKER = Answers({"commit_count": 1, "tagged_count": 1, "plan_hash": PLAN_HASH,
                          "unresolved_blockers": ["the shim is untested"]})


@pytest.mark.parametrize("given, then, wrote", [
    pytest.param({"plays": {"implement": [BLOCKED_CODER]}},
                 ("escalated", "implement", "phase 'implement' gate 'implement_blocked_gate' failed: blocked=implement, "
                  "detail=the baseline suite was already red"),
                 (BEFORE_IMPLEMENT, STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a blocked coder escalates at implement and review never runs"),
    pytest.param({"plays": {"review": [REVIEW_BLOCKER]}},
                 ("escalated", "review", "phase 'review' gate 'review_blockers_gate' failed: blocked=review, "
                  "detail=review left 1 unresolved blocker(s): the shim is untested"),
                 (list(TASK_AGENT_ROLES), STEPS_BEFORE_IMPLEMENT, "escalated", None, ["escalated"], False),
                 id="a reviewer blocker escalates at review and verify never runs"),
    pytest.param({"git": {**task_git(), refs_argv(str(REPO)): BROKEN_REFS}},
                 ("escalated", "worktree", f"GitError: {BROKEN_REFS}"),
                 ([], ["worktree"], "escalated", None, ["escalated"], False),
                 id="an ordinary step error escalates and never triggers the stop"),
])
def test_walk_task_escalates(given, then, wrote):
    stop = StopSignal()
    w = tasking(**given)

    result, _ = walk(w, stop=stop)

    found = summary(result)
    assert (found.status, found.failed_phase, found.detail) == then
    assert (roles(w), steps_after(w, 0), saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w),
            stop.stop_requested()) == wrote


def _explore_stops(stop: StopSignal) -> dict[str, Any]:
    return {"plays": {"explore": [Acts(lambda: stop.trigger(STORY))]}}


def _nothing(stop: StopSignal) -> dict[str, Any]:
    stop.trigger(STORY)
    return {}


def _limit_stops(stop: StopSignal) -> dict[str, Any]:
    return {"sleeper": StoppingSleeper(stop), "plays": {"explore": [Exits(1, LIMIT_LINE), Passes()]}}


@pytest.mark.parametrize("given, when, then, wrote", [
    pytest.param(_explore_stops, {},
                 ("stopped", "mark_in_progress", "stopped before mark_in_progress"),
                 (["explorer"], ["worktree"], "parked", "mark_in_progress", ["stopped"], 2),
                 id="a stop during explore's dispatch parks before mark_in_progress"),
    pytest.param(_nothing, {},
                 ("stopped", "worktree", "stopped before worktree"),
                 ([], [], "parked", "worktree", ["stopped"], 0),
                 id="a stop already triggered runs no phase"),
    pytest.param(_limit_stops, {"agents": AgentSettings("direct", max_limit_wait_hours=1.0)},
                 ("stopped", "explore", "stopped before explore"),
                 (["explorer"], ["worktree"], "parked", "explore", ["stopped"], 2),
                 id="a stop during a usage-limit wait parks before the same phase"),
])
def test_walk_task_stops(given, when, then, wrote):
    stop = StopSignal()
    w = tasking(**given(stop))

    result, _ = walk(w, stop=stop, **when)

    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == then
    assert (roles(w), steps_after(w, 0), saved(w).checkpoint.reason, turn_phase(saved(w)), statuses(w),
            saved(w).seq) == wrote
    assert len(w.fakes.sleeper.sleeps) == (1 if given is _limit_stops else 0)


def test_a_pause_while_verify_waits_for_a_slot_parks_before_verify_and_the_resume_runs_it():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 1), sleeper=StoppingSleeper(stop))
    other = wired_app(w.fakes, governed=True)
    hold = other.ports.workflow.slots.claim("gate", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "verify", "stopped before verify")
    assert (saved(w).checkpoint.reason, turn_phase(saved(w)), w.fakes.commands.calls, w.fakes.sleeper.sleeps) == (
        "parked", "verify", [], [5.0])

    other.ports.workflow.slots.release(hold)
    result, _ = walk(w, resume_from=saved(w))

    found = summary(result)
    assert (found.status, found.resumed_at, [argv for argv, _, _ in w.fakes.commands.calls]) == (
        "done", "verify", [["uv", "run", "pytest", "-q"]])


def details(w: Wired, phase: str) -> list[str | None]:
    """The `detail` of every `phase_upsert` event of the phase `phase` in the run, in order."""
    return [row.payload.get("detail") for row in events_after(w, 0) if row.kind == "phase_upsert" and row.payload["name"] == phase]


def test_a_repository_with_gates_max_1_withholds_a_second_suite_of_this_process_naming_the_project_ceiling():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 4), sleeper=StoppingSleeper(stop), files={REPO / "unlit.toml": "[resources]\ngates_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("gate", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    slots.release(hold)
    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "verify", "stopped before verify")
    assert (w.fakes.commands.calls, w.fakes.sleeper.sleeps) == ([], [5.0])
    assert "waiting for a gate slot: 1 running, limit 4 (project ceiling)" in details(w, "verify")


def test_a_repository_with_agents_max_1_withholds_a_second_agent_of_this_process():
    stop = StopSignal()
    w = tasking(governed=fixed(4, 4), sleeper=StoppingSleeper(stop), files={REPO / "unlit.toml": "[resources]\nagents_max = 1\n"})
    slots = w.app.ports.workflow.slots
    hold = slots.claim("agent", None).hold
    assert hold is not None

    result, _ = walk(w, stop=stop)

    slots.release(hold)
    found = summary(result)
    assert (found.status, found.before_phase, found.detail) == ("stopped", "explore", "stopped before explore")
    assert (roles(w), w.fakes.sleeper.sleeps) == ([], [5.0])
    assert "waiting for a agent slot: 1 running, limit 4 (project ceiling)" in details(w, "explore")


def test_a_repository_whose_profile_cannot_be_read_walks_with_no_ceiling_and_one_warning():
    w = tasking(files={REPO / "unlit.toml": '[resources]\ngates_max = "two"\n'})

    result, _ = walk(w)

    found = summary(result)
    assert found.status == "done"
    assert [warning for warning in found.warnings if warning.startswith("resources: ")] == [
        f"resources: {REPO / 'unlit.toml'} could not be read, no project ceiling applies: "
        "resources.gates_max: must be an integer from 1 to 64"
    ]


def test_a_repository_with_gate_nice_runs_its_suite_at_that_niceness():
    w = tasking(files={REPO / "unlit.toml": "[resources]\ngate_nice = 12\n"})

    result, _ = walk(w)

    ran = [(argv, nice) for (argv, _, _), nice in zip(w.fakes.commands.calls, w.fakes.commands.niceness, strict=True)]
    assert (summary(result).status, ran) == ("done", [(["uv", "run", "pytest", "-q"], 12)])
