import pytest

from unlit.modules.workflow.application.logic.profile_flows import BUILT_IN_FLOW, profile_problems, unknown_flow
from unlit.modules.workflow.domain.declaration import DeclarationProblem


def test_profile_problems_key_each_problem_under_its_flow_in_order():
    problems = (DeclarationProblem("remove[0]", "names no step"), DeclarationProblem("", "bad"))

    assert profile_problems("quick", problems) == (
        DeclarationProblem("workflow.quick.remove[0]", "names no step"), DeclarationProblem("workflow.quick", "bad"),
    )


@pytest.mark.parametrize("name, flows, known", [
    pytest.param("quick", {"task": {}, "quick": {}}, None, id="a flow of the profile"),
    pytest.param(BUILT_IN_FLOW, {}, None, id="task is a flow the profile need not write"),
    pytest.param("nope", {"task": {}, "quick": {}, "fast": {}}, ("fast", "quick", "task"), id="an unknown name, sorted"),
    pytest.param("nope", {}, (), id="an unknown name of a profile with no flow"),
])
def test_unknown_flow(name, flows, known):
    assert unknown_flow(name, flows) == known
