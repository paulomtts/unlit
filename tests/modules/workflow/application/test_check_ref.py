"""Integration: a ref probe in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO as REPO_PATH
from tests.modules.workflow.application.wired import wired
from unlit.modules.workflow.contract import CheckRef, GitFailed, RefChecked, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = str(REPO_PATH)
VERIFY = ("-C", REPO, "rev-parse", "--verify", "--quiet", "refs/heads/main")
MAIN_ABSENT = GitError("no output", argv=list(VERIFY), exit_code=1)
VERIFY_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(VERIFY), exit_code=128)
VERIFY_NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(VERIFY), exit_code=None)

CHECK_REF = [
    pytest.param({VERIFY: f"{'1' * 40}\n"}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(True), [VERIFY],
                 id="a ref that resolves exists"),
    pytest.param({VERIFY: MAIN_ABSENT}, CheckRef(Path(REPO), "refs/heads/main"), RefChecked(False), [VERIFY],
                 id="a ref git answers exit 1 for does not exist"),
    pytest.param({VERIFY: VERIFY_BROKE}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_BROKE), 128), [VERIFY],
                 id="a broken repository is a git failure never read as absent"),
    pytest.param({VERIFY: VERIFY_NO_GIT}, CheckRef(Path(REPO), "refs/heads/main"), GitFailed(str(VERIFY_NO_GIT), None), [VERIFY],
                 id="git that cannot start is a git failure never read as absent"),
    pytest.param({}, CheckRef(Path(REPO), "  "), StepRefused("check_ref needs a non-empty ref, got '  '"), [],
                 id="a blank ref is refused before git runs"),
    pytest.param({}, CheckRef(Path("repo"), "refs/heads/main"),
                 StepRefused("check_ref needs an absolute path for repo, got PosixPath('repo')"), [],
                 id="a relative repo is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", CHECK_REF)
def test_check_ref(given, when, then, calls):
    w = wired(git=given)

    assert (w.workflow.check_ref(when), [tuple(call) for call in w.fakes.git.calls]) == (then, calls)
