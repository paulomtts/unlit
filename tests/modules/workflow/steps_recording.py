"""The steps seam recording (`tests/scenario/recordings/seams/steps.json`) as its replays read it: every case, in its
order.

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
    """One case of the recording, as stored: `returned` holds one `{"returned": value}` or `{"raised": {...}}` per call
    of `given["do"]`, in order."""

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
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order, with the case's id as its id;
    with `board` given, only the cases that open a board (`True`) or that do not (`False`)."""
    return [
        pytest.param(case, id=case.id)
        for case in CASES
        if case.call in calls and (board is None or opens_board(case) is board)
    ]
