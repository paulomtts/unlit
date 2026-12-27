"""Contract: the run tree and its config, as `runstore` hands them out."""

import pytest

from unlit.modules.runstore import contract
from unlit.modules.runstore.domain import published


@pytest.mark.parametrize(
    "listed, own",
    [
        (contract.Attempt, published.Attempt), (contract.CheckConfig, published.CheckConfig), (contract.Dispatch, published.Dispatch),
        (contract.HarnessAssignment, published.HarnessAssignment), (contract.PhaseRun, published.PhaseRun), (contract.Run, published.Run),
        (contract.RunConfig, published.RunConfig), (contract.StoryRun, published.StoryRun), (contract.SubtaskRun, published.SubtaskRun),
    ],
    ids=lambda record: record.__name__,
)
def test_the_contract_publishes_the_nine_records(listed, own):
    assert (listed is own, listed.__name__ in contract.__all__) == (True, True)
