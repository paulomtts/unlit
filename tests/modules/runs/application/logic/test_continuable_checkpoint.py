import pytest

from unlit.modules.runs.application.logic.continuable_checkpoint import is_continuable, pending_phase


def turn(phase: str) -> dict[str, dict[str, object]]:
    return {"kwargs": {"phase": phase, "loop": 0}}


@pytest.mark.parametrize("agent, phase", [
    pytest.param({"current_turn": turn("plan"), "queue": [turn("implement")]}, "plan", id="turn-in-flight-wins"),
    pytest.param({"current_turn": None, "queue": [turn("implement"), turn("review")]}, "implement", id="queue-head"),
    pytest.param({"current_turn": {}, "queue": [turn("implement")]}, "implement", id="empty-turn-reads-as-none"),
    pytest.param({"queue": [turn("spec")]}, "spec", id="no-current-turn-key"),
    pytest.param({"current_turn": None, "queue": []}, None, id="empty-queue"),
    pytest.param({}, None, id="no-keys"),
])
def test_pending_phase_is_the_turn_in_flight_else_the_queue_head(agent, phase):
    assert pending_phase(agent) == phase


@pytest.mark.parametrize("agent", [
    pytest.param({"current_turn": {"x": 1}}, id="no-kwargs"),
    pytest.param({"queue": [{"kwargs": {"loop": 0}}]}, id="no-phase"),
])
def test_pending_phase_refuses_a_turn_without_a_phase(agent):
    with pytest.raises(KeyError):
        pending_phase(agent)


@pytest.mark.parametrize("digest, agent, continuable", [
    pytest.param("d1", {"queue": [turn("implement")]}, True, id="parked"),
    pytest.param("d0", {"queue": [turn("implement")]}, False, id="another-digest"),
    pytest.param("d1", {"current_turn": None, "queue": []}, False, id="escalated-with-no-turn"),
    pytest.param("d1", {"current_turn": turn("review"), "queue": []}, True, id="escalated-still-holding-a-turn"),
    pytest.param("d0", {"current_turn": {"x": 1}}, False, id="another-digest-with-a-malformed-turn"),
])
def test_a_checkpoint_is_continuable_only_under_the_task_digest_with_a_turn_left(digest, agent, continuable):
    assert is_continuable(digest, agent, "d1") is continuable
