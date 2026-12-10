import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.worktree_answers import (
    ANCESTOR,
    BASE,
    BEHIND,
    LIST,
    LOCAL_REF,
    LOCK,
    NEW,
    NOT_ANCESTOR,
    OLD,
    ONLY_REPO_LISTING,
    PARSE_LOCAL,
    PARSE_ORIGIN,
    REPO,
    STALE_PROBES,
    UNLOCK,
    UPDATE_REF,
    VERIFY_LOCAL,
    VERIFY_ORIGIN,
    Watched,
    journal,
    merge,
    porcelain,
    status,
)
from tests.modules.workflow.application.wired import no_wait_lock, wired
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

SPACED = str(SANDBOX / "base wt")
BUSY = RepositoryLockTimeoutError("timed out", repo=REPO)
NOWHERE = porcelain((REPO, "other"))
LINKED = porcelain((REPO, "other"), (SPACED, BASE))
MERGED_HERE = [*STALE_PROBES, LOCK, LIST, status(), merge(), UNLOCK]
MISSING_LOCAL = GitError("no output", argv=list(VERIFY_LOCAL), exit_code=1)
MISSING_ORIGIN = GitError("no output", argv=list(VERIFY_ORIGIN), exit_code=1)
PARSE_FAILED = GitError(f"fatal: ambiguous argument '{LOCAL_REF}': unknown revision", argv=list(PARSE_LOCAL), exit_code=128)
LIST_FAILED = GitError("fatal: not a git repository", argv=list(LIST), exit_code=128)
STATUS_FAILED = GitError("fatal: not a git repository", argv=list(status()), exit_code=128)
CAS_REFUSED = GitError(
    f"fatal: update_ref failed for ref '{LOCAL_REF}': cannot lock ref '{LOCAL_REF}': is at {NEW} but expected {OLD}",
    argv=list(UPDATE_REF), exit_code=128,
)
FF_REFUSED = GitError("fatal: Not possible to fast-forward, aborting.", argv=list(merge()), exit_code=128)
UNSCRIPTED = LookupError(f"no git answer scripted for {list(VERIFY_ORIGIN)!r}")
REWRITES = ("reset", "rebase", "commit", "push", "clean", "-f", "--force")

ROWS = [
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "", merge(): ""}), True, MERGED_HERE,
                 id="a checked-out clean base behind origin is merged ff-only"),
    pytest.param(dict(answers={**BEHIND, LIST: NOWHERE, UPDATE_REF: ""}), True,
                 [*STALE_PROBES, LOCK, LIST, UPDATE_REF, UNLOCK], id="a base checked out nowhere is moved by update-ref"),
    pytest.param(dict(answers={**BEHIND, LIST: LINKED, status(SPACED): "", merge(SPACED): ""}), True,
                 [*STALE_PROBES, LOCK, LIST, status(SPACED), merge(SPACED), UNLOCK],
                 id="a base checked out in a linked worktree at a spaced path is merged there"),
    pytest.param(dict(answers={**BEHIND, ANCESTOR: NOT_ANCESTOR}), False, STALE_PROBES,
                 id="local-only commits are never touched and no lock is taken"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): " M a\n"}), False,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK], id="a dirty checkout is left alone and the lock released"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "?? x\n"}), False,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK], id="an untracked file makes the checkout dirty"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "\n", merge(): ""}), True, MERGED_HERE,
                 id="a status of a lone newline is clean"),
    pytest.param(dict(answers={VERIFY_LOCAL: MISSING_LOCAL}), False, [VERIFY_LOCAL],
                 id="a missing local branch is left alone after one call"),
    pytest.param(dict(answers={VERIFY_LOCAL: f"{OLD}\n", VERIFY_ORIGIN: MISSING_ORIGIN}), False, [VERIFY_LOCAL, VERIFY_ORIGIN],
                 id="a missing origin branch is left alone after two calls"),
    pytest.param(dict(answers={**BEHIND, PARSE_ORIGIN: f"{OLD}\n"}), False, [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL, PARSE_ORIGIN],
                 id="local and origin at one commit run no merge-base and take no lock"),
    pytest.param(dict(answers={**BEHIND, LIST: NOWHERE, UPDATE_REF: CAS_REFUSED}), False,
                 [*STALE_PROBES, LOCK, LIST, UPDATE_REF, UNLOCK], id="a refused compare-and-swap is no move and releases the lock"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): "", merge(): FF_REFUSED}), False, MERGED_HERE,
                 id="a refused ff-only merge is no move and releases the lock"),
    pytest.param(dict(answers={**BEHIND, PARSE_LOCAL: PARSE_FAILED}), PARSE_FAILED, [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL],
                 id="a failing rev-parse after its verify succeeded propagates"),
    pytest.param(dict(answers={**BEHIND, LIST: LIST_FAILED}), LIST_FAILED, [*STALE_PROBES, LOCK, LIST, UNLOCK],
                 id="a failing worktree list under the lock propagates and releases the lock"),
    pytest.param(dict(answers=dict(BEHIND), busy={REPO}), BUSY, STALE_PROBES,
                 id="a busy lock times out before any command under it"),
    pytest.param(dict(answers={VERIFY_LOCAL: f"{OLD}\n"}), UNSCRIPTED, [VERIFY_LOCAL, VERIFY_ORIGIN],
                 id="an error other than a git failure from a probe propagates"),
    pytest.param(dict(answers={**BEHIND, LIST: ONLY_REPO_LISTING, status(): STATUS_FAILED}), STATUS_FAILED,
                 [*STALE_PROBES, LOCK, LIST, status(), UNLOCK],
                 id="a failing status under the lock propagates and releases the lock"),
]


def fast_forwarded(given: dict[str, object]) -> tuple[object, FakeGitPort, list[list[str]]]:
    busy = list(given.get("busy", ()))
    w = wired(git=given["answers"], busy=busy)
    git = w.fakes.git
    watched = Watched(git, REPO, busy=REPO in busy)
    try:
        outcome: object = StaleBaseService(watched, no_wait_lock(w)).fast_forward_base(REPO, BASE)
    except (GitError, RepositoryLockTimeoutError, LookupError) as error:
        outcome = error
    return outcome, git, journal(git, watched)


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_fast_forward_base(given, then, calls):
    outcome, _, journaled = fast_forwarded(given)

    assert journaled == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, RepositoryLockTimeoutError):
        assert (type(outcome), then.args[0] in str(outcome), getattr(outcome, "repo", None)) == (type(then), True, then.repo)
    elif isinstance(then, Exception):
        assert (type(outcome), str(outcome)) == (type(then), str(then))
    else:
        assert outcome is then


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_the_stale_base_never_rewrites(given, then, calls):
    _, git, _ = fast_forwarded(given)

    for argv in git.calls:
        assert not set(argv) & set(REWRITES), argv
        assert not ("branch" in argv and {"-D", "-f"} & set(argv)), argv
