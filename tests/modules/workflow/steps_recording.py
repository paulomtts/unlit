"""The steps' seam recording (`tests/scenario/recordings/seams/steps.json`) as its replays read it: every case, and the
`<case>` placeholder undone.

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
    """One case of the recording, as stored: `given.do` is its steps in order, `returned` one answer per call."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, Any] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def cases(*calls: str) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order; its id is the case's id without
    the `<call>.` prefix."""
    return [pytest.param(case, id=case.id.removeprefix(f"{case.call}.")) for case in CASES if case.call in calls]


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
