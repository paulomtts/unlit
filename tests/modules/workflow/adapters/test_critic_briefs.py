import re

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.roles import RoleBundle

CRITICS = ("spec_critic", "plan_critic")

SHARED = ("Verify every suspicion", "Fold every CONFIRMED fix", "blockers=true only")

CRITERIA = {
    "spec_critic": (
        "completeness",
        "consistency",
        "clarity",
        "scope",
        "YAGNI",
        "sibling subtasks",
    ),
    "plan_critic": (
        "completeness",
        "spec alignment",
        "decomposition",
        "buildability",
        "traces back to the SPEC",
    ),
}

VALIDATED_MARKER = "<!-- task-pipeline: validated -->"


def shipped(role: str) -> RoleBundle:
    return PackagedRoleFiles(LocalFiles()).load(role)


@pytest.mark.parametrize(
    "role, needle",
    [pytest.param(role, needle, id=f"the {role} brief names {needle!r}") for role in CRITICS for needle in CRITERIA[role] + SHARED],
)
def test_a_critic_brief_names_what_it_judges(role, needle):
    assert needle in shipped(role).system


def test_the_plan_critic_leaves_the_validated_marker_to_the_engine():
    text = shipped("plan_critic").system
    assert VALIDATED_MARKER not in text
    assert "task-pipeline: validated" not in text


@pytest.mark.parametrize(
    "role", [pytest.param(role, id=f"the {role} system text has no result contract or phase header") for role in CRITICS]
)
def test_a_critic_system_text_cannot_be_mistaken_for_brief_structure(role):
    text = shipped(role).system
    assert "## Result contract" not in text
    assert "```json" not in text
    assert not any(line.startswith(("# phase:", "# role:")) for line in text.splitlines())


@pytest.mark.parametrize("role", [pytest.param(role, id=f"the {role} brief has no unrendered interpolation") for role in CRITICS])
def test_a_critic_brief_has_no_unrendered_interpolation(role):
    assert "${" not in shipped(role).system


@pytest.mark.parametrize("role", [pytest.param(role, id=f"the {role} may only read, once, on sonnet") for role in CRITICS])
def test_a_critic_may_only_read(role):
    bundle = shipped(role)
    assert bundle.policy.allowed_tools == ["Read", "Grep", "Glob"]
    assert bundle.policy.max_attempts == 1
    assert bundle.policy.required_capabilities == []
    assert bundle.policy.default_model == {"claude": "sonnet"}
    assert bundle.methodology == {}


def test_there_is_no_generic_critic():
    with pytest.raises(RoleBundleError) as caught:
        PackagedRoleFiles(LocalFiles()).load("critic")
    assert (caught.value.reason, caught.value.role) == ("no such role bundle", "critic")


@pytest.mark.parametrize("role, inputs", [
    pytest.param("spec_critic", ("card", "spec_path"), id="the spec_critic brief names only the card and the spec"),
    pytest.param("plan_critic", ("spec_path", "plan_path"), id="the plan_critic brief names only the spec and the plan"),
])
def test_each_critic_brief_names_only_its_phases_inputs(role, inputs):
    named = set(re.findall(r"`## (\w+)`", shipped(role).system))
    assert named
    assert named <= set(inputs)
