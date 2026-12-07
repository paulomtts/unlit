from pathlib import Path

import pytest

from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from unlit.modules.runs.application.logic.base_branch import CHECKED_OUT, LOCAL_BRANCHES, ORIGIN_HEAD, branch_probes
from unlit.modules.runs.application.services.base_branch_service import BaseBranchService
from unlit.modules.runs.domain.errors import BaseBranchError

REPO = Path("/w/repo")
SHA = "a" * 40 + "\n"
NO_DEFAULT = (
    "no --base-branch given and /w/repo has no default branch to derive (no origin/HEAD, no commits on the checked-out"
    " branch, no `master`); pass --base-branch. Existing branches: "
)


def heads(name: str) -> tuple[str, ...]:
    return branch_probes(name)[0]


def remote(name: str) -> tuple[str, ...]:
    return branch_probes(name)[1]


def at(*argvs: tuple[str, ...]) -> list[tuple[Path, tuple[str, ...]]]:
    return [(REPO, argv) for argv in argvs]


def resolved(given: dict[tuple[str, ...], str | None], when: tuple[Path, str | None]) -> tuple[object, FakeWorkflowSteps]:
    steps = FakeWorkflowSteps(given)
    try:
        outcome: object = BaseBranchService(steps).resolve(*when)
    except (BaseBranchError, ValueError) as error:
        outcome = (type(error).__name__, str(error))
    return outcome, steps


ROWS = [
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "main\n", heads("main"): SHA}, (REPO, None), "main",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("main")), id="defaults-to-the-checked-out-main"),
    pytest.param({ORIGIN_HEAD: "origin/trunk\n", CHECKED_OUT: "feature\n", heads("trunk"): SHA}, (REPO, None), "trunk",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("trunk")), id="origin-head-wins-over-the-checked-out-branch"),
    pytest.param({ORIGIN_HEAD: "origin/trunk\n", CHECKED_OUT: "main\n", heads("trunk"): None, remote("trunk"): SHA},
                 (REPO, None), "trunk",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("trunk"), remote("trunk")), id="origin-head-on-the-remote-only"),
    pytest.param({ORIGIN_HEAD: "origin/gone\n", CHECKED_OUT: "main\n", heads("gone"): None, remote("gone"): None,
                  heads("main"): SHA},
                 (REPO, None), "main",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("gone"), remote("gone"), heads("main")),
                 id="dangling-origin-head-falls-back"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "master\n", heads("master"): SHA}, (REPO, None), "master",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master")), id="master-checked-out"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): SHA}, (REPO, None), "master",
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master")), id="master-when-detached"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: "main\n", heads("main"): None, remote("main"): None,
                  heads("master"): None, remote("master"): None, LOCAL_BRANCHES: ""},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("main"), remote("main"), heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="no-default-on-an-unborn-branch"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): None, remote("master"): None,
                  LOCAL_BRANCHES: "develop\nfeature\n"},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "develop, feature"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="no-default-lists-the-branches"),
    pytest.param({ORIGIN_HEAD: None, CHECKED_OUT: None, heads("master"): None, remote("master"): None,
                  LOCAL_BRANCHES: None},
                 (REPO, None), ("BaseBranchError", NO_DEFAULT + "none"),
                 at(ORIGIN_HEAD, CHECKED_OUT, heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="not-a-git-repository"),
    pytest.param({heads("develop"): SHA}, (REPO, "develop"), "develop",
                 at(heads("develop")), id="explicit-local-branch-kept"),
    pytest.param({heads("release"): None, remote("release"): SHA}, (REPO, "release"), "release",
                 at(heads("release"), remote("release")), id="explicit-remote-branch-kept"),
    pytest.param({heads("release/1.2"): None, remote("release/1.2"): SHA}, (REPO, "release/1.2"), "release/1.2",
                 at(heads("release/1.2"), remote("release/1.2")), id="explicit-slashed-branch-kept"),
    pytest.param({heads("master"): None, remote("master"): None, LOCAL_BRANCHES: "develop\nmain\n"},
                 (REPO, "master"),
                 ("BaseBranchError", "--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main"),
                 at(heads("master"), remote("master"), LOCAL_BRANCHES), id="explicit-missing-refused-listing-branches"),
    pytest.param({heads("master"): None, remote("master"): None, LOCAL_BRANCHES: ""},
                 (REPO, "master"),
                 ("BaseBranchError", "--base-branch 'master' is not a branch of /w/repo; existing branches: none"),
                 at(heads("master"), remote("master"), LOCAL_BRANCHES),
                 id="explicit-missing-in-a-repository-with-no-branches"),
    pytest.param({heads(""): None, remote(""): None, LOCAL_BRANCHES: "main\n"},
                 (REPO, ""),
                 ("BaseBranchError", "--base-branch '' is not a branch of /w/repo; existing branches: main"),
                 at(heads(""), remote(""), LOCAL_BRANCHES), id="explicit-empty-name-refused"),
    pytest.param({}, (Path("repo"), None), ("ValueError", "resolve needs an absolute repo, got PosixPath('repo')"),
                 [], id="relative-repo-refused"),
]


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_resolve(given, when, then, calls):
    outcome, steps = resolved(given, when)
    assert (outcome, steps.calls) == (then, calls)
