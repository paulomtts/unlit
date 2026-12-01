import pytest

from unlit.infra.files import LocalFiles
from unlit.modules.workflow.adapters.packaged_role_files import PackagedRoleFiles
from unlit.modules.workflow.domain.roles import RoleBundle

DOCUMENT_ROLES = ("spec_author", "planner", "spec_critic", "plan_critic")

DO_NOT_COMMIT = (
    "Never run `git commit`",
    "docs_commit",
    "Plan-Hash",
    "unless the repository git-ignores them",
)

CRITIC_PARAGRAPH = {
    "spec_critic": (
        "Never run `git commit`. Folding fixes into the spec file is the whole"
        " job: the workflow's `docs_commit` step commits the spec and the plan"
        " together, with the `Plan-Hash` trailer that ties them to the finished"
        " plan, unless the repository git-ignores them."
    ),
    "plan_critic": (
        "Never run `git commit`. Folding fixes into the plan file is the whole"
        " job: the workflow's `docs_commit` step commits the spec and the plan"
        " together, with the `Plan-Hash` trailer that ties them to the finished"
        " plan, unless the repository git-ignores them."
    ),
}


def shipped(role: str) -> RoleBundle:
    return PackagedRoleFiles(LocalFiles()).load(role)


@pytest.mark.parametrize(
    "role, needle",
    [pytest.param(role, needle, id=f"the {role} brief says {needle!r}") for role in DOCUMENT_ROLES for needle in DO_NOT_COMMIT],
)
def test_a_document_role_says_it_never_commits(role, needle):
    assert needle in shipped(role).system


def test_the_planner_keeps_the_commit_step_it_writes_for_the_engineer():
    text = shipped("planner").system
    assert "a commit at the" in text
    assert "not one you run" in text


def test_the_spec_author_leaves_the_commit_steps_to_the_engineer():
    assert "are for the engineer who executes the plan" in shipped("spec_author").system


@pytest.mark.parametrize(
    "role",
    [pytest.param(role, id=f"the {role} says it never commits in one line") for role in sorted(CRITIC_PARAGRAPH)],
)
def test_a_critic_says_it_never_commits_in_one_line(role):
    assert CRITIC_PARAGRAPH[role] in shipped(role).system.splitlines()
