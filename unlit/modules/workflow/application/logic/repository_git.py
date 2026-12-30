from collections.abc import Sequence
from pathlib import Path


def required_repo(value: object, use_case: str) -> str:
    """The text of `value`, a `Path`'s as it is, so a folder whose name ends in a space keeps it, and a string's stripped,
    when it is a non-empty absolute path; otherwise
    `ValueError("<use_case> needs an absolute path for repo, got <value!r>")`, the repr of the value as given."""
    if isinstance(value, (str, Path)):
        text = str(value) if isinstance(value, Path) else value.strip()
        if text != "" and Path(text).is_absolute():
            return text
    raise ValueError(f"{use_case} needs an absolute path for repo, got {value!r}")


def required_argv(argv: Sequence[str]) -> list[str]:
    """`argv` as a new list, in order, when it holds at least one argument; otherwise
    `ValueError("run_git needs at least one git argument, got ()")`."""
    if len(argv) == 0:
        raise ValueError(f"run_git needs at least one git argument, got {tuple(argv)!r}")
    return list(argv)


def required_ref(value: object) -> str:
    """`value` as given, when it is a string that is not blank; otherwise
    `ValueError("check_ref needs a non-empty ref, got <value!r>")`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"check_ref needs a non-empty ref, got {value!r}")
    return value


def has_origin(remotes: str) -> bool:
    """Whether `origin` is exactly one of the whitespace-separated entries of a `git remote` listing; a name that only
    starts or ends with `origin` is not, and an empty listing holds none."""
    return "origin" in remotes.split()
