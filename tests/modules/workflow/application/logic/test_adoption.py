from datetime import UTC, datetime
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.adoption import (
    adoptable_attempt,
    declined_warning,
    recorded_phase,
    reused_warning,
)
from unlit.modules.workflow.domain.dispatch import Dispatch
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, RecordedPhase, RecordedRun, RecordedSubtask

CARD_ID = "bf8e415b"
OTHER_CARD = "0c1d2e3f"
STORY = "2143808b"
OTHER_STORY = "5e6f7a8b"
SOURCE = Path("/data/unlit/runs/r0") / CARD_ID
FIRST_START = datetime(2026, 12, 1, 2, 7, tzinfo=UTC)
SECOND_START = datetime(2026, 12, 2, 2, 7, tzinfo=UTC)


def recorded(name: str, started_at: datetime = FIRST_START) -> RecordedPhase:
    return RecordedPhase(PhaseRecord(name, "agent", "done", started_at, started_at, None), ())


def attempt(n: int, status: str) -> AttemptRecord:
    folder = SOURCE / f"explore.{n}"
    dispatch = Dispatch(harness="fake", model="fake-model", role="explorer", cwd=Path("/work/tree"),
                        prompt_path=folder / "prompt.txt", result_path=folder / "result.json", timeout=45.0)
    ended = status != "started"
    return AttemptRecord(n, dispatch, status, 0 if ended else None, 1.25 if ended else None, folder / "prompt.txt",
                         folder / "result.json", folder / "stdout.log")


EXPLORE = recorded("explore")
LATER_EXPLORE = recorded("explore", SECOND_START)
SPEC = recorded("spec")


@pytest.mark.parametrize("subtasks, card_id, phase_name, then", [
    pytest.param((RecordedSubtask(STORY, OTHER_CARD, (LATER_EXPLORE,)), RecordedSubtask(OTHER_STORY, CARD_ID, (EXPLORE,))),
                 CARD_ID, "explore", EXPLORE, id="the card under the second story is found"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (EXPLORE,)), RecordedSubtask(OTHER_STORY, CARD_ID, (LATER_EXPLORE,))),
                 CARD_ID, "explore", EXPLORE, id="the first subtask with the card wins"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC,)), RecordedSubtask(OTHER_STORY, CARD_ID, (LATER_EXPLORE,))),
                 CARD_ID, "explore", LATER_EXPLORE, id="a later subtask of the card is searched when the first lacks the phase"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC, EXPLORE)),), CARD_ID, "explore", EXPLORE,
                 id="the phase is found among the card's phases"),
    pytest.param((RecordedSubtask(STORY, CARD_ID, (SPEC,)),), CARD_ID, "explore", None,
                 id="a phase name never recorded is None"),
    pytest.param((RecordedSubtask(STORY, OTHER_CARD, (EXPLORE,)),), CARD_ID, "explore", None,
                 id="a card never recorded is None"),
    pytest.param((), CARD_ID, "explore", None, id="an empty run is None"),
])
def test_recorded_phase(subtasks, card_id, phase_name, then):
    assert recorded_phase(RecordedRun("r0", subtasks), card_id, phase_name) == then


OK_OK_HE = (attempt(1, "ok"), attempt(2, "ok"), attempt(3, "harness_error"))


@pytest.mark.parametrize("attempts, floor, then", [
    pytest.param(OK_OK_HE, 0, attempt(2, "ok"), id="the highest ok above floor 0"),
    pytest.param(OK_OK_HE, 1, attempt(2, "ok"), id="the highest ok above floor 1"),
    pytest.param(OK_OK_HE, 2, None, id="nothing above floor 2"),
    pytest.param((attempt(2, "ok"), attempt(1, "ok")), 0, attempt(2, "ok"), id="the highest number wins in any order"),
    pytest.param((attempt(1, "ok"), attempt(2, "started")), 0, attempt(1, "ok"),
                 id="a started attempt with the highest number is passed over"),
    pytest.param((attempt(1, "harness_error"), attempt(2, "schema_invalid"), attempt(3, "gate_failed")), 0, None,
                 id="harness_error, schema_invalid and gate_failed never qualify"),
    pytest.param((), 0, None, id="no attempts"),
])
def test_adoptable_attempt(attempts, floor, then):
    assert adoptable_attempt(attempts, floor) == then


def test_the_warnings():
    assert (reused_warning("explore", 2, "r0"), declined_warning("explore", 2, "r0", "a gate failed"),
            declined_warning("explore", None, "r0", "its events cannot be read: LookupError: gone")) == (
        "phase 'explore' was not dispatched again: attempt 2 of run r0 had already succeeded (result reused)",
        "phase 'explore': attempt 2 of run r0 was not reused (a gate failed); dispatching again",
        "phase 'explore': attempt ? of run r0 was not reused (its events cannot be read: LookupError: gone); dispatching"
        " again")
