"""The `probe` cases of the launcher's seam recording, replayed against `IsolationService.probe` over a fake runner:
one service per case, its steps in order, the runner's script and calls set afresh before each step."""

import re

import pytest

from tests.fakes.fake_probe_runner import FakeProbeRunner
from tests.modules.harness.launcher_recording import Case, cases, mutates, runner_answers
from unlit.modules.harness.application.services.isolation_service import IsolationService

ERRORS = {error.__name__: error for error in (ValueError, RuntimeError)}


@pytest.mark.parametrize("case", cases("probe"))
def test_each_probe_step_answers_what_am_recorded(case: Case):
    runner = FakeProbeRunner()
    service = IsolationService(runner)

    for step, answer, calls in zip(case.given["steps"], case.returned, case.observed["runner_calls"], strict=True):
        runner.answers, runner.mutates, runner.calls = runner_answers(step["runner"]), mutates(step["runner"]), []
        if "raised" in answer:
            expected = answer["raised"]
            with pytest.raises(ERRORS[expected["type"]], match=f"^{re.escape(expected['message'])}$") as raised:
                service.probe(step["mode"])
            assert type(raised.value).__name__ == expected["type"]
        else:
            assert service.probe(step["mode"]) == answer["returned"]
        assert runner.calls == calls
