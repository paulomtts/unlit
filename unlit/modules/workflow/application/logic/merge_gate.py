_OPENING = b"<<<<<<< "
_CLOSING = b">>>>>>> "


def nul_separated(output: str) -> list[str]:
    """The fields of `output` split on NUL, empty ones dropped, each kept exactly as written."""
    return [name for name in output.split("\0") if name]


def touched(diffed: list[str], unmerged: list[str]) -> list[str]:
    """`diffed` in order, then each name of `unmerged` that `diffed` does not hold, in order."""
    return [*diffed, *(name for name in unmerged if name not in diffed)]


def has_conflict_markers(content: bytes) -> bool:
    """Whether some line of `content` starts with `<<<<<<< ` and some line starts with `>>>>>>> `, each marker seven
    characters and a space at the very start of its line. Lines are split as `bytes.splitlines` splits them; nothing is
    decoded."""
    lines = content.splitlines()
    return any(line.startswith(_OPENING) for line in lines) and any(line.startswith(_CLOSING) for line in lines)


def dirty_paths(status: str) -> list[str]:
    """Each line of a `git status --porcelain` listing that is not blank, stripped, in order."""
    return [line.strip() for line in status.split("\n") if line.strip()]


def merge_verdict(*, in_progress: bool, marked: list[str], dirty: list[str]) -> dict[str, str] | None:
    """`None` when no merge is in progress, no file is marked and nothing is dirty. Otherwise `{"detail": <text>}`, the
    text one line of sentences joined by a space: `The merge is not complete: a merge is still in progress (MERGE_HEAD
    exists); commit it.` when `in_progress`, else `The merge is not complete.`; then `Conflict markers remain in: <marked
    joined by ", ">.` when any is marked; then `The working tree is not clean: <dirty joined by "; ">.` when any is
    dirty."""
    if not in_progress and not marked and not dirty:
        return None
    if in_progress:
        sentences = ["The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it."]
    else:
        sentences = ["The merge is not complete."]
    if marked:
        sentences.append(f"Conflict markers remain in: {', '.join(marked)}.")
    if dirty:
        sentences.append(f"The working tree is not clean: {'; '.join(dirty)}.")
    return {"detail": " ".join(sentences)}
