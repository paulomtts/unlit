import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import a_repository, git, wired
from unlit.modules.runs.application.logic.card_branch import holds_other_work, lacks_base
from unlit.modules.runs.application.services.card_branch_service import CardBranchService
from unlit.modules.runs.domain.errors import CardBranchError, WorkflowStepError

ROOT = REPO
WORKTREE = REPO / ".claude/worktrees/m9/task-c"
CARD = "m9/task-c"
A, B = "m9/task-a", "m9/task-b"


def checked(base: str = "main") -> str | None:
    service = CardBranchService(wired(repository=ROOT).app.ports.runs.steps)
    try:
        service.refuse_misfit(ROOT, branch=CARD, base_branch=base, worktree=WORKTREE)
    except CardBranchError as error:
        return str(error)
    return None


@pytest.mark.parametrize("branches, cut_from, base, refusal", [
    pytest.param({}, {}, "main", None, id="no branch yet"),
    pytest.param({CARD: ["c1"]}, {}, "gone", None, id="a base that resolves nowhere is left to the run"),
    pytest.param({CARD: ["c1"]}, {}, "main", None, id="only its own commits on a base that may have moved"),
    pytest.param(
        {A: ["a1"], B: ["b1", "b2"], CARD: []}, {B: A, CARD: B}, "main", holds_other_work(CARD, "main", B, [A, B]),
        id="stacked on two cards, run on main",
    ),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {CARD: B}, B, None, id="stacked on its base"),
    pytest.param({B: ["b1"], CARD: ["c1"]}, {}, B, lacks_base(CARD, B, WORKTREE), id="a stack base it does not hold"),
    pytest.param(
        {f"origin/{B}": ["b1"], B: ["b2"], CARD: ["c1"]}, {B: f"origin/{B}", CARD: f"origin/{B}"}, B, None,
        id="a fetched base is what the branch is held against",
    ),
])
def test_refuse_misfit(branches, cut_from, base, refusal):
    a_repository(branches, cut_from=cut_from)

    assert checked(base) == refusal


def test_a_git_that_cannot_list_the_branches_is_an_error():
    a_repository({CARD: ["c1"]})
    text = SANDBOX / "blob.txt"
    text.write_text("not a commit\n", encoding="utf-8")
    git(REPO, "tag", "v", git(REPO, "hash-object", "-w", str(text)).strip())

    with pytest.raises(WorkflowStepError, match="for-each-ref"):
        checked("v")
