"""The launcher's seam recording (`tests/scenario/recordings/seams/launcher.json`) as its replay reads it: every case,
its placeholders undone, and a probe step's runner script as `FakeProbeRunner` answers it.

The recording is read from `tests/scenario/` and never written.
"""

import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.harness.domain.errors import ProbeTimedOutError

RECORDING = Path(__file__).parents[2] / "scenario" / "recordings" / "seams" / "launcher.json"
"""The launcher's seam recording, as `am` made it."""

REPLAYED_CALLS = frozenset({
    "run_direct", "kill_tree", "get_launcher", "launchers", "wrap_argv", "run_bwrap", "run_unshare", "probe",
    "default_probe_runner", "resolve_isolation",
})
"""Every `call` a case of the recording may have; a test replays each."""

RECORDED_PROBE_TIMEOUT = 10.0
"""The seconds a recorded `TimeoutExpired` stands for: the probe timeout of `am` and of `unlit`."""


@dataclass(frozen=True)
class Case:
    """One case of the recording, as stored: `raised` is `{type, message}` or `None`."""

    id: str
    call: str
    given: dict[str, Any]
    returned: Any
    raised: dict[str, str] | None
    observed: dict[str, Any]


CASES: tuple[Case, ...] = tuple(Case(**entry) for entry in json.loads(RECORDING.read_text(encoding="utf-8"))["cases"])
"""Every case of the recording, in its order."""


def cases(*calls: str) -> list[pytest.ParameterSet]:
    """A `pytest.param` of each case whose `call` is one of `calls`, in recording order, with the case's id as its id."""
    return [pytest.param(case, id=case.id) for case in CASES if case.call in calls]


def expand(value: Any, case: Case, folder: Path) -> Any:
    """`value` with every string's placeholders undone, through lists, dict keys and dict values: `<python>` is
    `sys.executable`, `<case>` and `<tmp>/work/<case id>` are `folder`. Any other text, `"nan"` included, is kept."""
    if isinstance(value, str):
        return (
            value.replace(f"<tmp>/work/{case.id}", str(folder))
            .replace("<case>", str(folder))
            .replace("<python>", sys.executable)
        )
    if isinstance(value, list):
        return [expand(each, case, folder) for each in value]
    if isinstance(value, dict):
        return {expand(key, case, folder): expand(each, case, folder) for key, each in value.items()}
    return value


_RAISED: dict[str, Callable[[str], BaseException]] = {
    "FileNotFoundError": lambda word: FileNotFoundError(2, "No such file or directory", word),
    "PermissionError": lambda word: PermissionError(13, "Permission denied", word),
    "TimeoutExpired": lambda word: ProbeTimedOutError(RECORDED_PROBE_TIMEOUT),
    "RuntimeError": lambda word: RuntimeError("runner broke"),
}


def runner_answers(script: dict[str, dict[str, Any]]) -> dict[str, int | BaseException]:
    """A step's runner script as `FakeProbeRunner.answers`: per probe's first word, `{"exit": n}` is `n` and
    `{"raise": name}` the error `unlit`'s `ProbeRunner` raises for it (`TimeoutExpired` is
    `ProbeTimedOutError(RECORDED_PROBE_TIMEOUT)`). A `mutate` flag is not read here."""
    return {word: entry["exit"] if "exit" in entry else _RAISED[entry["raise"]](word) for word, entry in script.items()}


def mutates(script: dict[str, dict[str, Any]]) -> bool:
    """Whether a step's runner script asks the runner to change the argv it is handed."""
    return any(entry.get("mutate", False) for entry in script.values())
