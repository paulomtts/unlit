import pytest

from tests.modules.runs.builders import a_milestone_run
from unlit.modules.runs.application.logic.run_agent_phases import refuse_undispatchable_harness_phases, run_agent_phases
from unlit.modules.runs.domain.errors import RunFlagError
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.settings import AgentPhases

TASK = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
PHASES = AgentPhases(task=TASK, milestone=(*TASK, "resolve"))


def a_run(workflow: str, story_id: str | None = None) -> Run:
    return a_milestone_run("r1", workflow=workflow).model_copy(update={"config": RunConfig(story_id=story_id)})


@pytest.mark.parametrize("run, phases", [
    pytest.param(a_run("task"), TASK, id="task"),
    pytest.param(a_run("milestone", "story-1"), TASK, id="story"),
    pytest.param(a_run("milestone"), (*TASK, "resolve"), id="milestone"),
])
def test_the_phases_follow_the_run_shape(run, phases):
    assert run_agent_phases(run, PHASES) == phases


@pytest.mark.parametrize("run", [
    pytest.param(a_run("task"), id="task"),
    pytest.param(a_run("milestone", "story-1"), id="story"),
])
def test_a_phase_the_run_cannot_dispatch_is_refused_naming_the_run_and_its_phases(run):
    with pytest.raises(RunFlagError) as caught:
        refuse_undispatchable_harness_phases(run, {"implement": 900.0, "resolve": 600.0, "bogus": 60.0}, PHASES)

    assert (caught.value.option, caught.value.message, "resolve," in caught.value.message) == (
        "'--harness-timeout'", f"run r1 cannot dispatch phase 'resolve'; its agent phases are: {', '.join(TASK)}", False,
    )


@pytest.mark.parametrize("run, per_phase", [
    pytest.param(a_run("task"), {}, id="empty-map"),
    pytest.param(a_run("task"), {"implement": 900.0, "review": 600.0}, id="task-phases"),
    pytest.param(a_run("milestone"), {"resolve": 600.0}, id="milestone-resolve"),
])
def test_a_dispatchable_or_empty_map_is_never_refused(run, per_phase):
    assert refuse_undispatchable_harness_phases(run, per_phase, PHASES) is None
