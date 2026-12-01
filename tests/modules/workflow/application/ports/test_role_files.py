from operator import methodcaller
from pathlib import Path

import pytest

from tests.fakes.fake_role_files import FakeRoleFiles
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
CODER = RoleBundle(name="coder", system="Standing instructions for the coder role.\n", policy=POLICY)
BROKEN = RoleBundleError("system.md is empty", role="planner", path=Path("planner/system.md"))


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"reviewer": CODER, "coder": CODER}, methodcaller("names"), ["coder", "reviewer"], id="names come back sorted"),
    pytest.param({}, methodcaller("names"), [], id="no bundles have no names"),
    pytest.param({"coder": CODER}, methodcaller("load", "coder"), CODER, id="a held bundle loads"),
])
def test_the_fake(given, when, then):
    port: RoleFiles = FakeRoleFiles(given)
    assert when(port) == then


@pytest.mark.parametrize("given, name, reason", [
    pytest.param({"planner": BROKEN}, "planner", "system.md is empty", id="a held error raises"),
    pytest.param({"coder": CODER}, "archaeologist", "no such role bundle", id="an unknown name raises no such role bundle"),
])
def test_the_fake_refuses(given, name, reason):
    port: RoleFiles = FakeRoleFiles(given)
    with pytest.raises(RoleBundleError) as caught:
        port.load(name)
    assert (caught.value.reason, caught.value.role) == (reason, name)
