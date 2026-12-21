"""Use case: load a run of a repository's project."""
import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runstore.application.wired import NEWER_REFUSAL, RecordedRunSeed, controller, newer_store
from unlit.modules.runstore.contract import LoadRun, ReadRefused, RunLoaded

LOCATED = REPO / ".." / "repo"
OTHER = SANDBOX / "other"
NOWHERE = SANDBOX / "nowhere"
NOT_A_FOLDER = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
KEYS = ("id", "repo_dir", "status")


def _loaded(result):
    assert isinstance(result, RunLoaded) and result.run is not None, result
    return {key: result.run[key] for key in KEYS}


def _runstore(runs, newer):
    runstore = controller(runs=runs)
    if newer:
        newer_store()
    return runstore


def _load(given, when):
    result = _runstore(*given).load_run(when)
    if isinstance(result, RunLoaded) and result.run is not None:
        return RunLoaded(_loaded(result))
    return result


@pytest.mark.parametrize("given, when, then", [
    pytest.param(
        ((RecordedRunSeed("r1"),), False),
        LoadRun(LOCATED, "r1"),
        RunLoaded({"id": "r1", "repo_dir": str(REPO), "status": "started"}),
        id="loaded",
    ),
    pytest.param(((), False), LoadRun(LOCATED, "r1"), RunLoaded(None), id="none"),
    pytest.param(((), True), LoadRun(LOCATED, "r1"), ReadRefused("StoreSchemaError", NEWER_REFUSAL), id="refused busy"),
    pytest.param(
        ((), False), LoadRun(NOWHERE, "r1"), ReadRefused("RepoDirError", NOT_A_FOLDER), id="refused no folder",
    ),
])
def test_load_run_result(given, when, then):
    assert _load(given, when) == then


def test_the_run_is_loaded_from_the_located_repository() -> None:
    runstore = controller(runs=[RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=OTHER)])
    loaded = _loaded(runstore.load_run(LoadRun(LOCATED, "r1")))
    assert (loaded, runstore.load_run(LoadRun(LOCATED, "r2"))) == (
        {"id": "r1", "repo_dir": str(REPO), "status": "started"},
        RunLoaded(None),
    )
