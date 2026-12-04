import pytest

from unlit.modules.runs.application.logic.reported_errors import REPORTED_ERRORS
from unlit.modules.runs.domain.errors import (
    BoardError,
    BoardLogExistsError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    DependencyCycleError,
    DetachRefusedError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    WorkflowStepError,
)


@pytest.mark.parametrize("error, reported", [
    pytest.param(StoryNotFoundError, True, id="an unknown story"),
    pytest.param(StoryBlockedError, True, id="a blocked story"),
    pytest.param(MilestoneNotFoundError, True, id="an unknown milestone"),
    pytest.param(CensusOrderError, True, id="unordered siblings"),
    pytest.param(DependencyCycleError, True, id="a blocker cycle"),
    pytest.param(MilestoneBlockersError, True, id="too many blockers"),
    pytest.param(BoardLogExistsError, True, id="an existing board log"),
    pytest.param(ValueError, True, id="a refused input"),
    pytest.param(ParentlessCardError, True, id="a parentless card"),
    pytest.param(ClaimedError, True, id="a claim"),
    pytest.param(RunIsLiveError, True, id="a live run"),
    pytest.param(BoardError, True, id="a board failure"),
    pytest.param(RecordsRefusedError, True, id="a refused store"),
    pytest.param(RepositoryBusyError, True, id="a busy repository"),
    pytest.param(WorkflowStepError, True, id="a failed step"),
    pytest.param(SubtaskWalkError, True, id="a failed walk"),
    pytest.param(CheckpointMismatchError, True, id="a mismatched checkpoint"),
    pytest.param(RuntimeError, False, id="a bug"),
    pytest.param(DetachRefusedError, False, id="a refused detach"),
    pytest.param(KeyboardInterrupt, False, id="an interrupt"),
])
def test_reported_errors(error, reported):
    assert issubclass(error, REPORTED_ERRORS) is reported
