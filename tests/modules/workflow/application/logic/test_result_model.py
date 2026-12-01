import pytest

from unlit.modules.workflow.application.logic.result_model import resolve_result_model
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.results import RESULT_MODELS


class Canned:
    pass


@pytest.mark.parametrize("name", [
    pytest.param("ExploreResult", id="explore resolves to its class"),
    pytest.param("CriticResult", id="critic resolves to its class"),
    pytest.param("SpecResult", id="spec resolves to its class"),
    pytest.param("PlanResult", id="plan resolves to its class"),
    pytest.param("ImplementResult", id="implement resolves to its class"),
    pytest.param("ReviewResult", id="review resolves to its class"),
    pytest.param("ResolveResult", id="resolve resolves to its class"),
])
def test_each_registered_name_resolves_to_its_own_class(name):
    model = RESULT_MODELS[name]
    assert model.__name__ == name
    assert resolve_result_model(name, RESULT_MODELS, phase="explore") is model


def test_a_name_in_any_table_resolves_to_that_class():
    assert resolve_result_model("Canned", {"Canned": Canned}, phase="explore") is Canned


@pytest.mark.parametrize("name, table, phase, message", [
    pytest.param("ExploreResult", {"Canned": Canned}, "explore",
                 "phase 'explore': declares result 'ExploreResult', which no result model is registered for "
                 "(registered: Canned); a result file cannot be validated against a model that does not exist",
                 id="a name outside a canned table lists the canned name"),
    pytest.param("VerifyResult", RESULT_MODELS, "verify",
                 "phase 'verify': declares result 'VerifyResult', which no result model is registered for "
                 "(registered: CriticResult, ExploreResult, ImplementResult, PlanResult, ResolveResult, ReviewResult, SpecResult); "
                 "a result file cannot be validated against a model that does not exist",
                 id="a name outside the shipped table lists the seven names sorted"),
    pytest.param("ExploreResult", {}, "explore",
                 "phase 'explore': declares result 'ExploreResult', which no result model is registered for "
                 "(registered: nothing); a result file cannot be validated against a model that does not exist",
                 id="a name against an empty table says nothing is registered"),
    pytest.param("exploreresult", RESULT_MODELS, "explore",
                 "phase 'explore': declares result 'exploreresult', which no result model is registered for "
                 "(registered: CriticResult, ExploreResult, ImplementResult, PlanResult, ResolveResult, ReviewResult, SpecResult); "
                 "a result file cannot be validated against a model that does not exist",
                 id="a lower-case name is unknown because names match with their case"),
])
def test_an_unknown_name_is_an_engine_error_naming_the_phase_and_the_registered_names(name, table, phase, message):
    with pytest.raises(EngineError) as caught:
        resolve_result_model(name, table, phase=phase)
    assert caught.value.phase == phase
    assert str(caught.value) == message
