from dataclasses import dataclass

BASES_STORY_ID = "bases"
"""The story every base resolver's subtask hangs from."""

BASES_STORY_TITLE = "Merged bases"
"""The title of the `bases` story."""


@dataclass(frozen=True)
class BaseResult:
    """A merged base, built and verified.

    `merged` and `already_merged` list the tips after the first, in the order given; `resolved` lists the tips a
    resolver merged, which are in `merged` too.
    """

    branch: str
    merged: tuple[str, ...]
    already_merged: tuple[str, ...]
    resolved: tuple[str, ...]
