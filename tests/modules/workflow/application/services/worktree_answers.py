"""What git answers `WorktreeService.ensure` and `StaleBaseService.fast_forward_base`, as `FakeGitPort` scripts: the
arguments' usual values, the argv of each command the steps run, the text git prints for a ref list and a worktree
list, and the lock events `FakeRepositoryLock` journals."""

from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

REPO = "/abs/repo"
WT = "/abs/wt"
OTHER = "/abs/live-wt"
BRANCH = "m1/task-9"
BASE = "main"

REFS = ("-C", REPO, "for-each-ref", "--format=%(refname:short)", "refs/heads/")
LIST = ("-C", REPO, "worktree", "list", "--porcelain")
PROBE = ("-C", REPO, "rev-parse", "--verify", "--quiet", "origin/main")
NO_ORIGIN = GitError("no output", argv=list(PROBE), exit_code=1)


def refs(*names: str) -> str:
    """A `%(refname:short)` listing of `names`, one per line."""
    return "".join(f"{name}\n" for name in names)


def porcelain(*records: tuple[str, str]) -> str:
    """A `git worktree list --porcelain` listing: one record per `(path, branch)`, each ended by a blank line."""
    return "".join(f"worktree {path}\nHEAD {'1' * 40}\nbranch refs/heads/{branch}\n\n" for path, branch in records)


def add(*rest: str) -> tuple[str, ...]:
    """The argv of a `git worktree add` in the repository, `rest` after `add`."""
    return ("-C", REPO, "worktree", "add", *rest)


def rev_list(base: str = BASE, worktree: str = WT) -> tuple[str, ...]:
    """The argv that counts the commits on `worktree`'s `HEAD` not on `base`."""
    return ("-C", worktree, "rev-list", "--count", f"{base}..HEAD")


ONLY_REPO_LISTING = porcelain((REPO, BASE))
LOCK = ("lock", REPO)
UNLOCK = ("unlock", REPO)

OLD = "a" * 40
NEW = "b" * 40
LOCAL_REF = "refs/heads/main"
ORIGIN_REF = "refs/remotes/origin/main"
VERIFY_LOCAL = ("-C", REPO, "rev-parse", "--verify", "--quiet", LOCAL_REF)
VERIFY_ORIGIN = ("-C", REPO, "rev-parse", "--verify", "--quiet", ORIGIN_REF)
PARSE_LOCAL = ("-C", REPO, "rev-parse", LOCAL_REF)
PARSE_ORIGIN = ("-C", REPO, "rev-parse", ORIGIN_REF)
ANCESTOR = ("-C", REPO, "merge-base", "--is-ancestor", OLD, NEW)
UPDATE_REF = ("-C", REPO, "update-ref", LOCAL_REF, NEW, OLD)
STALE_PROBES = [VERIFY_LOCAL, VERIFY_ORIGIN, PARSE_LOCAL, PARSE_ORIGIN, ANCESTOR]
BEHIND = {VERIFY_LOCAL: f"{OLD}\n", VERIFY_ORIGIN: f"{NEW}\n", PARSE_LOCAL: f"{OLD}\n", PARSE_ORIGIN: f"{NEW}\n", ANCESTOR: ""}
NOT_ANCESTOR = GitError("no output", argv=list(ANCESTOR), exit_code=1)
BUSY = RepositoryLockTimeoutError(f"the git lock of {REPO} is held by another holder", repo=REPO)


def status(checkout: str = REPO) -> tuple[str, ...]:
    """The argv that asks whether the checkout at `checkout` has any change, untracked files included."""
    return ("-C", checkout, "status", "--porcelain")


def merge(checkout: str = REPO) -> tuple[str, ...]:
    """The argv that fast-forwards the checkout at `checkout` to `NEW`."""
    return ("-C", checkout, "merge", "--ff-only", "-q", NEW)
