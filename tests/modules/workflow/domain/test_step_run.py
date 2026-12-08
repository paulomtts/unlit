from pathlib import Path

import pytest

from unlit.modules.workflow.domain.step_run import LOG_DIR_PARAMETER, RUN_ID_PARAMETER, RunPlace, StepOutcome


def test_a_run_place_refuses_an_empty_run_id():
    with pytest.raises(ValueError, match="run id"):
        RunPlace("", Path("/d/unlit/runs/r"))


def test_a_run_place_keeps_its_id_and_folder():
    place = RunPlace("run-2026-09-30-01", Path("/d/unlit/runs/run-2026-09-30-01"))
    assert (place.run_id, place.folder) == ("run-2026-09-30-01", Path("/d/unlit/runs/run-2026-09-30-01"))


def test_a_step_outcome_defaults():
    outcome = StepOutcome(ok=True)
    assert (outcome.result, outcome.detail, outcome.warnings, outcome.skip_to) == (None, None, [], None)


def test_each_outcome_has_its_own_warnings():
    first, second = StepOutcome(ok=True), StepOutcome(ok=True)
    first.warnings.append("w")
    assert second.warnings == []


def test_the_engine_parameter_names():
    assert (LOG_DIR_PARAMETER, RUN_ID_PARAMETER) == ("log_dir", "run_id")


def test_a_step_outcome_is_not_a_gate_failure_by_default():
    assert StepOutcome(ok=False).gate_failed is False
    assert StepOutcome(ok=True).gate_failed is False
