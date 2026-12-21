import subprocess
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import a_repository, git, wired
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.domain.errors import BaseBranchError

NO_DEFAULT = (
    f"no --base-branch given and {REPO} has no default branch to derive (no origin/HEAD, no commits on the"
    " checked-out branch, no `master`); pass --base-branch. Existing branches: "
)


def not_a_branch(name: str, listed: str) -> str:
    return f"--base-branch {name!r} is not a branch of {REPO}; existing branches: {listed}"


def origin_head(branch: str) -> None:
    git(REPO, "symbolic-ref", "refs/remotes/origin/HEAD", f"refs/remotes/origin/{branch}")


def only_main() -> None:
    a_repository()


def trunk_on_origin_head_feature_checked_out() -> None:
    a_repository({"trunk": ["t1"], "feature": ["f1"]})
    git(REPO, "update-ref", "refs/remotes/origin/trunk", "trunk")
    origin_head("trunk")
    git(REPO, "checkout", "-q", "feature")


def trunk_on_the_remote_only() -> None:
    a_repository({"origin/trunk": ["t1"]})
    origin_head("trunk")


def origin_head_to_a_gone_branch() -> None:
    a_repository()
    origin_head("gone")


def master_checked_out() -> None:
    a_repository()
    git(REPO, "branch", "-m", "main", "master")


def master_detached() -> None:
    master_checked_out()
    git(REPO, "checkout", "-q", "--detach", "master")


def unborn() -> None:
    REPO.mkdir()
    git(REPO, "init", "-q", "-b", "main")


def develop_and_feature_detached() -> None:
    a_repository({"develop": ["d1"], "feature": ["f1"]})
    git(REPO, "checkout", "-q", "--detach", "main")
    git(REPO, "branch", "-q", "-D", "main")


def a_plain_folder() -> None:
    REPO.mkdir()


def develop() -> None:
    a_repository({"develop": ["d1"]})


def release_on_the_remote() -> None:
    a_repository({"origin/release": ["r1"]})


def slashed_release_on_the_remote() -> None:
    a_repository({"origin/release/1.2": ["r1"]})


def nothing() -> None:
    return None


def snapshot() -> tuple[int, str, int, str]:
    refs = subprocess.run(
        ["git", "-C", str(REPO), "for-each-ref", "--format=%(refname) %(objectname) %(symref)"],
        capture_output=True, text=True, check=False,
    )
    status = subprocess.run(["git", "-C", str(REPO), "status", "--porcelain"], capture_output=True, text=True, check=False)
    return refs.returncode, refs.stdout, status.returncode, status.stdout


def resolved(when: tuple[Path, str | None]) -> object:
    service = BaseBranchService(wired(repository=REPO).app.ports.runs.steps)
    try:
        return service.resolve(*when)
    except (BaseBranchError, ValueError) as error:
        return type(error).__name__, str(error)


ROWS = [
    pytest.param(only_main, (REPO, None), "main", id="defaults-to-the-checked-out-main"),
    pytest.param(trunk_on_origin_head_feature_checked_out, (REPO, None), "trunk",
                 id="origin-head-wins-over-the-checked-out-branch"),
    pytest.param(trunk_on_the_remote_only, (REPO, None), "trunk", id="origin-head-on-the-remote-only"),
    pytest.param(origin_head_to_a_gone_branch, (REPO, None), "main", id="dangling-origin-head-falls-back"),
    pytest.param(master_checked_out, (REPO, None), "master", id="master-checked-out"),
    pytest.param(master_detached, (REPO, None), "master", id="master-when-detached"),
    pytest.param(unborn, (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"), id="no-default-on-an-unborn-branch"),
    pytest.param(develop_and_feature_detached, (REPO, None), ("BaseBranchError", NO_DEFAULT + "develop, feature"),
                 id="no-default-lists-the-branches"),
    pytest.param(a_plain_folder, (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"), id="not-a-git-repository"),
    pytest.param(develop, (REPO, "develop"), "develop", id="explicit-local-branch-kept"),
    pytest.param(release_on_the_remote, (REPO, "release"), "release", id="explicit-remote-branch-kept"),
    pytest.param(slashed_release_on_the_remote, (REPO, "release/1.2"), "release/1.2",
                 id="explicit-slashed-branch-kept"),
    pytest.param(develop, (REPO, "master"), ("BaseBranchError", not_a_branch("master", "develop, main")),
                 id="explicit-missing-refused-listing-branches"),
    pytest.param(unborn, (REPO, "master"), ("BaseBranchError", not_a_branch("master", "none")),
                 id="explicit-missing-in-a-repository-with-no-branches"),
    pytest.param(only_main, (REPO, ""), ("BaseBranchError", not_a_branch("", "main")),
                 id="explicit-empty-name-refused"),
    pytest.param(nothing, (Path("repo"), None), ("ValueError", "resolve needs an absolute repo, got PosixPath('repo')"),
                 id="relative-repo-refused"),
]


@pytest.mark.parametrize("given, when, then", ROWS)
def test_resolve(given, when, then, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(SANDBOX))
    given()
    before = snapshot()

    assert (resolved(when), snapshot()) == (then, before)
