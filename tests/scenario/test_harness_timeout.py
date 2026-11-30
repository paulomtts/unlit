"""`timeout_killed_and_resumed` without `am`: its check passes a hand-built passing value, raw and masked, and names
each broken clause of it; the attempt readers on hand-built `am status` data."""

from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.drive import VERIFY
from tests.scenario.harness_timeout import (
    CASES,
    CHECKS,
    SCENARIOS,
    explore_phase,
    killed,
    timeout_killed_and_resumed_failures,
)
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-timeout-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
DETAIL = "the harness timed out and was killed after 60.1s"
NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")


def _cards():
    return {name: f"{index:02x}999999-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _attempt(n):
    return {"n": n, "status": "harness_error", "exit_code": None, "duration": 60.1, "dispatch": {"timeout": 60.0}}


def _status_data(cards, attempts):
    phase = {"name": "explore", "status": "failed", "detail": DETAIL, "attempts": [_attempt(n) for n in range(1, attempts + 1)]}
    return {"run": {"status": "escalated"}, "stories": [{"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "phases": [phase]}]}]}


def _upsert(status):
    return {"event": "run_upsert", "payload": {"status": status, "config": {"harness_timeout": 60.0}}}


def _value():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    stopped = {"run_id": run_id, "escalated": True, "subtask": cards["a1"], "failed_phase": "explore", "detail": DETAIL}
    events = [_upsert("started"), {"event": "phase_upsert", "payload": {}}, _upsert("escalated"), _upsert("started"), _upsert("escalated")]
    return {
        "cards": cards,
        "commands": [
            _ok(["run", "--milestone", cards["milestone"], "--harness-timeout", "60"], stopped, exit_code=1),
            _ok(["status", run_id, "--repo-dir", PROJECT], _status_data(cards, 1)),
            _ok(["resume", run_id, "--repo-dir", PROJECT, "--verify", VERIFY], {**stopped, "resumed": True}, exit_code=1),
        ],
        "runs": [
            {
                "run": run_id,
                "final_status": {"run": "escalated", "stories": []},
                "reads": {"status": _ok(["status", run_id], _status_data(cards, 2)), "events": _ok(["events", run_id], {"events": events})},
            }
        ],
        "observed": {"held_first": True, "killed": [True, True]},
    }


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_the_check_passes_a_passing_value(masked):
    value = _value()

    assert timeout_killed_and_resumed_failures(mask(value, ROOT) if masked else value) == []


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _final_explore(value):
    return value["runs"][0]["reads"]["status"]["envelope"]["data"]["stories"][0]["subtasks"][0]["phases"][0]


def _events(value):
    return value["runs"][0]["reads"]["events"]["envelope"]["data"]["events"]


ROWS = [
    ("first:", lambda v: v["commands"][0].update(exit_code=0), "a first run that exits 0 fails"),
    ("first:", lambda v: _data(v, 0).update(escalated=False), "a first run not escalated fails"),
    ("first:", lambda v: _data(v, 0).update(subtask=v["cards"]["a2"]), "another subtask fails"),
    ("first:", lambda v: _data(v, 0).update(failed_phase="spec"), "another phase fails"),
    ("first:", lambda v: v["observed"].update(held_first=False), "an explore never held fails"),
    ("first life:", lambda v: _data(v, 1)["stories"][0]["subtasks"][0]["phases"][0]["attempts"].append({"n": 2}),
     "a second attempt before the resume fails"),
    ("resumed:", lambda v: v["commands"][2].update(exit_code=0), "a resume that exits 0 fails"),
    ("resumed:", lambda v: _data(v, 2).update(resumed=False), "a run not resumed fails"),
    ("resumed:", lambda v: _data(v, 2).update(escalated=False), "a resume not escalated fails"),
    ("attempts:", lambda v: _final_explore(v).update(status="done"), "an explore not failed fails"),
    ("attempts:", lambda v: _final_explore(v)["attempts"].pop(), "one attempt fails"),
    ("attempts:", lambda v: _final_explore(v)["attempts"][1].update(status="ok"), "an attempt not a harness error fails"),
    ("attempts:", lambda v: _final_explore(v)["attempts"][0].update(exit_code=1), "an attempt with an exit status fails"),
    ("attempts:", lambda v: _final_explore(v)["attempts"][1]["dispatch"].update(timeout=1800.0), "the default timeout fails"),
    ("attempts:", lambda v: v["observed"].update(killed=[True, False]), "an attempt the hold gave up fails"),
    ("detail:", lambda v: _final_explore(v).update(detail="the harness failed"), "a detail without timed out fails"),
    ("kept:", lambda v: _events(v)[3]["payload"]["config"].update(harness_timeout=None), "a resume without the timeout fails"),
    ("kept:", lambda v: _events(v).__delitem__(slice(1, None)), "a single run_upsert fails"),
    ("status:", lambda v: v["runs"][0]["final_status"].update(run="done"), "a run not escalated fails"),
]
"""The check's rows: `(prefix, change, id)`."""


@pytest.mark.parametrize("start, change", [pytest.param(start, change, id=label) for start, change, label in ROWS])
def test_the_check_names_each_failure(start, change):
    value = _value()
    change(value)

    failures = timeout_killed_and_resumed_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_explore_phase_finds_the_card_s_explore():
    cards = _cards()

    assert explore_phase(_status_data(cards, 2), cards["a1"])["name"] == "explore"
    assert explore_phase(_status_data(cards, 2), cards["a2"]) == {}


@pytest.mark.parametrize(
    "durations, expected",
    [
        pytest.param([60.0, 61.3], [True, True], id="from the timeout"),
        pytest.param([119.9], [True], id="just below the give-up"),
        pytest.param([120.0], [False], id="at the stand-in's own give-up"),
        pytest.param([59.9], [False], id="before the timeout"),
        pytest.param([None], [False], id="no duration"),
    ],
)
def test_killed_counts_only_durations_from_the_timeout_to_the_give_up(durations, expected):
    phase = {"attempts": [{"duration": duration} for duration in durations]}

    assert killed(phase) == expected


def test_the_case_is_registered_with_its_check():
    assert [case.name for case in CASES] == ["timeout_killed_and_resumed"]
    assert list(SCENARIOS) == ["timeout_killed_and_resumed"]
    assert CHECKS == {"timeout_killed_and_resumed": timeout_killed_and_resumed_failures}
    assert recorder.SCENARIOS["timeout_killed_and_resumed"] is SCENARIOS["timeout_killed_and_resumed"]
    assert recorder.CHECKS["timeout_killed_and_resumed"] is CHECKS["timeout_killed_and_resumed"]
