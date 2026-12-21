"""Integration: a repository refresh under its git lock, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.services.worktree_answers import LOCK, REPO, UNLOCK, Watched, journal
from tests.modules.workflow.application.wired import lock_path, no_wait_controller, wired
from unlit.modules.workflow.contract import GitFailed, RefreshRepository, RepositoryBusy, RepositoryRefreshed, StepRefused
from unlit.modules.workflow.domain.errors import GitError

REMOTE = ("-C", REPO, "remote")
FETCH = ("-C", REPO, "fetch", "origin")
PRUNE = ("-C", REPO, "worktree", "prune")
REMOTE_BROKE = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(REMOTE), exit_code=128)
FETCH_BROKE = GitError("fatal: unable to access 'https://example.invalid/repo.git/': Could not resolve host", argv=list(FETCH),
                       exit_code=128)
PRUNE_BROKE = GitError("error: could not lock config file .git/config", argv=list(PRUNE), exit_code=255)
BUSY_MESSAGE = f"timed out after 0s waiting for the git lock {lock_path(REPO)}"

REFRESH = [
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(True),
                 [LOCK, REMOTE, FETCH, PRUNE, UNLOCK], id="a repository with origin is fetched and pruned under one lock hold"),
    pytest.param({REMOTE: "upstream\norigin\n", FETCH: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)),
                 RepositoryRefreshed(True), [LOCK, REMOTE, FETCH, PRUNE, UNLOCK], id="origin among other remotes is fetched"),
    pytest.param({REMOTE: "upstream\norigin-mirror\n", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(False),
                 [LOCK, REMOTE, PRUNE, UNLOCK], id="remotes that are not exactly origin are never fetched"),
    pytest.param({REMOTE: "", PRUNE: ""}, (), RefreshRepository(Path(REPO)), RepositoryRefreshed(False),
                 [LOCK, REMOTE, PRUNE, UNLOCK], id="a repository with no remote is only pruned"),
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: ""}, (REPO,), RefreshRepository(Path(REPO)),
                 RepositoryBusy(REPO, BUSY_MESSAGE), [], id="a busy lock is reported and no git runs"),
    pytest.param({REMOTE: "origin\n", FETCH: FETCH_BROKE, PRUNE: ""}, (), RefreshRepository(Path(REPO)),
                 GitFailed(str(FETCH_BROKE), 128), [LOCK, REMOTE, FETCH, UNLOCK],
                 id="a failing fetch is reported with no prune and the lock released"),
    pytest.param({REMOTE: REMOTE_BROKE}, (), RefreshRepository(Path(REPO)), GitFailed(str(REMOTE_BROKE), 128),
                 [LOCK, REMOTE, UNLOCK], id="a failing remote listing is reported and nothing after it runs"),
    pytest.param({REMOTE: "origin\n", FETCH: "", PRUNE: PRUNE_BROKE}, (), RefreshRepository(Path(REPO)),
                 GitFailed(str(PRUNE_BROKE), 255), [LOCK, REMOTE, FETCH, PRUNE, UNLOCK],
                 id="a failing prune is reported and the lock released"),
    pytest.param({}, (), RefreshRepository(Path("repo")),
                 StepRefused("refresh_repository needs an absolute path for repo, got PosixPath('repo')"), [],
                 id="a relative repo is refused before the lock or git"),
]


@pytest.mark.parametrize("given, busy, when, then, calls", REFRESH)
def test_refresh_repository(given, busy, when, then, calls):
    w = wired(git=given, busy=busy)
    watched = Watched(w.fakes.git, REPO, busy=REPO in busy)

    result = no_wait_controller(w, watched).refresh_repository(when)

    assert (result, [tuple(call) for call in journal(w.fakes.git, watched)]) == (then, calls)


def test_only_the_fetch_is_given_a_time_limit():
    w = wired(git={REMOTE: "origin\n", FETCH: "", PRUNE: ""})

    w.workflow.refresh_repository(RefreshRepository(Path(REPO)))

    assert [(tuple(argv), timeout) for argv, timeout in w.fakes.git.timeouts] == [(FETCH, 600.0)]
