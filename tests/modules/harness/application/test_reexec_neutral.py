"""Use case: re-exec this process with no verification text in its argv."""
from unittest.mock import call

import pytest

from tests.modules.harness.application.wired import wired
from unlit.modules.harness.application.logic.argv_guard import FROM_ENV_FLAG, VERIFY_ENV
from unlit.modules.harness.contract import ArgvLeftAlone, ArgvVisible, ReexecNeutral

WARNING = "argv: verification commands visible in the process command line"
VISIBLE = ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), {})
NEUTRAL = call(["/usr/bin/unlit", "run", FROM_ENV_FLAG], {VERIFY_ENV: '["x"]'})


class Execed(Exception):
    """Stands in for an exec that succeeded and so never returned."""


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
    w = wired()
    w.fakes.reexec.exec.side_effect = given
    result = w.harness.reexec_neutral(when)
    assert (result, w.fakes.reexec.exec.call_args_list) == (then, calls)


def test_a_neutralizable_argv_reaches_the_port_neutral():
    w = wired()
    w.fakes.reexec.exec.side_effect = Execed
    command = ReexecNeutral(("/usr/bin/unlit", "run", "--card", "c", "--verify", "uv run pytest"), {"UNLIT_TEST_KEPT": "yes"})
    with pytest.raises(Execed):
        w.harness.reexec_neutral(command)
    assert w.fakes.reexec.exec.call_args_list == [
        call(["/usr/bin/unlit", "run", FROM_ENV_FLAG, "--card", "c"], {"UNLIT_TEST_KEPT": "yes", VERIFY_ENV: '["uv run pytest"]'}),
    ]


def test_an_error_the_controller_does_not_handle_propagates():
    w = wired()
    w.fakes.reexec.exec.side_effect = RuntimeError("boom")
    with pytest.raises(RuntimeError, match="boom"):
        w.harness.reexec_neutral(VISIBLE)


def test_the_callers_environment_is_not_mutated_when_the_exec_fails():
    w = wired()
    w.fakes.reexec.exec.side_effect = OSError("exec format error")
    environ = {"PATH": "/bin", VERIFY_ENV: '["stale"]'}
    before = dict(environ)
    result = w.harness.reexec_neutral(ReexecNeutral(("/usr/bin/unlit", "run", "--verify", "x"), environ))
    assert (result, environ) == (ArgvVisible(WARNING), before)
