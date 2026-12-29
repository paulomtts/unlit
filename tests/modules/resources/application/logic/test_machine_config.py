import pytest

from unlit.modules.resources.application.logic.machine_config import read_machine_config
from unlit.modules.resources.domain.errors import MachineConfigError
from unlit.modules.resources.domain.limits import MachineConfig

MAX = 'must be an integer from 1 to 64 or "auto"'
NICE = "must be an integer from 0 to 19"
MODE = 'must be "adaptive" or "fixed"'
VERSION = ("version", "must be exactly 1")


@pytest.mark.parametrize("document, expected", [
    pytest.param(None, MachineConfig(), id="no file is the defaults"),
    pytest.param({"version": 1, "resources": {"mode": "fixed", "agents_max": 3, "gates_max": 2, "gate_nice": 15}},
                 MachineConfig("fixed", 3, 2, 15), id="fixed with numbers"),
    pytest.param({"version": 1, "resources": {"mode": "adaptive"}}, MachineConfig("adaptive"), id="adaptive named"),
    pytest.param({"version": 1, "resources": {"agents_max": "auto", "gates_max": "auto"}}, MachineConfig(),
                 id="auto is none"),
    pytest.param({"version": 1}, MachineConfig(), id="only the version is the defaults"),
    pytest.param({"version": 1, "resources": {"agents_max": 1, "gates_max": 64, "gate_nice": 0}},
                 MachineConfig(agents_max=1, gates_max=64, gate_nice=0), id="the bounds are accepted"),
    pytest.param({"version": 1, "resources": {"gate_nice": 19}}, MachineConfig(gate_nice=19),
                 id="the top nice is accepted"),
])
def test_read_machine_config(document, expected):
    assert read_machine_config(document) == expected


@pytest.mark.parametrize("document, problems", [
    pytest.param({"version": 1, "resources": {"gates_max": "two"}}, (("resources.gates_max", MAX),),
                 id="a typo in gates_max"),
    pytest.param({"version": 1, "resources": {"gate_max": 2}}, (("resources.gate_max", "is not a known key"),),
                 id="an unknown key"),
    pytest.param({"version": 1, "runs": {}}, (("runs", "is not a known key"),), id="an unknown table"),
    pytest.param({"version": 2}, (VERSION,), id="version 2"),
    pytest.param({"resources": {}}, (VERSION,), id="no version"),
    pytest.param({}, (VERSION,), id="an empty file has no version"),
    pytest.param({"version": True, "resources": {"agents_max": True}}, (VERSION, ("resources.agents_max", MAX)),
                 id="a boolean is not a number"),
    pytest.param({"version": 1, "resources": {"agents_max": 0, "gates_max": 65, "gate_nice": 20}},
                 (("resources.agents_max", MAX), ("resources.gates_max", MAX), ("resources.gate_nice", NICE)),
                 id="out of range"),
    pytest.param({"version": 1, "resources": {"gates_max": 2.0}}, (("resources.gates_max", MAX),),
                 id="a float is not an integer"),
    pytest.param({"version": 1, "resources": {"gates_max": "AUTO"}}, (("resources.gates_max", MAX),),
                 id="auto is lower case only"),
    pytest.param({"version": 1, "resources": {"mode": 1}}, (("resources.mode", MODE),), id="a number is not a mode"),
    pytest.param({"version": 1, "resources": 3}, (("resources", "must be a table"),), id="resources not a table"),
    pytest.param({"runs": 1, "resources": {"mode": "slow", "extra": "x", "gate_nice": -1}},
                 (VERSION, ("runs", "is not a known key"), ("resources.mode", MODE),
                  ("resources.extra", "is not a known key"), ("resources.gate_nice", NICE)),
                 id="several problems come together"),
])
def test_read_machine_config_refuses(document, problems):
    with pytest.raises(MachineConfigError) as caught:
        read_machine_config(document)

    assert caught.value.problems == problems
