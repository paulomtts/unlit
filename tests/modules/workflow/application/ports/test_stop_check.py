import pytest

from tests.fakes.fake_stop_check import FakeStopCheck
from unlit.modules.workflow.application.ports.stop_check import StopCheck


@pytest.mark.parametrize("answers, then", [
    pytest.param(None, [False, False, False], id="by default no stop is requested"),
    pytest.param((False, True), [False, True, True], id="the answers come in turn and the last repeats"),
])
def test_answers_are_scripted(answers, then):
    port: StopCheck = FakeStopCheck() if answers is None else FakeStopCheck(answers)

    asked = [port.stop_requested() for _ in then]

    assert (asked, port.calls) == (then, len(then))
