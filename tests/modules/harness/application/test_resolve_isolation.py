"""Use case: resolve an isolation request into the launcher mode this host can run."""
import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.helpers import controller
from unlit.modules.harness.contract import (
    ISOLATION_NONE_WARNING,
    Isolation,
    IsolationResolved,
    IsolationUnavailable,
    ResolveIsolation,
)
from unlit.modules.harness.domain.errors import ProbeTimedOutError

BWRAP_FORM = [
    "bwrap", "--bind", "/", "/", "--dev-bind", "/dev", "/dev", "--proc", "/proc", "--unshare-pid", "--die-with-parent",
    "--new-session",
]
UNSHARE_FORM = ["unshare", "--user", "--map-root-user", "--pid", "--fork", "--mount-proc"]
BWRAP_PROBE = [*BWRAP_FORM, "true"]
UNSHARE_PROBE = [*UNSHARE_FORM, "true"]
SHOWN_BWRAP = " ".join(BWRAP_PROBE)
SHOWN_UNSHARE = " ".join(UNSHARE_PROBE)

UNKNOWN_REQUEST = "isolation must be auto, bwrap, unshare or none, got {requested!r}"


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"bwrap": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("bwrap", None)),
                 id="auto-takes-bwrap"),
    pytest.param({"bwrap": 1, "unshare": 0}, ResolveIsolation("auto"), IsolationResolved(Isolation("unshare", None)),
                 id="auto-falls-back-to-unshare"),
    pytest.param(
        {"bwrap": 1, "unshare": FileNotFoundError(2, "No such file or directory", "unshare")}, ResolveIsolation("auto"),
        IsolationResolved(Isolation("direct", ISOLATION_NONE_WARNING)), id="auto-lands-on-direct-with-the-warning",
    ),
    pytest.param({}, ResolveIsolation("none"), IsolationResolved(Isolation("direct", None)), id="none-is-direct"),
    pytest.param({"bwrap": 0}, ResolveIsolation("bwrap"), IsolationResolved(Isolation("bwrap", None)),
                 id="bwrap-works"),
    pytest.param({"bwrap": 0, "unshare": 0}, ResolveIsolation("unshare"), IsolationResolved(Isolation("unshare", None)),
                 id="unshare-works"),
    pytest.param({"bwrap": 1}, ResolveIsolation("bwrap"), IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1"),
                 id="bwrap-exits-non-zero"),
    pytest.param({"unshare": 1}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited 1"), id="unshare-exits-non-zero"),
    pytest.param(
        {"bwrap": FileNotFoundError(2, "No such file or directory", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 2] No such file or directory: 'bwrap'"),
        id="bwrap-cannot-start",
    ),
    pytest.param(
        {"bwrap": PermissionError(13, "Permission denied", "bwrap")}, ResolveIsolation("bwrap"),
        IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} could not start: [Errno 13] Permission denied: 'bwrap'"),
        id="bwrap-permission-denied",
    ),
    pytest.param({"bwrap": ProbeTimedOutError(10.0)}, ResolveIsolation("bwrap"),
                 IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} timed out after 10s"), id="bwrap-times-out"),
    pytest.param({"unshare": -9}, ResolveIsolation("unshare"),
                 IsolationUnavailable("unshare", f"{SHOWN_UNSHARE} exited -9"), id="unshare-killed-by-a-signal"),
])
def test_resolve_isolation(given, when, then):
    assert controller(runner=FakeProbeRunner(given)).resolve_isolation(when) == then


def test_auto_takes_bwrap_without_probing_unshare():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE]


def test_auto_falls_back_through_both_probes():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("auto"))

    assert runner.calls == [BWRAP_PROBE, UNSHARE_PROBE]


def test_none_probes_nothing():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation("none"))

    assert runner.calls == []


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_cannot_start_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})

    result = controller(runner=runner).resolve_isolation(ResolveIsolation(mode))

    assert (type(result), runner.calls) == (IsolationUnavailable, [probe])


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_explicit_mode_that_starts_probes_only_itself(mode, probe):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    controller(runner=runner).resolve_isolation(ResolveIsolation(mode))

    assert runner.calls == [probe]


def test_resolving_twice_probes_each_mode_once_in_total():
    runner = FakeProbeRunner({"bwrap": 1, "unshare": 1})
    harness = controller(runner=runner)

    first = harness.resolve_isolation(ResolveIsolation("auto"))
    second = harness.resolve_isolation(ResolveIsolation("auto"))

    assert (runner.calls, first == second) == ([BWRAP_PROBE, UNSHARE_PROBE], True)


def test_a_cached_failure_is_answered_again_without_a_probe():
    runner = FakeProbeRunner({"bwrap": 1})
    harness = controller(runner=runner)
    unavailable = IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")

    first = harness.resolve_isolation(ResolveIsolation("bwrap"))
    runner.answers["bwrap"] = 0
    second = harness.resolve_isolation(ResolveIsolation("bwrap"))

    assert (first, second, len(runner.calls)) == (unavailable, unavailable, 1)
    fresh = controller(runner=FakeProbeRunner({"bwrap": 0}))
    assert fresh.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_bug_propagates_and_is_not_remembered():
    runner = FakeProbeRunner({"bwrap": RuntimeError("runner bug")})
    harness = controller(runner=runner)

    with pytest.raises(RuntimeError, match="runner bug"):
        harness.resolve_isolation(ResolveIsolation("bwrap"))

    runner.answers["bwrap"] = 0
    assert harness.resolve_isolation(ResolveIsolation("bwrap")) == IsolationResolved(Isolation("bwrap", None))


def test_a_runner_that_changes_its_argv_does_not_change_the_detail():
    runner = FakeProbeRunner({"bwrap": 1}, mutates=True)

    result = controller(runner=runner).resolve_isolation(ResolveIsolation("bwrap"))

    assert result == IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1")


@pytest.mark.parametrize("requested", [
    pytest.param("direct", id="direct"),
    pytest.param("container", id="container"),
    pytest.param("", id="empty"),
    pytest.param("AUTO", id="upper-case-auto"),
])
def test_an_unknown_request_is_refused_and_probes_nothing(requested):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})
    harness = controller(runner=runner)

    with pytest.raises(ValueError, match=f"^{re.escape(UNKNOWN_REQUEST.format(requested=requested))}$"):
        harness.resolve_isolation(ResolveIsolation(requested))

    assert runner.calls == []
