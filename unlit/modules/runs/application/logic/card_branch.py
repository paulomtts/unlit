from collections.abc import Sequence
from pathlib import Path


def is_stack_branch(name: str) -> bool:
    """Whether `name` has the shape of a branch a run makes and stacks on: `<prefix>/task-<stem>`,
    `<prefix>/base-<stem>` or `<stem>-integrate`."""
    prefix, _, last = name.rpartition("/")
    return name.endswith("-integrate") or bool(prefix) and last.startswith(("task-", "base-"))


def stacked_under(listing: str, branch: str, base_branch: str) -> list[str]:
    """The branch names of the full ref names in `listing`, one per line and in order, that are stack branches other
    than `branch` and `base_branch`."""
    names = (line.strip().removeprefix("refs/heads/") for line in listing.splitlines())
    return [name for name in names if is_stack_branch(name) and name not in (branch, base_branch)]


def holds_other_work(branch: str, base_branch: str, nearest: str, under: Sequence[str]) -> str:
    """The refusal of a card run whose branch `branch` holds the commits of the branches `under`, not on
    `base_branch`; `nearest` is the one to run on."""
    return (
        f"branch {branch} already holds the commits of {', '.join(under)}, which are not on base {base_branch}, so a run"
        f" on {base_branch} could discard them or take them as this card's; nothing was run. Run it on the branch it is"
        f" stacked on, `--base-branch {nearest}`, or delete {nearest} first if this card is not stacked on it"
    )


def lacks_base(branch: str, base_branch: str, worktree: Path) -> str:
    """The refusal of a card run whose branch `branch`, with its worktree at `worktree`, does not hold the stack
    branch `base_branch`."""
    return (
        f"branch {branch} already exists and does not hold base {base_branch}: it was cut elsewhere, or the base has"
        f" moved since; nothing was run. Merge the base into it (`git -C {worktree} merge {base_branch}`), or set it aside"
        f" so it is cut afresh (`git worktree remove {worktree}` if it is there, then `git branch -m {branch}"
        f" {branch}-old`)"
    )
