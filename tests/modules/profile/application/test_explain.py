"""Use case: explain the profile's keys."""
import pytest

from tests.modules.profile.application.wired import controller
from unlit.modules.profile.contract import Explained, ExplainProfile, Unknown
from unlit.modules.profile.domain.published import KEYS

ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
       "resources.agents_max", "resources.gates_max", "resources.gate_nice",
       "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step")


@pytest.mark.parametrize("given, when, then", [
    pytest.param({}, ExplainProfile("run.isolation"), Explained((KEYS[3],)), id="a known key is explained"),
    pytest.param({}, ExplainProfile("harness.timeouts.implement"), Explained((KEYS[6],)),
                 id="a real phase is explained by the per-phase key"),
    pytest.param({}, ExplainProfile("resources.gates_max"), Explained((KEYS[13],)),
                 id="a resources key is explained"),
    pytest.param({}, ExplainProfile("harness.timeouts.implment"), Unknown("harness.timeouts.implment", ALL),
                 id="a misspelled phase is unknown"),
    pytest.param({}, ExplainProfile("colour"), Unknown("colour", ALL), id="an unknown key lists the known ones"),
])
def test_explain(given, when, then):
    assert controller(given).explain(when) == then


@pytest.mark.parametrize("key, names", [
    pytest.param(None, list(ALL), id="no key explains them all"),
    pytest.param("run", ["run.base_branch", "run.max_concurrent", "run.isolation"], id="a table explains its keys"),
    pytest.param("run.isolation", ["run.isolation"], id="a key explains itself"),
    pytest.param("harness.timeouts", ["harness.timeouts.<phase>"], id="the per-phase table explains its one key"),
    pytest.param("check", ["check.commands", "check.max_fixes", "check.protected"], id="the check table explains its keys"),
    pytest.param("resources", ["resources.agents_max", "resources.gates_max", "resources.gate_nice"],
                 id="the resources table explains its keys"),
    pytest.param("resources.gates_max", ["resources.gates_max"], id="a resources key explains itself"),
    pytest.param("workflow", ["workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify",
                              "workflow.<flow>.step"], id="the workflow table explains its four keys"),
])
def test_the_keys_asked_for_are_explained(key, names):
    result = controller().explain(ExplainProfile(key))
    assert isinstance(result, Explained) and [k.name for k in result.keys] == names


def test_the_fourteenth_key_is_gates_max():
    assert KEYS[13].name == "resources.gates_max"
