from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_log_tail import FakeLogTail
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.limit_service import LimitService
from unlit.modules.harness.domain.errors import IsolationUnavailableError, UnsupportedLauncherError
from unlit.modules.harness.domain.launcher_form import BWRAP_PREFIX, SEAM_REASON, UNKNOWN_REASON, UNSHARE_PREFIX
from unlit.modules.harness.domain.outcome import Outcome
from unlit.modules.harness.domain.published import LaunchHandle

NOON_ISH = datetime(2026, 10, 7, 13, 0, tzinfo=ZoneInfo("America/Sao_Paulo"))
WORKTREE = Path("/w")
LOG = Path("/d/unlit/runs/r1/card/plan.1/stdout.log")
ARGV = ("claude", "-p", "hi")
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
BWRAP_PROBE = [*BWRAP_PREFIX, "true"]
UNSHARE_PROBE = [*UNSHARE_PREFIX, "true"]


def _service(
    launcher: FakeProcessLauncher, runner: FakeProbeRunner | None = None, log: FakeLogTail | None = None
) -> LaunchService:
    return LaunchService(
        launcher,
        IsolationService(FakeProbeRunner() if runner is None else runner),
        LimitService(FakeLogTail() if log is None else log, FakeClock(NOON_ISH)),
    )


def _ended(exit_code: int | None) -> Outcome:
    return Outcome(argv=list(ARGV), exit_code=exit_code, timed_out=exit_code is None, duration=1.0, stdout_path=LOG)


def _launch(service: LaunchService, mode: str, handle: LaunchHandle | None = None) -> tuple[Outcome, LimitHit | None]:
    return service.launch(
        mode, ARGV, cwd=WORKTREE, timeout=30.0, stdout_path=LOG, handle=LaunchHandle() if handle is None else handle
    )


@pytest.mark.parametrize("mode, probe", [
    pytest.param("bwrap", BWRAP_PROBE, id="bwrap"),
    pytest.param("unshare", UNSHARE_PROBE, id="unshare"),
])
def test_an_unavailable_isolation_is_raised_before_anything_is_launched(mode, probe):
    launcher = FakeProcessLauncher([_ended(0)])

    with pytest.raises(IsolationUnavailableError) as raised:
        _launch(_service(launcher, FakeProbeRunner({mode: 1})), mode)

    assert (raised.value.mode, raised.value.detail, launcher.calls) == (mode, f"{' '.join(probe)} exited 1", [])


@pytest.mark.parametrize("mode, reason", [
    pytest.param("container", SEAM_REASON, id="container"),
    pytest.param("docker", UNKNOWN_REASON, id="unknown"),
])
def test_a_mode_that_cannot_run_reaches_no_probe(mode, reason):
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    with pytest.raises(UnsupportedLauncherError) as raised:
        _launch(_service(FakeProcessLauncher([_ended(0)]), runner), mode)

    assert (raised.value.reason, runner.calls) == (reason, [])


def test_direct_probes_nothing():
    runner = FakeProbeRunner({"bwrap": 0, "unshare": 0})

    _launch(_service(FakeProcessLauncher([_ended(0)]), runner), "direct")

    assert runner.calls == []


def test_two_launches_under_one_mode_probe_it_once():
    runner = FakeProbeRunner({"bwrap": 0})
    service = _service(FakeProcessLauncher([_ended(0), _ended(0)]), runner)

    _launch(service, "bwrap")
    _launch(service, "bwrap")

    assert runner.calls == [BWRAP_PROBE]


@pytest.mark.parametrize("exit_code, reads, limit", [
    pytest.param(0, [], None, id="clean-exit-reads-no-log"),
    pytest.param(None, [], None, id="timeout-reads-no-log"),
    pytest.param(1, [LOG], LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION),
                 id="non-zero-exit-reads-the-log"),
])
def test_the_log_is_read_only_after_a_non_zero_exit(exit_code, reads, limit):
    ended, log = _ended(exit_code), FakeLogTail({LOG: "working\n" + SESSION + "\n"})

    outcome, hit = _launch(_service(FakeProcessLauncher([ended]), log=log), "direct")

    assert (outcome is ended, hit, log.calls) == (True, limit, reads)


def test_the_handle_and_the_argv_as_a_list_reach_the_launcher_unchanged():
    handle, launcher = LaunchHandle(), FakeProcessLauncher([_ended(0)])

    _launch(_service(launcher), "direct", handle)

    assert launcher.calls == [("direct", ["claude", "-p", "hi"], WORKTREE, 30.0, LOG, handle)]
