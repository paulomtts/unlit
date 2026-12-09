import pytest

from unlit.modules.workflow.application.logic.phase_role import BASE_ROLE, base_role, phase_role
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read", "Edit"], default_model={"claude": "sonnet", "codex": "gpt-5"}, max_attempts=2)
REVIEWER_POLICY = Policy(allowed_tools=["Read", "Bash"], default_model={"claude": "opus"}, max_attempts=1)
CODER = RoleBundle(name="coder", system="# Coder\n", policy=POLICY, methodology={"tdd.md": "# TDD\n"})
REVIEWER = RoleBundle(name="reviewer", system="# Reviewer\n", policy=REVIEWER_POLICY,
                      methodology={"reviewing.md": "# Reviewing\n"})
BUNDLES = ("coder", "reviewer")
PROMPT = "# Security\n\nLook for secrets in the diff.\n"
MODEL = "claude-opus-5-5"


def a_phase(role: str = "coder", **fields) -> AgentPhase:
    return AgentPhase(name="implement", role=role, inputs=(), result=None, **fields)


@pytest.mark.parametrize("phase, name", [
    pytest.param(a_phase(), "coder", id="a bundle with neither is itself"),
    pytest.param(a_phase(prompt=PROMPT), "coder", id="a bundle with a prompt is itself"),
    pytest.param(a_phase("security"), "security", id="no bundle with neither is still itself"),
    pytest.param(a_phase("security", prompt=PROMPT), "reviewer", id="no bundle with a prompt is the reviewer"),
    pytest.param(a_phase("security", model=MODEL), "reviewer", id="no bundle with a model is the reviewer"),
])
def test_base_role(phase, name):
    assert base_role(phase, BUNDLES) == name


@pytest.mark.parametrize("phase, base, expected, same", [
    pytest.param(a_phase(), CODER, CODER, True, id="neither prompt nor model is the base itself"),
    pytest.param(a_phase(prompt=PROMPT), CODER,
                 RoleBundle(name="coder", system=PROMPT, policy=POLICY, methodology={}), False,
                 id="a prompt replaces system and methodology"),
    pytest.param(a_phase(model=MODEL), CODER,
                 RoleBundle(name="coder", system="# Coder\n", methodology={"tdd.md": "# TDD\n"},
                            policy=POLICY.model_copy(update={"default_model": {"claude": MODEL, "codex": "gpt-5"}})),
                 False, id="a model is the default harness's"),
    pytest.param(a_phase("security", prompt=PROMPT, model=MODEL), REVIEWER,
                 RoleBundle(name="security", system=PROMPT, methodology={},
                            policy=REVIEWER_POLICY.model_copy(update={"default_model": {"claude": MODEL}})),
                 False, id="a role that is no bundle is the reviewer's under its own name"),
])
def test_phase_role(phase, base, expected, same):
    role = phase_role(phase, base, "claude")

    assert (role, role is base) == (expected, same)


def test_an_own_step_with_no_model_runs_on_the_reviewers():
    phase = a_phase("security", prompt=PROMPT)

    role = phase_role(phase, REVIEWER, "claude")

    assert (base_role(phase, BUNDLES), BASE_ROLE) == ("reviewer", "reviewer")
    assert (role.name, role.policy, role.system, role.methodology) == ("security", REVIEWER_POLICY, PROMPT, {})


def test_a_model_for_a_harness_the_policy_lacks_is_added():
    role = phase_role(a_phase(model=MODEL), CODER, "fake")

    assert role.policy.default_model == {"claude": "sonnet", "codex": "gpt-5", "fake": MODEL}
    assert (role.policy.allowed_tools, role.policy.max_attempts) == (POLICY.allowed_tools, POLICY.max_attempts)
