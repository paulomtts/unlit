"""Guard: no source file of `unlit/` reaches a private attribute of a `pygents` registry."""

import re
from pathlib import Path

import pytest

PACKAGE = Path(__file__).parents[2] / "unlit"
PRIVATE_REGISTRY_ACCESS = re.compile(r"(AgentRegistry|ToolRegistry|HookRegistry)\._")


def test_no_private_registry_access_in_src():
    sources = sorted(PACKAGE.rglob("*.py"))
    offenders = [
        f"{path.relative_to(PACKAGE).as_posix()}:{number}"
        for path in sources
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1)
        if PRIVATE_REGISTRY_ACCESS.search(line)
    ]

    assert sources
    assert offenders == []


@pytest.mark.parametrize("line, private", [
    pytest.param("ToolRegistry._registry.clear()", True, id="a tool registry's private attribute"),
    pytest.param("names = AgentRegistry._registry", True, id="an agent registry's private attribute"),
    pytest.param("HookRegistry._global.append(hook)", True, id="a hook registry's private attribute"),
    pytest.param("ToolRegistry.get(name)", False, id="a public lookup"),
    pytest.param("AgentRegistry.unregister(name)", False, id="a public removal"),
])
def test_the_pattern_flags_only_private_attributes(line, private):
    assert (PRIVATE_REGISTRY_ACCESS.search(line) is not None) == private
