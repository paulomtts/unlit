import pytest

from unlit.kernel.stop import StopSignal


class FakeAgent:
    def __init__(self) -> None:
        self.paused = 0

    def pause(self) -> None:
        self.paused += 1


def test_first_trigger_is_primary():
    stop = StopSignal()
    assert stop.trigger("A") is True and stop.trigger("B") is False
    assert stop.primary == "A" and stop.triggered


def test_trigger_pauses_registered_agents_and_late_registrations():
    stop, early, late = StopSignal(), FakeAgent(), FakeAgent()
    stop.register(early)
    stop.trigger("A")
    stop.register(late)
    assert early.paused == 1 and late.paused == 1


def test_unregistered_agents_are_not_paused():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.unregister(agent)
    stop.trigger("A")
    assert agent.paused == 0


def test_request_pauses_registered_agents_and_leaves_primary_unset():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.request("pause")
    assert agent.paused == 1 and stop.triggered
    assert stop.primary is None and stop.requested == "pause"
    stop.request("pause")
    assert agent.paused == 2


def test_request_returns_whether_requested_changed():
    stop = StopSignal()
    assert stop.request("pause") is True
    assert stop.request("pause") is False
    assert stop.request("cancel") is True
    assert stop.request("pause") is False
    assert stop.request("cancel") is False
    assert stop.requested == "cancel"


def test_cancel_overrides_pause_and_pause_after_cancel_is_a_noop():
    paused_first = StopSignal()
    paused_first.request("pause")
    paused_first.request("cancel")
    assert paused_first.requested == "cancel"

    cancelled_first = StopSignal()
    assert cancelled_first.request("cancel") is True
    assert cancelled_first.request("pause") is False
    assert cancelled_first.requested == "cancel"


def test_agent_registered_after_request_is_paused_at_once():
    stop, late = StopSignal(), FakeAgent()
    stop.request("pause")
    stop.register(late)
    assert late.paused == 1


def test_first_trigger_after_a_request_becomes_primary():
    stop = StopSignal()
    stop.request("pause")
    assert stop.trigger("A") is True and stop.trigger("B") is False
    assert stop.primary == "A" and stop.requested == "pause" and stop.triggered


def test_an_unknown_command_is_refused_before_any_effect():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    with pytest.raises(ValueError, match="stop"):
        stop.request("stop")
    assert agent.paused == 0 and not stop.triggered and stop.requested is None


def test_unregistering_an_agent_never_registered_is_a_no_op():
    stop, registered = StopSignal(), FakeAgent()
    stop.register(registered)
    stop.unregister(FakeAgent())
    stop.trigger("A")
    assert registered.paused == 1


def test_an_agent_registered_twice_is_paused_once_per_stop():
    stop, agent = StopSignal(), FakeAgent()
    stop.register(agent)
    stop.register(agent)
    stop.trigger("A")
    assert agent.paused == 1


def test_a_fresh_signal_is_not_a_stop_request():
    assert StopSignal().stop_requested() is False


@pytest.mark.parametrize("fire", [
    pytest.param(lambda signal: signal.request("pause"), id="a pause"),
    pytest.param(lambda signal: signal.request("cancel"), id="a cancel"),
    pytest.param(lambda signal: signal.trigger("2143808b"), id="an escalation"),
])
def test_stop_requested_after_a_stop(fire):
    signal = StopSignal()

    fire(signal)

    assert signal.stop_requested() is True


def test_an_abort_fires_the_signal_pauses_its_agents_and_calls_each_kill_once():
    stop, agent, killed = StopSignal(), FakeAgent(), []
    stop.register(agent)
    stop.on_abort(lambda: killed.append("a"))
    stop.on_abort(lambda: killed.append("b"))

    stop.abort()
    stop.abort()

    assert (killed, agent.paused, stop.aborted, stop.triggered, stop.requested, stop.primary) == (
        ["a", "b"], 1, True, True, None, None,
    )


def test_a_kill_given_after_the_abort_is_called_at_once():
    stop, killed = StopSignal(), []
    stop.abort()

    stop.on_abort(lambda: killed.append("late"))

    assert killed == ["late"]


def test_a_withdrawn_kill_is_not_called():
    stop, killed = StopSignal(), []
    withdraw = stop.on_abort(lambda: killed.append("gone"))
    stop.on_abort(lambda: killed.append("kept"))

    withdraw()
    withdraw()
    stop.abort()

    assert killed == ["kept"]


@pytest.mark.parametrize("fire", [
    pytest.param(lambda signal: signal.request("cancel"), id="a cancel"),
    pytest.param(lambda signal: signal.trigger("2143808b"), id="an escalation"),
])
def test_a_stop_that_is_no_interrupt_kills_nothing(fire):
    stop, killed = StopSignal(), []
    stop.on_abort(lambda: killed.append("x"))

    fire(stop)

    assert (killed, stop.aborted) == ([], False)
