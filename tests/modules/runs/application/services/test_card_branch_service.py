from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.logic.card_branch import holds_other_work, lacks_base
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.domain.errors import CardBranchError, WorkflowStepError

ROOT = Path("/w/repo")
WORKTREE = Path("/w/wt")
CARD = "m9/task-c"
A, B = "m9/task-a", "m9/task-b"
REF = f"refs/heads/{CARD}"


def listing(*bases: str) -> tuple[str, ...]:
    unmerged = tuple(word for base in bases for word in ("--no-merged", base))
    return ("for-each-ref", "--format=%(refname)", "--merged", REF, *unmerged, "refs/heads/")


def count(name: str) -> tuple[str, ...]:
    return ("rev-list", "--count", f"refs/heads/{name}..{REF}")


def ancestor(base: str) -> tuple[str, ...]:
    return ("merge-base", "--is-ancestor", base, REF)


def a_repository(base: str = "main", *, origin: bool = False, answers: dict | None = None) -> FakeWorkflowSteps:
    return FakeWorkflowSteps(answers or {}, refs={REF: True, base: True, f"origin/{base}": origin})


def checked(steps: FakeWorkflowSteps, base: str = "main") -> str | None:
    try:
        CardBranchService(steps).refuse_misfit(ROOT, branch=CARD, base_branch=base, worktree=WORKTREE)
    except CardBranchError as error:
        return str(error)
    return None


@pytest.mark.parametrize("steps, base, refusal", [
    pytest.param(FakeWorkflowSteps(refs={REF: False}), "main", None, id="no branch yet"),
    pytest.param(FakeWorkflowSteps(refs={REF: True, "gone": False, "origin/gone": False}), "gone", None,
                 id="a base that resolves nowhere is left to the run"),
    pytest.param(a_repository(answers={listing("main"): f"{REF}\n"}), "main", None,
                 id="only its own commits on a base that may have moved"),
    pytest.param(
        a_repository(answers={
            listing("main"): f"refs/heads/{A}\nrefs/heads/{B}\n{REF}\n", count(A): "2\n", count(B): "0\n",
        }),
        "main", holds_other_work(CARD, "main", B, [A, B]), id="stacked on two cards, run on main",
    ),
    pytest.param(a_repository(B, answers={listing(B): f"{REF}\n", ancestor(B): ""}), B, None, id="stacked on its base"),
    pytest.param(a_repository(B, answers={listing(B): "", ancestor(B): None}), B, lacks_base(CARD, B, WORKTREE),
                 id="a stack base it does not hold"),
    pytest.param(
        a_repository(B, origin=True, answers={listing(B, f"origin/{B}"): "", ancestor(f"origin/{B}"): ""}), B, None,
        id="a fetched base is what the branch is held against",
    ),
])
def test_refuse_misfit(steps, base, refusal):
    assert checked(steps, base) == refusal


def test_a_git_that_cannot_list_the_branches_is_an_error():
    with pytest.raises(WorkflowStepError):
        checked(a_repository(answers={listing("main"): None}))
