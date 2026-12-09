"""The verdicts over a check step's report: whether it is clean, and the gate that stops on anything but clean; and
which files git's index hides from `git status`."""

from collections.abc import Mapping


def check_is_clean(check: object) -> bool:
    """``True`` exactly when ``check`` is a mapping whose ``clean`` is ``True`` itself."""
    return isinstance(check, Mapping) and check.get("clean") is True


def no_findings_gate(result: object) -> dict[str, str] | None:
    """``None`` when the report is clean, else a verdict blocked on ``check`` carrying the report's detail."""
    if check_is_clean(result):
        return None
    if not isinstance(result, Mapping):
        return {
            "blocked": "check",
            "detail": "the check step returned no report mapping, so nothing established that the checker found nothing",
        }
    detail = result.get("detail")
    if isinstance(detail, str) and detail.strip():
        return {"blocked": "check", "detail": detail}
    return {"blocked": "check", "detail": "the check was not clean and reported no detail"}


def hidden_paths(listing: str) -> list[str]:
    """Each entry of `listing`, the output of `git ls-files -v -z`, that `git status` does not compare with the working
    tree, in order: `<path> (skip-worktree)` for the tag `S`, `<path> (assume-unchanged)` for a lower-case tag other
    than `s`, and `<path> (skip-worktree, assume-unchanged)` for `s`. Every other entry, and an empty one, is left
    out."""
    shown: list[str] = []
    for entry in listing.split("\0"):
        tag, _, path = entry.partition(" ")
        if not path or len(tag) != 1:
            continue
        if tag == "s":
            shown.append(f"{path} (skip-worktree, assume-unchanged)")
        elif tag == "S":
            shown.append(f"{path} (skip-worktree)")
        elif tag.islower():
            shown.append(f"{path} (assume-unchanged)")
    return shown


def uncommitted_detail(lead: str, dirty: list[str], hidden: list[str]) -> str | None:
    """`None` when `dirty` and `hidden` are both empty. Otherwise `<lead><dirty joined by "; ">` when `dirty` is not
    empty, then, after `. ` when both are, `git status cannot see <hidden joined by ", ">, so the branch may not hold
    what the tree does` when `hidden` is not empty."""
    parts = []
    if dirty:
        parts.append(lead + "; ".join(dirty))
    if hidden:
        parts.append("git status cannot see " + ", ".join(hidden) + ", so the branch may not hold what the tree does")
    return ". ".join(parts) if parts else None
