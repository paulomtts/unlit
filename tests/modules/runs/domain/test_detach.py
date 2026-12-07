import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.domain.detach import Child, RunFiles


def go() -> None:
    return None


def abort() -> None:
    return None


@pytest.mark.parametrize("make, field", [
    pytest.param(lambda: RunFiles(Path("/data/run.log"), Path("/data/report.json")), "log", id="run-files"),
    pytest.param(lambda: Child(4242, go, abort), "pid", id="child"),
])
def test_a_detach_value_is_equal_by_value_and_frozen(make, field):
    value = make()

    assert value == make()
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_detach_values_differ_by_any_field():
    files = RunFiles(Path("/data/run.log"), Path("/data/report.json"))
    child = Child(4242, go, abort)

    assert [
        files != dataclasses.replace(files, log=Path("/data/other.log")),
        files != dataclasses.replace(files, report=Path("/data/other.json")),
        child != dataclasses.replace(child, pid=4243),
        child != dataclasses.replace(child, go=abort),
        child != dataclasses.replace(child, abort=go),
    ] == [True] * 5
