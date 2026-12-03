"""The `resolve_isolation` cases of the launcher's seam recording, replayed through `HarnessController.resolve_isolation`
over a fake runner: one controller per case, its steps in order, the runner's script and calls set afresh before each
step."""

import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.application.helpers import controller
from tests.modules.harness.launcher_recording import Case, cases, mutates, runner_answers
from unlit.modules.harness.contract import Isolation, IsolationResolved, IsolationUnavailable, ResolveIsolation
from unlit.modules.harness.domain.errors import IsolationUnavailableError


@pytest.mark.parametrize("case", cases("resolve_isolation"))
def test_each_resolve_step_answers_what_am_recorded(case: Case):
    runner = FakeProbeRunner()
    harness = controller(runner=runner)

    for step, answer, calls in zip(case.given["steps"], case.returned, case.observed["runner_calls"], strict=True):
        runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []
        command = ResolveIsolation(step["requested"])
        if "returned" in answer:
            expected = answer["returned"]
            assert harness.resolve_isolation(command) == IsolationResolved(Isolation(expected["mode"], expected["warning"]))
        elif answer["raised"]["type"] == "IsolationUnavailableError":
            result = harness.resolve_isolation(command)
            assert isinstance(result, IsolationUnavailable)
            assert str(IsolationUnavailableError(result.mode, result.detail)) == answer["raised"]["message"]
        else:
            with pytest.raises(ValueError, match=f"^{re.escape(answer['raised']['message'])}$") as raised:
                harness.resolve_isolation(command)
            assert type(raised.value).__name__ == answer["raised"]["type"]
        assert runner.calls == calls
