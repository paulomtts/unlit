from pathlib import Path

_WORKTREE = "worktree "


def worktree_paths(porcelain: str) -> list[str]:
    """The path of every record of `git worktree list --porcelain` output, in order: the rest of each line that starts
    with `worktree `, stripped. No other line (`HEAD`, `branch`, `detached`, `bare`, `locked`, `prunable`, blank) is a
    path; empty output has none."""
    return [line[len(_WORKTREE):].strip() for line in porcelain.split("\n") if line.startswith(_WORKTREE)]


def branch_exists(ref_list: str, branch: str) -> bool:
    """Whether `branch` is one whole line of a `%(refname:short)` listing, each line stripped and blank lines dropped.
    Never a prefix match; an empty `branch` never matches."""
    return branch in [line.strip() for line in ref_list.split("\n") if line.strip()]


def required_name(value: object, field: str) -> str:
    """`value` as given, when it is a string that is not blank; otherwise
    `ValueError("worktree.ensure needs a non-empty <field> name, got <value!r>")`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"worktree.ensure needs a non-empty {field} name, got {value!r}")
    return value


def required_absolute(value: object, field: str) -> str:
    """`value`'s text, stripped, when `value` is a string or a `Path` whose stripped text is a non-empty absolute path;
    otherwise `ValueError("worktree.ensure needs an absolute path for <field>, got <value!r>")`, the repr of the value as
    given."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"worktree.ensure needs an absolute path for {field}, got {value!r}")
    text = str(value).strip()
    if text == "" or not Path(text).is_absolute():
        raise ValueError(f"worktree.ensure needs an absolute path for {field}, got {value!r}")
    return text


def paths_holding(porcelain: str, branch: str) -> list[str]:
    """The path of every `git worktree list --porcelain` record with a line that is `branch refs/heads/<branch>` once
    stripped, in order. A record's path is the last `worktree ` line before that line; a branch line before any
    `worktree ` line names no path."""
    holding: list[str] = []
    path: str | None = None
    for line in porcelain.split("\n"):
        if line.startswith(_WORKTREE):
            path = line[len(_WORKTREE):].strip()
        elif line.strip() == f"branch refs/heads/{branch}" and path is not None:
            holding.append(path)
    return holding


def checkout_of(porcelain: str, branch: str) -> str | None:
    """The path of the worktree that has `branch` checked out, from `git worktree list --porcelain` output, or `None`.

    The first line that is `branch refs/heads/<branch>` once stripped decides: its path is the last `worktree ` line
    before it, stripped, and `None` when no `worktree ` line came before it. No such line is `None`."""
    path: str | None = None
    for line in porcelain.split("\n"):
        if line.startswith(_WORKTREE):
            path = line[len(_WORKTREE):].strip()
        elif line.strip() == f"branch refs/heads/{branch}":
            return path
    return None


def commit_count(raw: str) -> int:
    """`git rev-list --count` output read as a number, `int`'s rules applied to the stripped text; `0` when it is not
    one."""
    try:
        return int(raw.strip())
    except ValueError:
        return 0


def add_argv(repo: str, worktree: str, branch: str, base: str, *, branch_existed: bool, force: bool) -> list[str]:
    """The arguments of the `git worktree add` that puts `branch` at `worktree`: an existing branch is checked out as it
    is; a missing one is cut from `base` with `-b`. `force` adds `-f` before the path."""
    forced = ["-f"] if force else []
    if branch_existed:
        return ["-C", repo, "worktree", "add", *forced, worktree, branch]
    return ["-C", repo, "worktree", "add", *forced, worktree, "-b", branch, base]
