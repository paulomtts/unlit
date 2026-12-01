"""`detached_milestone_pause_resume` without `am`: its check passes a hand-built passing value, raw and masked, and
names each broken clause of it; the stream readers on hand-built lines."""

import copy
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.detached_pause_resume import (
    CASES,
    CHECKS,
    LIVES,
    SCENARIOS,
    detached_milestone_pause_resume_failures,
    is_subsequence,
    last_seqs,
    read_until_seqs,
    run_statuses,
    strictly_increasing_from_one,
)
from tests.scenario.drive import VERIFY
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-dpr-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

DATA = f"{ROOT}/sandbox/data/agent-manager"
PROJECT = f"{ROOT}/sandbox/project"
PID = 41234
HANDLED_AT = "2026-11-30T12:00:30+00:00"
NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")


def _cards():
    return {name: f"{index:02x}dddddd-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _journal(run_id, statuses, first_gseq=11):
    return [
        {
            "run_id": run_id,
            "seq": n,
            "gseq": first_gseq + n,
            "event": "run_upsert",
            "story": None,
            "card": None,
            "phase": None,
            "attempt": None,
            "payload": {"status": status},
            "ts": f"2026-11-30T12:00:{n:02d}+00:00",
        }
        for n, status in enumerate(statuses, start=1)
    ]


def _status(run_id, status, lease, requests):
    control = {"lease": lease, "requests": requests, "claims": []}
    return _ok(["status", run_id, "--repo-dir", PROJECT], {"run": {"status": status}, "control": control})


def _value():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    lines = _journal(run_id, LIVES)
    live = {"pid": PID, "live": True}
    handled = [{"command": "pause", "handled_at": HANDLED_AT}]
    done = {
        "run_id": run_id,
        "done": True,
        "resumed": True,
        "completed": [cards["a1"], cards["a2"], cards["b1"], cards["c1"]],
        "integrated": {"merged": [cards["A"], cards["B"], cards["C"]]},
    }
    hello = {"event": "watch", "schema": 2, "am": "0.1.0", "head": 12, "cursor_reset": False, "runs_dir": f"{DATA}/runs"}
    report = {
        "ok": True,
        "data": {
            "paused": True,
            "run_id": run_id,
            "resume": f"am resume {run_id}",
            "completed": [],
            "stopped": [{"story": cards["A"], "subtask": cards["a1"], "before_phase": "review"}],
        },
    }
    return {
        "cards": cards,
        "commands": [
            _ok(["run", "--milestone", cards["milestone"], "--detach"], {"run_id": run_id, "pid": PID, "detached": True}),
            _status(run_id, "started", live, []),
            _ok(
                ["pause", run_id, "--repo-dir", PROJECT],
                {"run_id": run_id, "command": "pause", "effective": "pause", "already_requested": False},
            ),
            _status(run_id, "started", live, handled),
            _status(run_id, "stopped", None, handled),
            _ok(["resume", run_id, "--repo-dir", PROJECT, "--verify", VERIFY], done),
            _ok(["watch", run_id], {"events": copy.deepcopy(lines)}),
        ],
        "streams": [{"argv": ["watch", run_id, "--follow"], "lines": [hello, *lines]}],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}}],
        "listing": _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": run_id, "lease": None}]}),
        "observed": {"report": report, "runs_dir": f"{DATA}/runs", "interrupt": {"exit_code": 0, "stderr": ""}},
    }


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_the_check_passes_a_passing_value(masked):
    value = _value()

    assert detached_milestone_pause_resume_failures(mask(value, ROOT) if masked else value) == []


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _hello(value):
    return value["streams"][0]["lines"][0]


def _report(value):
    return value["observed"]["report"]["data"]


def _both(value, change):
    for lines in (value["streams"][0]["lines"][1:], _data(value, 6)["events"]):
        change(lines)


def _stopped_to_started(lines):
    lines[1]["payload"]["status"] = "started"


def _repeat_a_seq(lines):
    lines[2]["seq"] = lines[1]["seq"]


ROWS = [
    ("detach:", lambda v: v["commands"][0].update(exit_code=1), "a detach that exits 1 fails"),
    ("detach:", lambda v: _data(v, 0).update(detached=False), "a run not detached fails"),
    ("hello:", lambda v: _hello(v).update(ok=False), "a refusal envelope for a hello fails"),
    ("hello:", lambda v: _hello(v).update(event="run_upsert"), "another first line fails"),
    ("hello:", lambda v: _hello(v).update(schema=1), "another schema fails"),
    ("hello:", lambda v: _hello(v).pop("am"), "a hello without am fails"),
    ("hello:", lambda v: _hello(v).update(runs_dir="/elsewhere"), "another runs folder fails"),
    ("held:", lambda v: _data(v, 1)["run"].update(status="stopped"), "a held run not started fails"),
    ("held:", lambda v: _data(v, 1)["control"]["lease"].update(live=False), "a held lease not live fails"),
    ("pause:", lambda v: _data(v, 2).update(effective="cancel"), "another effective control fails"),
    ("pause:", lambda v: _data(v, 2).update(already_requested=True), "a pause already requested fails"),
    ("pause:", lambda v: _data(v, 2).update(run_id="20261130T120009Z-0fffffff"), "a pause of another run fails"),
    ("handled:", lambda v: _data(v, 3)["control"].update(requests=[]), "no request fails"),
    ("handled:", lambda v: _data(v, 3)["control"]["requests"][0].update(handled_at=None), "an unhandled pause fails"),
    ("handled:", lambda v: _data(v, 3)["control"]["requests"].append({"command": "cancel", "handled_at": None}), "two requests fail"),
    ("parked:", lambda v: v["observed"]["report"].update(ok=False), "a report not ok fails"),
    ("parked:", lambda v: _report(v).update(paused=False), "a report not paused fails"),
    ("parked:", lambda v: _report(v).update(resume="am resume x"), "another resume hint fails"),
    ("parked:", lambda v: _report(v).update(escalated=True), "an escalated key fails"),
    ("parked:", lambda v: _report(v)["completed"].append(v["cards"]["a1"]), "a1 completed before the resume fails"),
    ("parked:", lambda v: _report(v)["stopped"][0].update(before_phase="implement"), "another parking point fails"),
    ("parked:", lambda v: _data(v, 4)["run"].update(status="started"), "a run not stopped after the report fails"),
    ("resumed:", lambda v: v["commands"][5].update(exit_code=1), "a resume that exits 1 fails"),
    ("resumed:", lambda v: _data(v, 5).update(resumed=False), "a run not resumed fails"),
    ("resumed:", lambda v: _data(v, 5).update(escalated=True), "an escalated resume fails"),
    ("resumed:", lambda v: _data(v, 5)["completed"].remove(v["cards"]["a1"]), "a1 not completed fails"),
    ("resumed:", lambda v: _data(v, 5)["integrated"]["merged"].pop(), "a story not merged fails"),
    ("final:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "a final status not done fails"),
    ("final:", lambda v: v["listing"]["envelope"]["data"]["runs"][0].update(lease={"pid": PID, "live": True}), "a lease at the end fails"),
    ("one stream:", lambda v: v["streams"][0]["lines"].pop(2), "a line missing from the stream fails"),
    ("one stream:", lambda v: _both(v, _stopped_to_started), "no stopped life fails"),
    ("one stream:", lambda v: _both(v, _repeat_a_seq), "a repeated seq fails"),
    ("interrupt:", lambda v: v["observed"]["interrupt"].update(exit_code=1), "a non-zero exit on SIGINT fails"),
    ("interrupt:", lambda v: v["observed"]["interrupt"].update(stderr="Traceback"), "stderr on SIGINT fails"),
]
"""The check's rows: `(prefix, change, id)`."""


@pytest.mark.parametrize("start, change", [pytest.param(start, change, id=label) for start, change, label in ROWS])
def test_the_check_names_each_failure(start, change):
    value = _value()
    change(value)

    failures = detached_milestone_pause_resume_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_run_statuses_collapse_repeats_and_skip_other_events():
    lines = [
        {"event": "run_upsert", "payload": {"status": "started"}},
        {"event": "phase_upsert", "payload": {"status": "done"}},
        {"event": "run_upsert", "payload": {"status": "started"}},
        {"event": "run_upsert", "payload": {"status": "stopped"}},
    ]

    assert run_statuses(lines) == ["started", "stopped"]


def test_is_subsequence_keeps_the_order():
    assert is_subsequence(["started", "stopped", "started", "done"], ["started", "stopped", "x", "started", "done"]) is True
    assert is_subsequence(["started", "stopped", "started", "done"], ["started", "done", "stopped"]) is False


@pytest.mark.parametrize(
    "values, expected",
    [
        pytest.param([1, 2, 5], True, id="increasing from 1"),
        pytest.param([3, 4], True, id="increasing from above 1"),
        pytest.param([], False, id="no value"),
        pytest.param([0, 1], False, id="from 0"),
        pytest.param([1, 1], False, id="a repeat"),
        pytest.param([1, None], False, id="a missing seq"),
    ],
)
def test_strictly_increasing_from_one(values, expected):
    assert strictly_increasing_from_one(values) is expected


def test_last_seqs_reads_each_run_s_highest_seq():
    events = [{"run_id": "R", "seq": 1}, {"run_id": "S", "seq": 4}, {"run_id": "R", "seq": 3}]

    assert last_seqs(events) == {"R": 3, "S": 4}


class _Lines:
    def __init__(self, read, pending):
        self.lines = list(read)
        self._pending = iter(pending)

    def next_line(self):
        line = next(self._pending)
        self.lines.append(line)
        return line


def test_read_until_seqs_reads_until_each_run_reaches_its_seq():
    follower = _Lines(
        [{"event": "watch"}, {"run_id": "R", "seq": 1}],
        [{"run_id": "S", "seq": 1}, {"run_id": "R", "seq": 2}, {"run_id": "S", "seq": 2}, {"run_id": "R", "seq": 3}],
    )

    read_until_seqs(follower, {"R": 2, "S": 2})

    assert follower.lines[-1] == {"run_id": "S", "seq": 2}


def test_the_case_is_registered_with_its_check():
    names = [case.name for case in CASES]

    assert names == ["detached_milestone_pause_resume"]
    assert list(SCENARIOS) == names
    assert CHECKS == {"detached_milestone_pause_resume": detached_milestone_pause_resume_failures}
    assert recorder.SCENARIOS["detached_milestone_pause_resume"] is SCENARIOS["detached_milestone_pause_resume"]
    assert recorder.CHECKS["detached_milestone_pause_resume"] is CHECKS["detached_milestone_pause_resume"]
