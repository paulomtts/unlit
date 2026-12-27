"""Unit: `HarnessIsolationProbe` sends the request as given to `harness` once, answers a resolved isolation as its mode
and warning, and raises an unavailable mode as `runs`' `IsolationUnavailableError` with the mode and the detail."""
import pytest

from unlit.modules.harness.contract import (
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
    ResolveIsolationResult,
)
from unlit.modules.runs.adapters.harness_isolation_probe import HarnessIsolationProbe
from unlit.modules.runs.domain.errors import IsolationUnavailableError


class _Answering:
    def __init__(self, result: ResolveIsolationResult) -> None:
        self.result = result
        self.asked: list[ResolveIsolation] = []

    def resolve_isolation(self, command: ResolveIsolation) -> ResolveIsolationResult:
        self.asked.append(command)
        return self.result


def test_a_resolved_isolation_without_a_warning_is_its_mode_and_no_warning():
    harness = _Answering(IsolationResolved(Isolation("bwrap", None)))

    resolve = HarnessIsolationProbe(harness).resolve
    answer = resolve("auto")

    assert (answer, harness.asked) == (("bwrap", None), [ResolveIsolation("auto")])


def test_a_resolved_isolation_with_a_warning_is_its_mode_and_the_warning():
    harness = _Answering(IsolationResolved(Isolation("direct", "runs without isolation")))

    resolve = HarnessIsolationProbe(harness).resolve
    answer = resolve("none")

    assert (answer, harness.asked) == (("direct", "runs without isolation"), [ResolveIsolation("none")])


def test_an_unavailable_mode_raises_the_runs_error_with_the_mode_and_the_detail():
    harness = _Answering(IsolationUnavailable("bwrap", "bwrap --ro-bind / / true: exit 1"))

    resolve = HarnessIsolationProbe(harness).resolve
    with pytest.raises(IsolationUnavailableError) as excinfo:
        resolve("bwrap")

    assert (type(excinfo.value), excinfo.value.mode, excinfo.value.detail, harness.asked) == (
        IsolationUnavailableError,
        "bwrap",
        "bwrap --ro-bind / / true: exit 1",
        [ResolveIsolation("bwrap")],
    )
