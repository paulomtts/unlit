"""Port: where a subtask's workflow is walked to an end, as `FakeSubtaskEngine` stands in for it."""

import pytest

from tests.fakes.fake_subtask_engine import FakeSubtaskEngine
from unlit.modules.workflow.application.ports.subtask_engine import SubtaskEngine
from unlit.modules.workflow.domain.errors import JournalBusy
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.subtask_summary import SubtaskSummary
from unlit.modules.workflow.domain.walk_plan import WalkPlan

ESCALATED = SubtaskSummary(status="escalated", failed_phase="plan", detail="red")


def a_plan() -> WalkPlan:
    deps = RunDeps(workflow=None, store=None, story_id="b4c2c86a", subtask=None, agent_runner=None, clock=lambda: None)
    return WalkPlan(deps, {}, "run-1:card-1", None, None, None)


def named_after_the_agent(plan: WalkPlan) -> SubtaskSummary:
    return SubtaskSummary(warnings=[plan.agent_name])


@pytest.mark.parametrize("answer, expected", [
    pytest.param(None, SubtaskSummary(), id="by default a clean done summary"),
    pytest.param(ESCALATED, ESCALATED, id="a scripted summary is returned as is"),
    pytest.param(named_after_the_agent, SubtaskSummary(warnings=["run-1:card-1"]), id="a callable answer is given the plan"),
])
def test_a_walk_answers_and_records_its_plan(answer, expected):
    port: SubtaskEngine = FakeSubtaskEngine(answer)
    plan = a_plan()

    summary = port.walk(plan)

    assert (summary, port.plans) == (expected, [plan])


def test_a_scripted_error_is_raised_and_the_plan_still_recorded():
    error = JournalBusy("busy")
    port = FakeSubtaskEngine(error)
    plan = a_plan()

    with pytest.raises(JournalBusy) as raised:
        port.walk(plan)

    assert (raised.value, port.plans) == (error, [plan])
