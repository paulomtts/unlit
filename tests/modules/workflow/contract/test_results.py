"""Contract: what comes back from walking one subtask."""

import pytest

from unlit.modules.workflow.contract import CheckpointMismatched, SubtaskSummary, SubtaskWalked, WalkBusy, WalkRefused


@pytest.mark.parametrize("make", [
    pytest.param(lambda: SubtaskWalked(SubtaskSummary(status="stopped", before_phase="plan")), id="a walked subtask"),
    pytest.param(lambda: WalkRefused("p", "phase 'p': r"), id="a refusal naming a phase"),
    pytest.param(lambda: WalkRefused(None, "r"), id="a refusal naming no phase"),
    pytest.param(lambda: CheckpointMismatched("m"), id="a mismatched checkpoint"),
    pytest.param(lambda: WalkBusy("busy"), id="a busy journal"),
])
def test_walk_subtask_result_variants(make):
    assert make() == make()


def test_results_differ_by_any_field():
    assert (WalkRefused("p", "r") != WalkRefused(None, "r"), WalkBusy("a") != WalkBusy("b"),
            SubtaskWalked(SubtaskSummary()) != SubtaskWalked(SubtaskSummary(status="escalated"))) == (True, True, True)
