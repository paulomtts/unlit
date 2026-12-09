"""Integration: what the walk service raises, which the controller turns into results."""

from dataclasses import replace
from datetime import timedelta

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from tests.modules.workflow.application.helpers import a_command, a_saved, walk_parts
from tests.modules.workflow.application.services.declared_workflows import declared
from unlit.modules.workflow.contract import AgentSettings
from unlit.modules.workflow.domain.errors import CheckpointMismatch, EngineError, JournalBusy
from unlit.modules.workflow.domain.phases import Workflow


@pytest.mark.parametrize("engine, changes, raised", [
    pytest.param(None, {"extra_context": {"worktree": "/x"}}, EngineError, id="a reserved key raises an engine error"),
    pytest.param(None, {"resume_from": a_saved(digest="0" * 64)}, CheckpointMismatch,
                 id="another digest raises a checkpoint mismatch"),
    pytest.param(FakeSubtaskEngine(JournalBusy("busy")), {}, JournalBusy, id="the engine's busy journal propagates"),
])
def test_the_service_raises_what_the_controller_turns_into_results(engine, changes, raised):
    walk = walk_parts(engine=engine)

    with pytest.raises(raised):
        walk.service.walk(a_command(**changes))


def test_a_walk_returns_the_engines_summary_with_where_it_resumed():
    walk = walk_parts()

    summary = walk.service.walk(a_command(resume_from=a_saved()))

    assert (summary.status, summary.resumed_at) == ("done", "plan")


class LimitedWorkflows:
    """The declared workflows, the `task` workflow's phases named in `limits` given those launcher limits."""

    def __init__(self, limits: dict[str, timedelta]) -> None:
        self._inner = declared().service
        self._limits = limits

    def task(self, max_fixes: int | None = None) -> Workflow:
        workflow = self._inner.task(max_fixes)
        return Workflow(workflow.name, tuple(
            replace(phase, limit=self._limits[phase.name]) if phase.name in self._limits else phase
            for phase in workflow.phases))

    def integrate(self) -> Workflow:
        return self._inner.integrate()

    def repair(self, max_fixes: int) -> Workflow:
        return self._inner.repair(max_fixes)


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
    walk = walk_parts(workflows=LimitedWorkflows({"implement": timedelta(minutes=90)}))

    walk.service.walk(a_command(agents=agents))

    assert walk.engine.plans[0].launcher_timeout(phase) == seconds
