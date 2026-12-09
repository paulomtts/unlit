"""Which paths a check protects from its fixer, the prompt files of a flow's plan, how git's listings of them read, and
which of them differ between two fingerprints."""

from collections.abc import Iterable, Mapping
from pathlib import PurePosixPath

from unlit.modules.workflow.domain.declaration import FlowPlan

PROFILE_FILE = "unlit.toml"
"""The repository's profile, protected by every check."""


def _entry(entry: object) -> str:
    if isinstance(entry, str):
        text = entry.rstrip("/")
        path = PurePosixPath(text)
        if text.strip() != "" and not path.is_absolute() and ".." not in path.parts:
            return text
    raise ValueError(f"a protected path must be a relative path inside the repository, got {entry!r}")


def protected_entries(protected: object) -> list[str]:
    """`PROFILE_FILE`, then each entry of `protected` in order, every trailing `/` removed, each once.

    Raises `ValueError` when `protected` is a `str`, `bytes`, `bytearray` or not iterable, and for the first entry that is
    not a string, is blank once its trailing `/` are removed, is absolute or has a `..` part, naming that entry as given.
    Applying it to its own answer gives that answer again.
    """
    if isinstance(protected, (str, bytes, bytearray)) or not isinstance(protected, Iterable):
        raise ValueError(f"the protected paths need a list of relative paths, got {protected!r}")
    entries = [PROFILE_FILE]
    for entry in protected:
        text = _entry(entry)
        if text not in entries:
            entries.append(text)
    return entries


def changed_paths(before: Mapping[str, str], after: Mapping[str, str]) -> list[str]:
    """Every key of `before` or `after` that the other lacks or holds with another value, sorted, each once."""
    keys = {*before, *after}
    return sorted(key for key in keys if key not in before or key not in after or before[key] != after[key])


def prompt_paths(plan: FlowPlan) -> tuple[str, ...]:
    """The `path` of the `prompt` of every table of `plan` that holds one, in the plan's order, as written."""
    return tuple(
        str(table["prompt"]["path"]) for table in plan.tables if isinstance(table.get("prompt"), Mapping)
    )


def pathspecs(entries: Iterable[str]) -> list[str]:
    """`"--"`, then each of `entries` in posix form (a `.` part and a doubled `/` undone), in order: the arguments that
    end a git listing of exactly those paths."""
    return ["--", *(PurePosixPath(entry).as_posix() for entry in entries)]


def ignore_files(entries: Iterable[str]) -> list[str]:
    """The `.gitignore` of every folder above each of `entries`, the repository's root first, in posix form, each once,
    in order: the in-tree files whose rules decide which paths under an entry git ignores."""
    found: list[str] = []
    for entry in entries:
        for folder in reversed(PurePosixPath(entry).parents):
            path = (folder / ".gitignore").as_posix()
            if path not in found:
                found.append(path)
    return found


def counted_ignored(ignored: Iterable[str], listed: Iterable[str], committed: Mapping[str, str]) -> list[str]:
    """Each of `ignored`, in order, that a `.gitignore` not held at `HEAD` could hide: one named in `ignored` or
    `listed` but not in `committed`, in the path's own folder or a folder above it. A path that only `.gitignore` files
    held at `HEAD` ignore is left out, so a rule the work itself added hides nothing."""
    names = [*ignored, *listed]
    loose = {PurePosixPath(path).parent for path in names if PurePosixPath(path).name == ".gitignore" and path not in committed}
    return [path for path in ignored if loose & {*PurePosixPath(path).parents}]


def listed_paths(listing: str) -> list[str]:
    """Each path of `listing`, the output of `git ls-files -z`, once, in the order git printed it; an empty entry is
    dropped."""
    return list(dict.fromkeys(path for path in listing.split("\0") if path))


def tree_entries(listing: str) -> dict[str, str]:
    """`{<path>: "<mode> <object>"}` for each entry of `listing`, the output of `git ls-tree -z`, in the order printed.
    Raises `ValueError` naming the first entry not shaped `<mode> <type> <object>\t<path>`."""
    entries: dict[str, str] = {}
    for entry in listing.split("\0"):
        if not entry:
            continue
        head, tab, path = entry.partition("\t")
        parts = head.split(" ")
        if not tab or len(parts) != 3 or not path:
            raise ValueError(f"git ls-tree printed an entry it does not print: {entry!r}")
        entries[path] = f"{parts[0]} {parts[2]}"
    return entries
