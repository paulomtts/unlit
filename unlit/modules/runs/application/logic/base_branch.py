ORIGIN_HEAD = ("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD")
"""The git arguments that print the branch `origin/HEAD` points at."""

CHECKED_OUT = ("symbolic-ref", "--quiet", "--short", "HEAD")
"""The git arguments that print the checked-out branch."""

LOCAL_BRANCHES = ("for-each-ref", "--format=%(refname:short)", "refs/heads")
"""The git arguments that list the local branches, one per line."""


def branch_probes(name: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The git arguments that verify `refs/heads/<name>`, then `refs/remotes/origin/<name>`, in that order."""
    return (
        ("rev-parse", "--verify", "--quiet", f"refs/heads/{name}"),
        ("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{name}"),
    )


def derived_names(origin_head: str | None, checked_out: str | None) -> tuple[str, ...]:
    """The default branch names to try, in order: `origin_head` stripped and less its `origin/` prefix, `checked_out`
    stripped, then `master`. A `None` answer, or one empty once stripped, is left out; duplicates are kept."""
    names = (
        origin_head.strip().removeprefix("origin/") if origin_head is not None else "",
        checked_out.strip() if checked_out is not None else "",
        "master",
    )
    return tuple(name for name in names if name)


def listed_branches(stdout: str | None) -> tuple[str, ...]:
    """The lines of `stdout` once stripped; `()` when `stdout` is `None` or empty once stripped."""
    if stdout is None:
        return ()
    return tuple(stdout.strip().splitlines())
