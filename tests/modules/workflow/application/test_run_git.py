"""Integration: one git command run in a repository, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.wired import REPO as REPO_PATH
from tests.modules.workflow.application.wired import wired
from unlit.modules.workflow.contract import GitFailed, GitRan, RunGit, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REPO = str(REPO_PATH)
HEAD = ("symbolic-ref", "--quiet", "--short", "HEAD")
HEAD_ARGV = ("-C", REPO, *HEAD)
LOG = ("log", "-1", "--format=%H %s")
LOG_ARGV = ("-C", REPO, *LOG)
NO_HEAD = GitError("no output", argv=list(HEAD_ARGV), exit_code=1)
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(HEAD_ARGV),
                            exit_code=128)
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(HEAD_ARGV), exit_code=None)

RUN_GIT = [
    pytest.param({HEAD_ARGV: "main\n"}, RunGit(Path(REPO), HEAD), GitRan("main\n"), [HEAD_ARGV],
                 id="git exiting 0 answers its whole stdout with the trailing newline kept"),
    pytest.param({LOG_ARGV: f"{'1' * 40} first commit\n"}, RunGit(Path(REPO), LOG), GitRan(f"{'1' * 40} first commit\n"), [LOG_ARGV],
                 id="an argument holding a space reaches git as one argument"),
    pytest.param({HEAD_ARGV: NO_HEAD}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_HEAD), 1), [HEAD_ARGV],
                 id="git exiting 1 is a git failure carrying exit code 1"),
    pytest.param({HEAD_ARGV: NOT_A_REPOSITORY}, RunGit(Path(REPO), HEAD), GitFailed(str(NOT_A_REPOSITORY), 128), [HEAD_ARGV],
                 id="git exiting 128 is a git failure carrying exit code 128"),
    pytest.param({HEAD_ARGV: NO_GIT}, RunGit(Path(REPO), HEAD), GitFailed(str(NO_GIT), None), [HEAD_ARGV],
                 id="git that cannot start is a git failure with no exit code"),
    pytest.param({}, RunGit(Path("rel/repo"), HEAD),
                 StepRefused("run_git needs an absolute path for repo, got PosixPath('rel/repo')"), [],
                 id="a relative repo is refused before git runs"),
    pytest.param({}, RunGit(Path("  "), HEAD), StepRefused("run_git needs an absolute path for repo, got PosixPath('  ')"), [],
                 id="a blank repo is refused before git runs"),
    pytest.param({}, RunGit(Path(REPO), ()), StepRefused("run_git needs at least one git argument, got ()"), [],
                 id="no git argument is refused before git runs"),
]


@pytest.mark.parametrize("given, when, then, calls", RUN_GIT)
def test_run_git(given, when, then, calls):
    w = wired(git=given)

    assert (w.workflow.run_git(when), [tuple(call) for call in w.fakes.git.calls]) == (then, calls)
