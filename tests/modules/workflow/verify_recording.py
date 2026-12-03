"""The `verify` cases of the steps seam recording (`tests/scenario/recordings/seams/steps.json`) as their replay reads
them.

The recording is read from `tests/scenario/` and never written.
"""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "steps.json"
"""The steps' seam recording, as `am` made it."""

PURE_CALLS = frozenset({"last_line", "plain_text", "command_diagnostic", "exit_label"})
"""The output-reading functions a pure `verify` case calls."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `given["do"]` is the list of steps, `returned` one entry per step."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, str] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(
    Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"] if entry["call"] == "verify"
)
"""Every case of the recording whose `call` is `verify`, in recording order."""


def is_pure(case: Case) -> bool:
    """Whether every step of `case` is a `{"call", "args"}` step naming one of `PURE_CALLS`, and it has a step."""
    steps = case.given.get("do") or []
    return bool(steps) and all(set(step) == {"call", "args"} and step["call"] in PURE_CALLS for step in steps)


def pure_cases() -> list[pytest.ParameterSet]:
    """A `pytest.param` of each pure case, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in CASES if is_pure(case)]
