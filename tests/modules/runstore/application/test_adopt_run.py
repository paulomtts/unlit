"""Use case: adopt a handed-off run."""
import pytest

from tests.fakes.edges import NOW, REPO, SANDBOX
from tests.modules.runstore.application.wired import RecordedRunSeed, controller
from unlit.modules.runstore.contract import (
    AdoptRun,
    Applied,
    CheckpointEntry,
    CheckpointShown,
    HandOffRun,
    HoldRefused,
    HoldRun,
    LeaseNotHeld,
    Recorded,
    ReleaseRun,
    RunAdopted,
    RunHeld,
    SaveCheckpoint,
    SavedEntry,
    ShowRunCheckpoint,
)

NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
NOT_HELD = "this process lost the lease of run 'r1': no process holds it now"
ENTRY = CheckpointEntry("task", "d1", "turn", {}, NOW, None)


def _handed_off(runstore):
    hold = runstore.hold_run(HoldRun(REPO, "r1"))
    assert isinstance(hold, RunHeld), hold
    assert runstore.hand_off_run(HandOffRun(hold.token)) == Applied()
    assert runstore.release_run(ReleaseRun(hold.token)) == Applied()
    return hold.token


def _token(runstore, handed_off):
    if not handed_off:
        return None
    return _handed_off(runstore)


def _adopt(runstore, when):
    result = runstore.adopt_run(when)
    if isinstance(result, RunAdopted):
        runstore.release_run(ReleaseRun(when.token))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(True, lambda token: AdoptRun(REPO, "r1", token), RunAdopted(), id="adopted"),
    pytest.param(
        False, lambda token: AdoptRun(REPO, "r1", "t1"), LeaseNotHeld("LeaseLostError", NOT_HELD), id="lease not held",
    ),
    pytest.param(
        False, lambda token: AdoptRun(NOWHERE, "r1", "t1"), HoldRefused("RepoDirError", NOT_A_FOLDER), id="refused",
    ),
])
def test_adopt_run_result(given, when, then):
    runstore = controller(runs=[RecordedRunSeed("r1")])
    assert _adopt(runstore, when(_token(runstore, given))) == then


def test_the_lease_is_adopted_in_the_located_repository_under_its_token() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1")])
    token = _handed_off(runstore)
    refused = runstore.adopt_run(AdoptRun(REPO, "r1", "t1"))
    assert isinstance(refused, LeaseNotHeld) and refused.kind == "LeaseLostError", refused
    assert runstore.adopt_run(AdoptRun(REPO, "r1", token)) == RunAdopted()
    try:
        assert runstore.save_checkpoint(SaveCheckpoint("c1", ENTRY)) == Recorded()
    finally:
        runstore.release_run(ReleaseRun(token))
    assert runstore.show_run_checkpoint(ShowRunCheckpoint("r1", "c1")) == CheckpointShown(SavedEntry("r1", "c1", 0, ENTRY))
