"""Use case: show the newest step costs of a class, of every run and project on the machine."""
import json

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.runstore.application.wired import (
    NEWER_REFUSAL,
    RUNS_DB,
    RecordedRunSeed,
    bad_event,
    controller,
    newer_store,
    wired,
)
from unlit.modules.runstore.application.controller import RunstoreController
from unlit.modules.runstore.contract import ShowStepCosts, StepCostEntry, StepCostsRefused, StepCostsShown

OTHER = SANDBOX / "other"


def _payload(wall: float, kind: str = "gate", without: str | None = None, **changes: object) -> str:
    """A `step_cost` payload of class `kind` costing `wall` wall seconds, 0.5 CPU seconds and 2048 KiB, with `changes`
    applied and the key `without` left out."""
    payload = {"class": kind, "wall_seconds": wall, "cpu_seconds": 0.5, "peak_rss_kb": 2048, **changes}
    payload.pop(without, None)
    return json.dumps(payload)


def _entry(wall: float) -> StepCostEntry:
    return StepCostEntry("gate", wall, 0.5, 2048)


def _costs(*events: tuple[str, str, str], runs: tuple[RecordedRunSeed, ...] = (RecordedRunSeed("r1"),)) -> RunstoreController:
    """The wired program with `runs` recorded and then each of `events`, `(run id, kind, payload text)`, appended."""
    runstore = wired(runs=runs).runstore
    for run_id, kind, payload in events:
        bad_event(run_id, kind=kind, payload=payload)
    return runstore


def _two_projects() -> RunstoreController:
    events = [(run_id, "step_cost", _payload(wall)) for run_id, wall in (("r1", 1.0), ("r2", 2.0), ("r1", 3.0), ("r2", 4.0))]
    return _costs(*events, runs=(RecordedRunSeed("r1"), RecordedRunSeed("r2", repository=OTHER)))


def _classes() -> RunstoreController:
    return _costs(
        ("r1", "step_cost", _payload(1.0)),
        ("r1", "step_cost", _payload(2.0, kind="agent")),
        ("r1", "warning", _payload(3.0)),
        ("r1", "step_cost", _payload(4.0)),
    )


def _not_costs() -> RunstoreController:
    return _costs(
        ("r1", "step_cost", _payload(1.0)),
        ("r1", "step_cost", _payload(2.0, without="peak_rss_kb")),
        ("r1", "step_cost", _payload(3.0, cpu_seconds=0)),
        ("r1", "step_cost", _payload(4.0, wall_seconds="1")),
        ("r1", "step_cost", _payload(5.0, peak_rss_kb=True)),
        ("r1", "step_cost", _payload(5.5, cpu_seconds=True)),
        ("r1", "step_cost", _payload(6.0, peak_rss_kb=1.5)),
        ("r1", "step_cost", _payload(7.0, cpu_seconds=float("nan"))),
        ("r1", "step_cost", _payload(8.0, wall_seconds=float("inf"))),
        ("r1", "step_cost", _payload(8.5).replace('"cpu_seconds": 0.5', '"cpu_seconds": 1e999')),
        ("r1", "step_cost", "{not json"),
        ("r1", "step_cost", _payload(9.0)),
    )


def _newer() -> RunstoreController:
    runstore = controller()
    newer_store()
    return runstore


@pytest.mark.parametrize("given, when, then, made", [
    pytest.param(
        _two_projects, ShowStepCosts("gate", limit=3), StepCostsShown((_entry(4.0), _entry(3.0), _entry(2.0))), True,
        id="the newest of every run and project",
    ),
    pytest.param(_classes, ShowStepCosts("gate"), StepCostsShown((_entry(4.0), _entry(1.0))), True, id="another class is left out"),
    pytest.param(
        _not_costs, ShowStepCosts("gate"), StepCostsShown((_entry(9.0), _entry(1.0))), True,
        id="a payload that is not a cost is skipped",
    ),
    pytest.param(controller, ShowStepCosts("gate"), StepCostsShown(()), False, id="no database yet answers none"),
    pytest.param(_newer, ShowStepCosts("gate"), StepCostsRefused("StoreSchemaError", NEWER_REFUSAL), True, id="a busy store is refused"),
])
def test_show_step_costs_result(given, when, then, made) -> None:
    runstore = given()
    assert (runstore.show_step_costs(when), RUNS_DB.exists()) == (then, made)


def _limited(refused: bool) -> RunstoreController:
    """The wired program; with `refused`, over a newer store, so any read would answer `StoreSchemaError`."""
    return _newer() if refused else controller()


def _outside(limit: int) -> str:
    return f"limit {limit} is outside 1 to 500: the newest step costs are read 1 to 500 at a time"


@pytest.mark.parametrize("limit, refused, then", [
    pytest.param(0, True, StepCostsRefused("ValueError", _outside(0)), id="0 is refused before the store is read"),
    pytest.param(501, True, StepCostsRefused("ValueError", _outside(501)), id="501 is refused before the store is read"),
    pytest.param(1, False, StepCostsShown(()), id="1 is accepted"),
    pytest.param(500, False, StepCostsShown(()), id="500 is accepted"),
])
def test_a_limit_outside_1_to_500_is_refused(limit, refused, then) -> None:
    assert _limited(refused).show_step_costs(ShowStepCosts("gate", limit=limit)) == then
