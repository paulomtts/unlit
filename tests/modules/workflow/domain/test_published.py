"""Unit: the values the workflow module hands out as they are, re-exported from where they are defined."""

import pytest

from unlit.modules.workflow.domain import adoption, board, checkpoint, dispatch, published, step_run, subtask, subtask_summary


@pytest.mark.parametrize("exported, defined", [
    pytest.param(published.Adoption, adoption.Adoption, id="Adoption"),
    pytest.param(published.Card, board.Card, id="Card"),
    pytest.param(published.CheckpointRecord, checkpoint.CheckpointRecord, id="CheckpointRecord"),
    pytest.param(published.SavedCheckpoint, checkpoint.SavedCheckpoint, id="SavedCheckpoint"),
    pytest.param(published.HarnessAssignment, dispatch.HarnessAssignment, id="HarnessAssignment"),
    pytest.param(published.RunPlace, step_run.RunPlace, id="RunPlace"),
    pytest.param(published.SubtaskFacts, subtask.SubtaskFacts, id="SubtaskFacts"),
    pytest.param(published.SubtaskStatus, subtask_summary.SubtaskStatus, id="SubtaskStatus"),
    pytest.param(published.SubtaskSummary, subtask_summary.SubtaskSummary, id="SubtaskSummary"),
])
def test_published_names_are_the_domain_values(exported, defined):
    assert exported is defined
