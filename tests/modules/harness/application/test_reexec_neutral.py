"""Use case: re-exec this process with no verification text in its argv."""
from pathlib import Path
from unittest.mock import Mock, call

import pytest

from tests.fakes.fake_detacher import FakeDetacher
from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.fake_project_locks import FakeProjectLocks
from tests.fakes.fake_run_folders import FakeRunFolders
from tests.modules.harness.application.helpers import limits
from unlit.modules.harness.application.controller import HarnessController
from unlit.modules.harness.application.logic.argv_guard import FROM_ENV_FLAG, VERIFY_ENV
from unlit.modules.harness.application.ports.detach_files import DetachFiles
from unlit.modules.harness.application.ports.reexec import Reexec
from unlit.modules.harness.application.services.detach_service import DetachService
from unlit.modules.harness.application.services.isolation_service import IsolationService
from unlit.modules.harness.application.services.launch_service import LaunchService
from unlit.modules.harness.application.services.lock_service import LockService
from unlit.modules.harness.application.services.reexec_neutral_service import ReexecNeutralService
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral

WARNING = "argv: verification commands visible in the process command line"
VISIBLE = ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), {})
NEUTRAL = call(["/usr/bin/unlit", "run", FROM_ENV_FLAG], {VERIFY_ENV: '["x"]'})


class Execed(Exception):
    """Stands in for an exec that succeeded and so never returned."""


def _controller(reexec: Reexec) -> HarnessController:
    limit_service, isolation_service = limits(), IsolationService(FakeProbeRunner())
    return HarnessController(
        limits=limit_service,
        reexec_neutral=ReexecNeutralService(reexec),
        detach=DetachService(folders=FakeRunFolders(Path("/d")), files=Mock(spec=DetachFiles), detacher=FakeDetacher()),
        isolation=isolation_service,
        locks=LockService(FakeProjectLocks()),
        launch=LaunchService(FakeProcessLauncher(), isolation_service, limit_service),
    )


@pytest.mark.parametrize("given, when, then, calls", [
    pytest.param(None, ReexecNeutral(("unlit", "run", "--card", "c"), {}), ArgvLeftAlone(), [], id="left-alone-no-verify"),
    pytest.param(
        None, ReexecNeutral(("unlit", "run", FROM_ENV_FLAG, "--verify", "x"), {VERIFY_ENV: '["operator"]'}), ArgvLeftAlone(), [],
        id="left-alone-already-neutral",
    ),
    pytest.param(None, ReexecNeutral(("unlit", "status", "--verify", "x"), {}), ArgvLeftAlone(), [], id="left-alone-other-command"),
    pytest.param(OSError("exec format error"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-exec-failed"),
    pytest.param(FileNotFoundError("no interpreter"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-interpreter-missing"),
    pytest.param(PermissionError("not executable"), VISIBLE, ArgvVisible(WARNING), [NEUTRAL], id="visible-permission-denied"),
])
def test_reexec_neutral_result(given, when, then, calls):
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = given
    result = _controller(reexec).reexec_neutral(when)
    assert (result, reexec.exec.call_args_list) == (then, calls)


def test_a_neutralizable_argv_reaches_the_port_neutral():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = Execed
    command = ReexecNeutral(("/usr/bin/unlit", "run", "--card", "c", "--verify", "uv run pytest"), {"UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        _controller(reexec).reexec_neutral(command)
    assert reexec.exec.call_args_list == [
        call(["/usr/bin/unlit", "run", FROM_ENV_FLAG, "--card", "c"], {"UNLIT_TEST_KEPT": "yes", VERIFY_ENV: '["uv run pytest"]'}),
    ]


def test_an_error_the_controller_does_not_handle_propagates():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        _controller(reexec).reexec_neutral(VISIBLE)


def test_the_callers_environment_is_not_mutated_when_the_exec_fails():
    reexec = Mock(spec=Reexec)
    reexec.exec.side_effect = OSError("exec format error")
    environ = {"PATH": "/bin", VERIFY_ENV: '["stale"]'}
    before = dict(environ)
    result = _controller(reexec).reexec_neutral(ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), environ))
    assert (result, environ) == (ArgvVisible(WARNING), before)
