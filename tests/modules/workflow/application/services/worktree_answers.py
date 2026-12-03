"""What git answers `WorktreeService.ensure`, as `FakeGitPort` scripts: the four arguments' usual values, the argv of each
command the step runs, and the text git prints for a ref list and a worktree list."""

from unlit.modules.workflow.domain.errors import GitError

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
