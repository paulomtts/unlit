from dataclasses import dataclass, field

import pytest

from unlit.modules.resources.contract import (
    NEW_PLACE,
    ClaimSlot,
    LeaveLine,
    LimitChanged,
    LineLeft,
    ReleaseSlot,
    ResourcesRefused,
    ResourcesShown,
    ShowResources,
    SlotGranted,
    SlotRefused,
    SlotReleased,
    SlotUnknown,
    SlotWithheld,
)
from unlit.modules.workflow.adapters.resources_step_slots import ResourcesStepSlots
from unlit.modules.workflow.domain.errors import EngineError, SlotsRefused
from unlit.modules.workflow.domain.slots import SlotAnswer

FIRST = LimitChanged("gate", None, 1, "start", {"memory_available": 0.5})
SECOND = LimitChanged("gate", 1, 2, "calm", {"memory_available": 0.7, "load": 0.2})
REFUSAL = "/cfg/machine.toml: resources.gates_max: must be an integer"


@dataclass
class StubResources:
    """The resources controller's four calls: each records the command it is given and answers `answer`."""

    answer: object
    received: list[object] = field(default_factory=list)

    def claim(self, cmd: ClaimSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def release(self, cmd: ReleaseSlot) -> object:
        self.received.append(cmd)
        return self.answer

    def show(self, cmd: ShowResources) -> object:
        self.received.append(cmd)
        return self.answer

    def leave(self, cmd: LeaveLine) -> object:
        self.received.append(cmd)
        return self.answer


FIRST_PAYLOAD = {"class": "gate", "old": None, "new": 1, "reason": "start", "inputs": {"memory_available": 0.5}}
SECOND_PAYLOAD = {"class": "gate", "old": 1, "new": 2, "reason": "calm", "inputs": {"memory_available": 0.7, "load": 0.2}}


def granted(hold: int, *changes: dict[str, object]) -> SlotAnswer:
    """The answer a grant of `hold` maps to: no limit, no running count, no reason."""
    return SlotAnswer(hold=hold, changes=changes, limit=0, running=0, reason="")


def withheld(limit: int, running: int, reason: str, *changes: dict[str, object]) -> SlotAnswer:
    """The answer a withheld claim maps to: no hold, its numbers and reason as given."""
    return SlotAnswer(hold=None, changes=changes, limit=limit, running=running, reason=reason)


@pytest.mark.parametrize("answer, kind, ceiling, expected", [
    pytest.param(SlotGranted(hold=3), "agent", 2, granted(3), id="a grant"),
    pytest.param(SlotWithheld(limit=2, running=2, reason="memory pressure"), "gate", None,
                 withheld(2, 2, "memory pressure"), id="a withheld claim keeps its numbers and reason"),
    pytest.param(SlotWithheld(limit=1, running=-1, reason="the slots could not be counted"), "gate", 4,
                 withheld(1, -1, "the slots could not be counted"), id="withheld and uncounted"),
    pytest.param(SlotWithheld(limit=2, running=2, reason="memory pressure", changes=(FIRST, SECOND)), "gate", None,
                 withheld(2, 2, "memory pressure", FIRST_PAYLOAD, SECOND_PAYLOAD), id="the changes become payloads"),
    pytest.param(SlotGranted(hold=5, changes=(FIRST,)), "gate", 1, granted(5, FIRST_PAYLOAD),
                 id="a grant carries its changes too"),
])
def test_a_claim_sends_one_command_and_maps_the_answer(answer, kind, ceiling, expected):
    resources = StubResources(answer)

    result = ResourcesStepSlots(resources).claim(kind, ceiling)

    assert result == expected
    assert result.granted is (expected.hold is not None)
    assert resources.received == [ClaimSlot(kind, ceiling)]


def test_a_grant_of_hold_zero_is_granted():
    answer = ResourcesStepSlots(StubResources(SlotGranted(hold=0))).claim("agent", None)

    assert (answer.granted, answer.hold) == (True, 0)


def test_a_refusal_is_raised_with_the_file_and_the_key():
    resources = StubResources(SlotRefused("MachineConfigError", REFUSAL))

    with pytest.raises(SlotsRefused) as raised:
        ResourcesStepSlots(resources).claim("gate", 2)

    assert str(raised.value) == REFUSAL
    assert raised.value.reason == REFUSAL
    assert isinstance(raised.value, EngineError)
    assert resources.received == [ClaimSlot("gate", 2)]


def test_a_kind_that_is_no_slot_class_is_refused_before_the_controller_is_asked():
    resources = StubResources(SlotGranted(hold=3))

    with pytest.raises(ValueError, match="'heavy'"):
        ResourcesStepSlots(resources).claim("heavy", 1)

    assert resources.received == []


FAULT = "limit; line fault: [Errno 28] No space left on device"


@pytest.mark.parametrize("answer, place, expected", [
    pytest.param(SlotWithheld(limit=1, running=1, reason="busy", place=NEW_PLACE), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="busy", place=NEW_PLACE),
                 id="a first ask names the new place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason="line", place=7), 7,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=7),
                 id="a later ask names its place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason="line", place=3), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason="line", place=3),
                 id="a withheld claim answers its place"),
    pytest.param(SlotGranted(hold=4), 7, granted(4), id="a grant answers no place"),
    pytest.param(SlotWithheld(limit=1, running=1, reason=FAULT, place=None), NEW_PLACE,
                 SlotAnswer(hold=None, changes=(), limit=1, running=1, reason=FAULT, place=None),
                 id="a reason with a line fault is passed verbatim"),
])
def test_a_claim_names_its_place_and_maps_the_place_answered(answer, place, expected):
    resources = StubResources(answer)

    result = ResourcesStepSlots(resources).claim("gate", 1, place)

    assert result == expected
    assert resources.received == [ClaimSlot("gate", 1, place)]


def test_a_leave_sends_one_command_and_answers_nothing():
    resources = StubResources(LineLeft())

    assert ResourcesStepSlots(resources).leave(3) is None
    assert resources.received == [LeaveLine(place=3)]


@pytest.mark.parametrize("answer, hold", [
    pytest.param(SlotReleased(), 3, id="released"),
    pytest.param(SlotUnknown(3), 3, id="unknown"),
    pytest.param(SlotReleased(), 0, id="hold zero"),
])
def test_a_release_is_passed_on_and_answers_nothing(answer, hold):
    resources = StubResources(answer)

    assert ResourcesStepSlots(resources).release(hold) is None
    assert resources.received == [ReleaseSlot(hold)]


@pytest.mark.parametrize("answer, nice", [
    pytest.param(ResourcesShown({"mode": "fixed", "costs": {}, "gate_nice": 10, "pressure": {}}), 10, id="the view's niceness"),
    pytest.param(ResourcesShown({"mode": "off"}), None, id="the governor off"),
    pytest.param(ResourcesRefused("MachineConfigError", REFUSAL), None, id="a refused show"),
    pytest.param(ResourcesShown({"gate_nice": True}), None, id="a boolean is no niceness"),
    pytest.param(ResourcesShown({"gate_nice": "10"}), None, id="a text is no niceness"),
])
def test_the_machines_niceness_is_read_from_the_view(answer, nice):
    resources = StubResources(answer)

    assert ResourcesStepSlots(resources).gate_nice() == nice
    assert resources.received == [ShowResources()]
