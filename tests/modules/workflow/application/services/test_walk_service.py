"""Integration: what the walk service, built over the wired ports, raises, which the controller turns into results."""

import dataclasses
from typing import Any

import pytest

from tests.fakes.scripted_agent import Acts, Passes
from tests.modules.workflow.application.task_walk import (
    CARD,
    COMMANDS,
    GATE_CONTEXT,
    STORY,
    SUBTASK,
    Crash,
    crash,
    headed,
    parked,
    saved,
    task_plays,
    tasking,
    walk,
)
from tests.modules.workflow.application.wired import REPO, WT, Wired, running, walk_service
from unlit.kernel.stop import StopSignal
from unlit.modules.workflow.contract import AgentSettings, SubtaskSummary, WalkSubtask
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError

IMPLEMENT_90 = {"step": {"implement": {"timeout_minutes": 90}}}
"""A flow that gives `implement` a limit of 90 minutes."""


def walked(w: Wired, **changes: Any) -> SubtaskSummary:
    """`SUBTASK` walked once by `walk_service(w)` in the run `run-1`, held for the walk: a `task` walk of `STORY` in `REPO`
    with the `direct` launcher, `COMMANDS`, `CARD` and `GATE_CONTEXT`, each field of `changes` replacing its own."""
    with running(w) as run:
        fields: dict[str, Any] = {
            "workflow": "task", "story_id": STORY, "subtask": SUBTASK, "repo_dir": REPO, "run": run,
            "agents": AgentSettings("direct"), "commands": COMMANDS, "card": CARD, "extra_context": GATE_CONTEXT,
        }
        return walk_service(w).walk(WalkSubtask(**(fields | changes)))


def reserved_key(w: Wired) -> dict[str, Any]:
    return {"extra_context": {**GATE_CONTEXT, "worktree": "/x"}}


def another_digest(w: Wired) -> dict[str, Any]:
    kept = parked(w)
    return {"resume_from": dataclasses.replace(kept, checkpoint=dataclasses.replace(kept.checkpoint, digest="0" * 64))}


@pytest.mark.parametrize("changes, raised", [
    pytest.param(reserved_key, EngineError, id="a reserved key raises an engine error"),
    pytest.param(another_digest, CheckpointMismatch, id="another digest raises a checkpoint mismatch"),
])
def test_the_service_raises_what_the_controller_turns_into_results(changes, raised):
    w = tasking()
    given = changes(w)

    with pytest.raises(raised):
        walked(w, **given)


def test_a_walk_returns_the_engines_summary_with_where_it_resumed():
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    headed(w)
    with pytest.raises(Crash):
        walk(w)

    summary = walked(w, resume_from=saved(w))

    assert (summary.status, summary.resumed_at) == ("done", "plan")


def launcher_timeout(w: Wired, phase: str) -> float:
    """The launcher timeout of the first launch of `phase`."""
    return next(call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)
                if launch.phase == phase)


@pytest.mark.parametrize("agents, phase, seconds", [
    pytest.param(AgentSettings("direct"), "implement", 5400.0, id="a phase's limit is its launcher timeout"),
    pytest.param(AgentSettings("direct", harness_timeout=600.0), "implement", 5400.0,
                 id="the limit beats the run default"),
    pytest.param(AgentSettings("direct", harness_timeouts={"implement": 300.0}), "implement", 300.0,
                 id="the run's entry for the phase wins"),
    pytest.param(AgentSettings("direct"), "review", 1800.0, id="a phase with no limit gets today's value"),
    pytest.param(AgentSettings("direct", harness_timeout=600.0), "review", 600.0,
                 id="a phase with no limit gets the run default"),
])
def test_a_phase_limit_is_the_turns_launcher_timeout(agents, phase, seconds):
    stop = StopSignal()
    w = tasking(plays={phase: [Acts(lambda: stop.trigger(STORY), *task_plays().get(phase, []))]})

    summary = walked(w, agents=agents, task_edits=IMPLEMENT_90, stop=stop)

    assert (summary.status, launcher_timeout(w, phase)) == ("stopped", seconds)


NOTE = "notes/e2.md"
NOTE_CARD = CARD.model_copy(update={"description": f"The findings go to a note.\nOutput: note {NOTE}"})


def a_fresh_walk(card: Any) -> tuple[Wired, dict[str, Any]]:
    return tasking(), {"card": card}


def a_walk_resumed_after_a_crash(card: Any) -> tuple[Wired, dict[str, Any]]:
    w = tasking(plays={"plan": [Acts(crash), Passes()]})
    headed(w)
    with pytest.raises(Crash):
        walk(w, card=card)
    return w, {"card": card, "resume_from": saved(w)}


@pytest.mark.parametrize("arrange, card, note", [
    pytest.param(a_fresh_walk, NOTE_CARD, {"path": str(WT / NOTE)}, id="a note card's walk names its note"),
    pytest.param(a_fresh_walk, CARD, None, id="a plain card's walk names no note"),
    pytest.param(a_walk_resumed_after_a_crash, NOTE_CARD, {"path": str(WT / NOTE)}, id="a resumed walk names the note too"),
])
def test_the_summary_names_the_declared_note(arrange, card, note):
    w, changes = arrange(card)

    summary = walked(w, **changes)

    assert summary.results.get("note") == note
