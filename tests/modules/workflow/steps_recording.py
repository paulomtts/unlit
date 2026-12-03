"""The steps' seam recording (`tests/scenario/recordings/seams/steps.json`) as its replays read it: every case, in its
order, and the `<case>` placeholder undone.

The recording is read from `tests/scenario/` and never written.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "steps.json"
"""The steps' seam recording, as `am` made it."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `given.do` is its steps in order, and `returned` holds one
    `{"returned": value}` or `{"raised": {...}}` per call of `given["do"]`, in order."""

    id: str
    call: str
    given: dict[str, Any]
    returned: list[dict[str, Any]]
    raised: dict[str, Any] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def opens_board(case: Case) -> bool:
    """Whether the case's `do` list opens a board."""
    return any("board" in step for step in case.given.get("do", []))


def cases(*calls: str, board: bool | None = None) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order; its id is the case's id without
    the `<call>.` prefix. With `board` given, only the cases that open a board (`True`) or that do not (`False`)."""
    return [
        pytest.param(case, id=case.id.removeprefix(f"{case.call}."))
        for case in CASES
        if case.call in calls and (board is None or opens_board(case) is board)
    ]


def expand(value: Any, folder: Path) -> Any:
    """`value` with every `<case>` in its strings replaced by `folder`, through lists, dict keys and dict values; any
    other value is kept."""
    if isinstance(value, str):
        return value.replace("<case>", str(folder))
    if isinstance(value, list):
        return [expand(each, folder) for each in value]
    if isinstance(value, dict):
        return {expand(key, folder): expand(each, folder) for key, each in value.items()}
    return value
