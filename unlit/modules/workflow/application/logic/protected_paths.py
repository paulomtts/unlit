"""Which paths a check protects from its fixer, the prompt files of a flow's plan, and which of them differ between two
fingerprints."""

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
