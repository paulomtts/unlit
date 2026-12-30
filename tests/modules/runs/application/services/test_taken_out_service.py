"""Integration: what an integration branch holds of the cards' work no story's tip holds, over real git."""

import subprocess
from collections.abc import Callable

import pytest

from tests.fakes.edges import REPO
from tests.modules.runs.application.wired import a_repository, git, wired
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.taken_out_service import TakenOutService
from unlit.modules.runs.domain.integration import TakenOut

BRANCH = "m7-integrate"
WT = worktree_for(REPO, BRANCH)
A, B, C = (f"m7/task-{name}" for name in "abc")
OWN = {A: ["a.txt=a\n"], B: ["b.txt=b\n"], C: ["c.txt=c\n"], "hotfix": ["h.txt=h\n"]}
CLASH = {A: ["same.txt=a\n"], B: ["same.txt=b\n"], C: ["c.txt=c\n"]}
DIRTY = f"what {WT} holds and no commit of {BRANCH} does"


def sha(ref: str) -> str:
    return git(REPO, "rev-parse", ref).strip()


def join(*names: str) -> None:
    """Merge each of `names` into `BRANCH` in `WT`, made on `main` first when missing, a conflict settled by hand."""
    if not WT.exists():
        git(REPO, "worktree", "add", "-q", "-b", BRANCH, str(WT), "main")
    for name in names:
        try:
            git(WT, "merge", "-q", "--no-ff", "--no-edit", name)
        except subprocess.CalledProcessError:
            (WT / "same.txt").write_text("settled by hand\n", encoding="utf-8")
            git(WT, "commit", "-q", "-a", "--no-edit")


def committed(name: str) -> None:
    (WT / name).write_text(f"{name}\n", encoding="utf-8")
    git(WT, "add", name)
    git(WT, "commit", "-q", "-m", f"add {name}")


def asked(*tips: str) -> TakenOut | None:
    w = wired()
    return TakenOutService(w.app.ports.runs.steps, w.fakes.clock).set_aside(REPO, WT, BRANCH, "main", "m7", tips)


def nothing() -> None:
    pass


def landed() -> None:
    join(A, B)
    git(REPO, "merge", "-q", "--ff-only", BRANCH)


def moved_on() -> None:
    join(A, B)
    git(REPO, "worktree", "add", "-q", str(REPO.parent / "b"), B)
    git(REPO.parent / "b", "commit", "-q", "--allow-empty", "-m", "more")


@pytest.mark.parametrize("before, tips", [
    pytest.param(nothing, (A,), id="no integration branch"),
    pytest.param(lambda: join(A, B), (A, B), id="every tip still there"),
    pytest.param(moved_on, (A, B), id="a tip that grew"),
    pytest.param(landed, (A,), id="work the base holds"),
    pytest.param(lambda: join(A, "hotfix"), (A,), id="a branch that is no card's"),
])
def test_a_branch_that_holds_no_work_taken_out_is_left_as_it_is(before: Callable[[], None], tips):
    a_repository(OWN)
    before()
    tip = git(REPO, "for-each-ref", f"refs/heads/{BRANCH}")

    assert (asked(*tips), git(REPO, "for-each-ref", f"refs/heads/{BRANCH}"), git(REPO, "for-each-ref", "refs/unlit")) == (
        None, tip, "",
    )


def b_deleted() -> None:
    join(A, B)
    git(REPO, "branch", "-D", B)


def worktree_removed() -> None:
    join(A, B)
    git(REPO, "worktree", "remove", str(WT))


@pytest.mark.parametrize("branches, before, tips, cut, names", [
    pytest.param(OWN, lambda: join(A, B), (A,), 0, (B,), id="the last merge"),
    pytest.param(OWN, lambda: join(B, A, C), (A, C), 2, (B,), id="the first merge, clean ones after it"),
    pytest.param(OWN, lambda: join(A, B), (), 1, (A, B), id="every story"),
    pytest.param(OWN, b_deleted, (A,), 0, (B,), id="a branch deleted since"),
    pytest.param(OWN, worktree_removed, (A,), 0, (B,), id="a worktree removed since"),
    pytest.param(CLASH, lambda: join(A, B), (A,), 0, (B,), id="a conflict settled for the work itself"),
    pytest.param(CLASH, lambda: join(A, B, C), (A, B), 0, (C,), id="a conflict settled before it"),
])
def test_the_branch_is_cut_again_just_before_the_work_taken_out(branches, before: Callable[[], None], tips, cut, names):
    a_repository(branches)
    before()
    tip, kept = sha(BRANCH), sha(f"{BRANCH}~{cut + 1}")

    taken = asked(*tips)

    assert taken == TakenOut(names, kept, f"refs/unlit/stale/{BRANCH}/{tip[:8]}-20260101T000000Z")
    assert (sha(taken.ref), sha(BRANCH), sha("main"), git(WT, "status", "--porcelain")) == (tip, kept, sha("main"), "")


def edited() -> None:
    join(A, B)
    (WT / "a.txt").write_text("half a repair\n", encoding="utf-8")


def on_another_branch() -> None:
    join(A, B)
    git(WT, "checkout", "-q", "-b", "elsewhere")


def with_a_commit() -> None:
    join(B, A)
    committed("repair.txt")


@pytest.mark.parametrize("branches, before, tips, commits", [
    pytest.param(OWN, with_a_commit, (A,), lambda: (f"{sha(BRANCH)[:8]} (add repair.txt)",), id="a commit of its own"),
    pytest.param(CLASH, lambda: join(A, B), (B,), lambda: (f"{sha(BRANCH)[:8]} (Merge branch '{B}' into {BRANCH})",),
                 id="a conflict settled for a story that stays"),
    pytest.param(OWN, lambda: join(B, "hotfix"), (A,), lambda: (f"{sha(BRANCH)[:8]} (Merge branch 'hotfix' into {BRANCH})",),
                 id="a branch that is no card's"),
    pytest.param(OWN, edited, (A,), lambda: (DIRTY,), id="an edit nobody committed"),
    pytest.param(OWN, on_another_branch, (A,), lambda: (DIRTY,), id="another branch checked out"),
])
def test_a_branch_whose_cut_would_drop_other_work_is_left_as_it_is(branches, before: Callable[[], None], tips, commits):
    a_repository(branches)
    before()
    tip, status = sha(BRANCH), git(WT, "status", "--porcelain")

    taken = asked(*tips)

    assert (taken.ref, taken.commits) == (None, commits())
    assert (sha(BRANCH), git(WT, "status", "--porcelain"), git(REPO, "for-each-ref", "refs/unlit")) == (tip, status, "")


def test_a_merge_in_progress_is_left_to_the_merge_of_the_first_tip():
    a_repository(CLASH)
    join(C, A)
    with pytest.raises(subprocess.CalledProcessError):
        git(WT, "merge", "--no-edit", B)

    assert (asked(A, B), git(WT, "rev-parse", "MERGE_HEAD").strip()) == (None, sha(B))
