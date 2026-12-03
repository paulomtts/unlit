from collections.abc import Iterable


def required_tip(value: object) -> str:
    """`value` as given, when it is a string that is not blank; otherwise
    `ValueError("merge_tip needs a non-empty tip ref, got <value!r>")`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"merge_tip needs a non-empty tip ref, got {value!r}")
    return value


def merge_result(
    *,
    created: bool,
    conflict: bool = False,
    files: Iterable[str] = (),
    merged: str | None = None,
    already_merged: bool = False,
    detail: str = "",
) -> dict[str, object]:
    """The merge's report: `created`, `conflict`, `files` (a new list), `merged`, `already_merged` and `detail`, in that
    order, every key always present."""
    return {
        "created": created,
        "conflict": conflict,
        "files": list(files),
        "merged": merged,
        "already_merged": already_merged,
        "detail": detail,
    }


def says_already_up_to_date(output: str) -> bool:
    """Whether `output`, lower-cased and with each `-` read as a space, contains `already up to date`."""
    return "already up to date" in output.lower().replace("-", " ")


def listed_lines(output: str) -> list[str]:
    """Each line of `output` that is not blank, stripped, in order."""
    return [line.strip() for line in output.split("\n") if line.strip()]


def first_line(text: str) -> str:
    """The first line of `text` that is not blank, stripped, or `""` when there is none."""
    for line in text.split("\n"):
        if line.strip():
            return line.strip()
    return ""
