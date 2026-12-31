from dataclasses import FrozenInstanceError

import pytest

from unlit.modules.workflow.domain.slots import NEW_PLACE, Seat, SlotAnswer, StepCaps


@pytest.mark.parametrize("hold, granted", [
    pytest.param(3, True, id="a hold is granted"),
    pytest.param(0, True, id="a hold of zero is granted"),
    pytest.param(None, False, id="no hold is withheld"),
])
def test_an_answer_is_granted_exactly_when_it_has_a_hold(hold, granted):
    assert SlotAnswer(hold=hold, limit=2, running=2, reason="memory pressure", changes=()).granted is granted


def test_an_answer_has_no_place_unless_given():
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line").place is None
    assert SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=4).place == 4
    assert NEW_PLACE == 0


def test_a_seat_has_no_attempt_unless_given():
    assert Seat(story_id="s", card_id="c", phase="implement").attempt is None
    assert Seat(story_id="s", card_id="c", phase="implement", attempt=2).attempt == 2
    assert Seat(story_id=None, card_id=None, phase=None) == Seat(story_id=None, card_id=None, phase=None)


@pytest.mark.parametrize("build", [
    pytest.param(lambda: Seat("s", "c", "implement"), id="a seat"),
    pytest.param(lambda: SlotAnswer(3, (), 0, 0, ""), id="an answer"),
])
def test_a_seat_and_an_answer_are_built_by_keyword_only(build):
    with pytest.raises(TypeError):
        build()


def test_step_caps_set_no_ceiling_by_default():
    caps = StepCaps()

    assert (caps.agents_max, caps.gates_max, caps.gate_nice) == (None, None, None)


@pytest.mark.parametrize("value, field", [
    pytest.param(Seat(story_id="s", card_id="c", phase="implement"), "phase", id="a seat"),
    pytest.param(SlotAnswer(hold=3, changes=(), limit=0, running=0, reason=""), "hold", id="an answer"),
    pytest.param(StepCaps(), "agents_max", id="step caps"),
])
def test_the_values_are_frozen(value, field):
    with pytest.raises(FrozenInstanceError):
        setattr(value, field, 1)
