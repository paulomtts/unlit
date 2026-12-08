import re

import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.roles import RoleBundle

PHASE_LINE = re.compile(r"^# phase: ", re.M)
SHIPPED = ["coder", "explorer", "fixer", "plan_critic", "planner", "resolver", "reviewer", "spec_author", "spec_critic"]


def shipped(role: str) -> RoleBundle:
    return PackagedRoleFiles(LocalFiles()).load(role)


def test_the_roles_a_card_dispatches_are_shipped():
    assert {"coder", "resolver", "explorer", "reviewer"} <= set(PackagedRoleFiles(LocalFiles()).names())


@pytest.mark.parametrize("role", [pytest.param(role, id=f"the {role} text cannot break the brief structure") for role in SHIPPED])
def test_a_shipped_role_text_cannot_break_the_brief_structure(role):
    bundle = shipped(role)

    assert PHASE_LINE.findall(bundle.system) == []
    assert "## Process safety" not in bundle.system
    assert [name for name, text in bundle.methodology.items() if PHASE_LINE.search(text)] == []


@pytest.mark.parametrize("needle", [
    pytest.param("`Plan-Hash: <hash>`", id="the coder is told the trailer"),
    pytest.param("Never compute the hash yourself", id="the coder is told never to compute the hash"),
    pytest.param("Never leave a commit untagged", id="the coder is told never to leave a commit untagged"),
])
def test_the_coder_text_states_the_trailer_rule(needle):
    assert needle in shipped("coder").system


@pytest.mark.parametrize("needle", [
    pytest.param("git log <base_branch>..HEAD", id="the coder reads its earlier commits"),
    pytest.param("Continue from the next uncompleted plan step", id="the coder resumes from the next step"),
    pytest.param("`blocked: true`", id="the coder can report itself blocked"),
    pytest.param("`blocked_reason`", id="the coder says why it is blocked"),
    pytest.param("Never rewrite, amend, squash or delete them.", id="the coder never rewrites earlier commits"),
    pytest.param("committed by the engine", id="the engine commits the documents"),
    pytest.param("unless this repository git-ignores them", id="the documents are committed unless git-ignored"),
    pytest.param("do not add, force-add, commit or amend", id="the coder does not commit the documents"),
])
def test_the_coder_text_states_the_resume_rule_and_who_commits_the_documents(needle):
    assert needle in shipped("coder").system
