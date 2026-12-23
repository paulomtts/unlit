import dataclasses
import typing
from pathlib import Path

import pytest

from unlit.kernel.usage import ResourceUse
from unlit.modules.harness.domain.outcome import Outcome

LOG = Path("/runs/run-1/9a2524a8/implement.1/stdout.log")


def test_outcome_carries_what_the_engine_classifies_on():
    outcome = Outcome(argv=["claude", "-p"], exit_code=0, timed_out=False, duration=12.5, stdout_path=LOG)

    assert outcome.argv == ["claude", "-p"]
    assert outcome.exit_code == 0
    assert outcome.timed_out is False
    assert outcome.duration == 12.5
    assert outcome.stdout_path == LOG


def test_a_timed_out_outcome_has_no_exit_code():
    outcome = Outcome(argv=["claude", "-p"], exit_code=None, timed_out=True, duration=1800.0, stdout_path=LOG)

    assert outcome.timed_out is True
    assert outcome.exit_code is None


def test_outcome_is_frozen():
    outcome = Outcome(argv=["claude"], exit_code=1, timed_out=False, duration=0.5, stdout_path=LOG)

    assert dataclasses.is_dataclass(outcome)
    with pytest.raises(dataclasses.FrozenInstanceError):
        outcome.exit_code = 0


def test_outcome_carries_no_result_payload_and_no_log_contents():
    assert [field.name for field in dataclasses.fields(Outcome)] == [
        "argv", "exit_code", "timed_out", "duration", "stdout_path", "usage",
    ]
    assert typing.get_type_hints(Outcome) == {
        "argv": list[str], "exit_code": int | None, "timed_out": bool, "duration": float, "stdout_path": Path,
        "usage": ResourceUse | None,
    }
