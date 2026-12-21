"""Use case: launch one agent process under a launcher mode and answer what happened."""
from datetime import UTC, datetime

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.modules.harness.application.wired import controller
from unlit.kernel.limits import LimitHit
from unlit.modules.harness.contract import (
    IsolationUnavailable,
    Launch,
    Launched,
    LauncherUnsupported,
    LaunchHandle,
    LaunchRefused,
    Outcome,
    ResolveIsolation,
)
from unlit.modules.harness.domain.errors import IsolationUnavailableError
from unlit.modules.harness.domain.launcher_form import BWRAP_PREFIX, SEAM_REASON, UNKNOWN_REASON, UNSHARE_PREFIX

LOG = SANDBOX / "d" / "unlit" / "runs" / "r1" / "card" / "plan.1" / "stdout.log"
WORKTREE = SANDBOX / "w"
HANDLE = LaunchHandle()
ARGV = ("claude", "-p", "hi")
SESSION = "You've hit your session limit · resets 10pm (America/Sao_Paulo)"
SESSION_HIT = LimitHit("session", datetime(2026, 10, 8, 1, 0, tzinfo=UTC), SESSION)
SHOWN_BWRAP = " ".join([*BWRAP_PREFIX, "true"])
SHOWN_UNSHARE = " ".join([*UNSHARE_PREFIX, "true"])
EMPTY_ARGV = "launcher argv is empty: there is no program to run"
NOT_A_DIRECTORY = (
    f"launcher cwd is not a directory: {WORKTREE} -- the worktree step runs before any dispatch, so this is a bug above"
    " the launcher, not a harness failure"
)
BAD_TIMEOUT = "launcher timeout must be positive, got nan"


def _launch(mode: str = "direct", argv: tuple[str, ...] = ARGV, timeout: float = 30.0) -> Launch:
    return Launch(mode=mode, argv=argv, cwd=WORKTREE, timeout=timeout, stdout_path=LOG, handle=HANDLE)


def _ended(exit_code: int | None) -> Outcome:
    return Outcome(argv=list(ARGV), exit_code=exit_code, timed_out=exit_code is None, duration=2.5, stdout_path=LOG)


@pytest.mark.parametrize("given, when, then", [
    pytest.param({"launches": [_ended(0)], "logs": {LOG: SESSION + "\n"}}, _launch(), Launched(_ended(0), None),
                 id="direct-exits-zero"),
    pytest.param({"launches": [_ended(1)], "logs": {LOG: "working\n" + SESSION + "\n"}}, _launch(),
                 Launched(_ended(1), SESSION_HIT), id="non-zero-exit-with-a-limit-line"),
    pytest.param({"launches": [_ended(1)], "logs": {LOG: "all fine\n"}}, _launch(), Launched(_ended(1), None),
                 id="non-zero-exit-no-limit"),
    pytest.param({"launches": [_ended(None)], "logs": {LOG: SESSION + "\n"}}, _launch(), Launched(_ended(None), None),
                 id="timed-out"),
    pytest.param({"launches": [_ended(-9)], "logs": {LOG: "all fine\n"}}, _launch(), Launched(_ended(-9), None),
                 id="killed-by-the-handle"),
    pytest.param({"probes": {"bwrap": 0}, "launches": [_ended(0)]}, _launch("bwrap"), Launched(_ended(0), None),
                 id="bwrap-launches"),
    pytest.param({"launches": [_ended(0)]}, _launch("container"), LauncherUnsupported("container", SEAM_REASON),
                 id="container-unsupported"),
    pytest.param({"launches": [_ended(0)]}, _launch("docker"), LauncherUnsupported("docker", UNKNOWN_REASON),
                 id="unknown-mode-unsupported"),
    pytest.param({"probes": {"bwrap": 1}, "launches": [_ended(0)]}, _launch("bwrap"),
                 IsolationUnavailable("bwrap", f"{SHOWN_BWRAP} exited 1"), id="bwrap-unavailable"),
    pytest.param(
        {"probes": {"unshare": FileNotFoundError(2, "No such file or directory", "unshare")}, "launches": [_ended(0)]},
        _launch("unshare"),
        IsolationUnavailable(
            "unshare", f"{SHOWN_UNSHARE} could not start: [Errno 2] No such file or directory: 'unshare'"
        ),
        id="unshare-unavailable",
    ),
    pytest.param({"launches": [ValueError(EMPTY_ARGV)]}, _launch(argv=()), LaunchRefused("ValueError", EMPTY_ARGV),
                 id="empty-argv-refused"),
    pytest.param({"launches": [NotADirectoryError(NOT_A_DIRECTORY)]}, _launch(),
                 LaunchRefused("NotADirectoryError", NOT_A_DIRECTORY), id="cwd-not-a-directory-refused"),
    pytest.param({"launches": [FileNotFoundError(2, "No such file or directory", "claude")]}, _launch(),
                 LaunchRefused("FileNotFoundError", "[Errno 2] No such file or directory: 'claude'"),
                 id="missing-executable-refused"),
    pytest.param({"launches": [ValueError(BAD_TIMEOUT)]}, _launch(timeout=float("nan")),
                 LaunchRefused("ValueError", BAD_TIMEOUT), id="bad-timeout-refused"),
])
def test_launch(given, when, then):
    harness = controller(
        logs=given.get("logs"),
        probes=FakeProbeRunner(given.get("probes")),
        launcher=FakeProcessLauncher(given.get("launches")),
    )

    assert harness.launch(when) == then


def test_an_isolation_error_out_of_the_launcher_is_never_a_refusal():
    harness = controller(launcher=FakeProcessLauncher([IsolationUnavailableError("bwrap", "gone")]))

    assert harness.launch(_launch()) == IsolationUnavailable("bwrap", "gone")


def test_an_interruption_propagates():
    harness = controller(launcher=FakeProcessLauncher([KeyboardInterrupt("stopped")]))

    with pytest.raises(KeyboardInterrupt, match="stopped"):
        harness.launch(_launch())


def test_a_launch_after_resolve_isolation_probes_the_mode_no_more():
    runner = FakeProbeRunner({"bwrap": 0})
    harness = controller(probes=runner, launcher=FakeProcessLauncher([_ended(0)]))

    harness.resolve_isolation(ResolveIsolation("bwrap"))
    result = harness.launch(_launch("bwrap"))

    assert (result, runner.calls) == (Launched(_ended(0), None), [[*BWRAP_PREFIX, "true"]])
