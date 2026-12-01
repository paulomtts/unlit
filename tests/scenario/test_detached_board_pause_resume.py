"""`detached_board_pause_resume` without `am`: its check passes a hand-built passing value in the watch form, raw and
masked, and names each broken clause of it; the board builder with the real `brd`; the probes on a stand-in `uv`."""

import copy
import shutil
import sys
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.detached_board_pause_resume import (
    CASES,
    CHECKS,
    SCENARIOS,
    STREAM_PROPERTIES,
    TWO_MILESTONE_TITLES,
    build_two_milestone_board,
    detached_board_pause_resume_failures,
    named_runs,
    run_done,
    story_done,
    stream_properties,
)
from tests.scenario.drive import VERIFY, Pin, board_state
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import UNION_ATTRIBUTE
from tests.scenario.sandbox import build_sandbox

ROOT = Path("/tmp/unlit-dbpr-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

DATA = f"{ROOT}/sandbox/data/agent-manager"
PROJECT = f"{ROOT}/sandbox/project"
PID = 41234
FAKE_PIN_COMMIT = "74cc2a0" + "0" * 33
NAMES = ("first", "A", "B", "second", "C", "D", "a1", "b1", "c1", "d1")


def _cards():
    return {name: f"{index:02x}cccccc-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _line(run_id, seq, gseq, kind, status=None, story=None):
    return {
        "run_id": run_id,
        "seq": seq,
        "gseq": gseq,
        "event": kind,
        "story": story,
        "card": None,
        "phase": None,
        "attempt": None,
        "payload": {"status": status},
        "ts": "2026-11-30T12:00:00+00:00",
    }


def _lines(cards, first, second):
    return [
        _line(first, 1, 1, "run_upsert", "started"),
        _line(first, 2, 2, "phase_upsert", "done", cards["A"]),
        _line(first, 3, 3, "run_upsert", "stopped"),
        _line(first, 4, 4, "run_upsert", "started"),
        _line(first, 5, 5, "run_upsert", "done"),
        _line(second, 1, 6, "run_upsert", "started"),
        _line(second, 2, 7, "run_upsert", "done"),
    ]


def _value():
    cards = _cards()
    first, second = f"20261130T120001Z-{cards['first'][:8]}", f"20261130T120002Z-{cards['second'][:8]}"
    lines = _lines(cards, first, second)
    levels = [{"level": 0, "milestones": [cards["first"], cards["second"]]}]
    stopped = {
        "milestone_id": cards["first"],
        "status": "stopped",
        "paused": True,
        "run_id": first,
        "resume": f"am resume {first}",
        "completed": [cards["b1"]],
        "stopped": [{"story": cards["A"], "subtask": cards["a1"], "before_phase": "review"}],
    }
    finished = {
        "milestone_id": cards["second"],
        "status": "done",
        "done": True,
        "run_id": second,
        "integrated": {"merged": [cards["C"], cards["D"]]},
    }
    hello = {"event": "watch", "schema": 2, "am": "0.1.0", "head": 30, "cursor_reset": False, "runs_dir": f"{DATA}/runs"}
    resumed = {
        "done": True,
        "resumed": True,
        "run_id": first,
        "completed": [cards["a1"]],
        "integrated": {"merged": [cards["A"], cards["B"]]},
    }
    return {
        "cards": cards,
        "commands": [
            _ok(["run", "--board", "--repo-dir", PROJECT, "--detach"], {"board": True, "detached": True, "pid": PID, "levels": levels}),
            _ok(["status", first, "--repo-dir", PROJECT], {"run": {"status": "started"}, "control": {"lease": {"pid": PID, "live": True}}}),
            _ok(
                ["pause", first, "--repo-dir", PROJECT],
                {"run_id": first, "command": "pause", "effective": "pause", "already_requested": False},
            ),
            _ok(["status", first, "--repo-dir", PROJECT], {"run": {"status": "stopped"}}),
            _ok(["status", second, "--repo-dir", PROJECT], {"run": {"status": "done"}}),
            _ok(["resume", first, "--repo-dir", PROJECT, "--verify", VERIFY], resumed),
            _ok(["watch", "--all"], {"events": copy.deepcopy(lines)}),
        ],
        "streams": [{"argv": ["watch", "--all", "--follow"], "lines": [hello, *lines]}],
        "runs": [
            {"run": first, "final_status": {"run": "done", "stories": []}},
            {"run": second, "final_status": {"run": "done", "stories": []}},
        ],
        "listing": _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": first, "lease": None}, {"id": second, "lease": None}]}),
        "observed": {
            "order": "lanes",
            "run_of": {"first": first, "second": second},
            "runs_dir": f"{DATA}/runs",
            "report": {
                "ok": True,
                "data": {"board": True, "ok": False, "levels": copy.deepcopy(levels), "milestones": [stopped, finished]},
            },
            "report_unchanged": True,
            "interrupt": {"exit_code": 0, "stderr": ""},
            "properties": [dict.fromkeys((*LANE_PROPERTIES, *STREAM_PROPERTIES), True) for _ in range(2)],
        },
    }


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_the_check_passes_a_passing_value(masked):
    value = _value()

    assert detached_board_pause_resume_failures(mask(value, ROOT) if masked else value) == []


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _entries(value):
    return value["observed"]["report"]["data"]["milestones"]


def _both(value, change):
    change(value["streams"][0]["lines"][1:])
    change(_data(value, 6)["events"])


def _repeat_first_seq(lines):
    lines[1]["seq"] = 1


def _first_never_stopped(lines):
    lines[2]["payload"]["status"] = "started"


def _second_stopped(lines):
    lines[5]["payload"]["status"] = "stopped"


def _address_second(value):
    value["commands"][5]["argv"] = ["resume", value["observed"]["run_of"]["second"], "--verify", VERIFY]


ROWS = [
    ("order:", lambda v: v["observed"].pop("order"), "a body not in the lane form fails"),
    ("detach:", lambda v: v["commands"][0].update(exit_code=1), "a detach that exits 1 fails"),
    ("detach:", lambda v: _data(v, 0)["levels"][0]["milestones"].reverse(), "levels in another order fail"),
    ("hello:", lambda v: v["streams"][0]["lines"][0].update(event="run_upsert"), "another first line fails"),
    ("held:", lambda v: _data(v, 1)["run"].update(status="stopped"), "a held run not started fails"),
    ("pause:", lambda v: _data(v, 2).update(effective="cancel"), "another effective control fails"),
    ("pause:", _address_second, "a command addressing second's run fails"),
    ("report:", lambda v: v["observed"]["report"].update(ok=False), "a report not ok fails"),
    ("report:", lambda v: v["observed"]["report"]["data"].update(ok=True), "a board reported ok fails"),
    ("report:", lambda v: v["observed"]["report"]["data"].update(levels=[]), "other levels fail"),
    ("report:", lambda v: _entries(v).reverse(), "entries in another order fail"),
    ("report:", lambda v: _entries(v)[0].update(status="done"), "first not stopped fails"),
    ("report:", lambda v: _entries(v)[0].update(paused=False), "first not paused fails"),
    ("report:", lambda v: _entries(v)[0].update(resume="am resume x"), "another resume hint fails"),
    ("report:", lambda v: _entries(v)[0].update(escalated=True), "an escalated key fails"),
    ("report:", lambda v: _entries(v)[0]["completed"].append(v["cards"]["a1"]), "a1 completed before the resume fails"),
    ("report:", lambda v: _entries(v)[0]["stopped"].append({"story": v["cards"]["B"], "subtask": v["cards"]["b1"], "before_phase": "x"}),
     "b1 parked too fails"),
    ("report:", lambda v: _entries(v)[1].update(status="escalated"), "second not done fails"),
    ("report:", lambda v: _entries(v)[1].update(done=False), "second's done false fails"),
    ("report:", lambda v: _entries(v)[1].update(run_id=v["observed"]["run_of"]["first"]), "second run by first's run fails"),
    ("report:", lambda v: _entries(v)[1]["integrated"]["merged"].pop(), "a story of second not merged fails"),
    ("statuses:", lambda v: _data(v, 3)["run"].update(status="started"), "first not stopped after the board fails"),
    ("statuses:", lambda v: _data(v, 4)["run"].update(status="stopped"), "second not done after the board fails"),
    ("resumed:", lambda v: v["commands"][5].update(exit_code=1), "a resume that exits 1 fails"),
    ("resumed:", lambda v: _data(v, 5).update(escalated=True), "an escalated resume fails"),
    ("resumed:", lambda v: _data(v, 5)["completed"].clear(), "a1 not completed fails"),
    ("resumed:", lambda v: _data(v, 5)["integrated"]["merged"].pop(), "a story of first not merged fails"),
    ("resumed:", lambda v: v["runs"][0]["final_status"].update(run="escalated"), "first's final status not done fails"),
    ("resumed:", lambda v: v["listing"]["envelope"]["data"]["runs"][0].update(lease={"pid": PID, "live": True}),
     "a lease at the end fails"),
    ("report unchanged:", lambda v: v["observed"].update(report_unchanged=False), "a report the resume rewrote fails"),
    ("one stream:", lambda v: v["streams"][0]["lines"].pop(2), "a line missing from the stream fails"),
    ("one stream:", lambda v: _both(v, _repeat_first_seq), "a repeated seq fails"),
    ("one stream:", lambda v: _both(v, _first_never_stopped), "first never stopped fails"),
    ("one stream:", lambda v: _both(v, _second_stopped), "second stopped fails"),
    ("interrupt:", lambda v: v["observed"]["interrupt"].update(exit_code=1), "a non-zero exit on SIGINT fails"),
    ("properties[0]", lambda v: v["observed"]["properties"][0].update(stream_equals_read=False), "a stream unequal to its read fails"),
    ("properties[1]", lambda v: v["observed"]["properties"][1].pop("stream_seqs_increase"), "a missing stream property fails"),
]
"""The check's rows: `(prefix, change, id)`."""


@pytest.mark.parametrize("start, change", [pytest.param(start, change, id=label) for start, change, label in ROWS])
def test_the_check_names_each_failure(start, change):
    value = _value()
    change(value)

    failures = detached_board_pause_resume_failures(value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_stream_properties_compare_a_run_s_raw_lines_with_its_read():
    lines = [{"event": "watch"}, {"run_id": "R", "seq": 1}, {"run_id": "S", "seq": 1}, {"run_id": "R", "seq": 2}]
    events = [{"run_id": "R", "seq": 1}, {"run_id": "R", "seq": 2}, {"run_id": "S", "seq": 1}]

    assert stream_properties(lines, events, "R") == {"stream_equals_read": True, "stream_seqs_increase": True}
    assert stream_properties(lines[:3], events, "R") == {"stream_equals_read": False, "stream_seqs_increase": True}
    assert stream_properties([{"run_id": "R", "seq": 2}, {"run_id": "R", "seq": 2}], [], "R") == {
        "stream_equals_read": False,
        "stream_seqs_increase": False,
    }


def test_build_two_milestone_board_adds_conftest_s_ten_cards_in_order(sandbox):
    cards = build_two_milestone_board(sandbox)

    parents = {"A": "first", "B": "first", "C": "second", "D": "second", "a1": "A", "b1": "B", "c1": "C", "d1": "D"}
    on_board = {card["id"]: (card["title"], card["parent_id"]) for card in board_state(sandbox)}
    assert list(cards) == list(NAMES)
    assert on_board == {
        cards[name]: (TWO_MILESTONE_TITLES[name], cards[parents[name]] if name in parents else None) for name in NAMES
    }
    assert (sandbox.root / ".git" / "info" / "attributes").read_text(encoding="utf-8") == UNION_ATTRIBUTE


def _answering(tmp_path, answers):
    tools = tmp_path / "tools"
    tools.mkdir()
    for name in ("git", "brd"):
        (tools / name).symlink_to(shutil.which(name))
    uv = tools / "uv"
    script = (
        f"answers = {answers!r}\n"
        "key = sys.argv[5] if sys.argv[5] == 'runs' else sys.argv[6]\n"
        "print(json.dumps({'ok': True, 'data': answers[key]}))\n"
    )
    uv.write_text(f"#!{sys.executable}\nimport json, sys\n{script}", encoding="utf-8")
    uv.chmod(0o755)
    return build_sandbox(tmp_path / "sandbox", search_path=str(tools))


def _stories(*cards):
    return {"stories": [{"card_id": card, "status": "done"} for card in cards]}


def test_named_runs_names_each_run_by_its_stories(tmp_path):
    cards = _cards()
    answers = {"runs": {"runs": [{"id": "S"}, {"id": "R"}]}, "R": _stories(cards["A"], cards["B"]), "S": _stories(cards["C"], cards["D"])}

    assert named_runs(_answering(tmp_path, answers), Pin(tmp_path, FAKE_PIN_COMMIT), cards) == ("R", "S")


def test_named_runs_waits_while_one_run_is_listed(tmp_path):
    cards = _cards()
    answers = {"runs": {"runs": [{"id": "R"}]}, "R": _stories(cards["A"], cards["B"])}

    assert named_runs(_answering(tmp_path, answers), Pin(tmp_path, FAKE_PIN_COMMIT), cards) is None


@pytest.mark.parametrize(
    "status, story_expected, run_expected",
    [
        pytest.param({"run": {"status": "done"}, "stories": [{"card_id": "B", "status": "done"}]}, True, True, id="both done"),
        pytest.param({"run": {"status": "started"}, "stories": [{"card_id": "B", "status": "running"}]}, None, None, id="neither"),
        pytest.param({"run": {"status": "started"}, "stories": [{"card_id": "A", "status": "done"}]}, None, None, id="another story"),
    ],
)
def test_story_done_and_run_done_read_am_status(tmp_path, status, story_expected, run_expected):
    sandbox = _answering(tmp_path, {"R": status})
    pin = Pin(tmp_path, FAKE_PIN_COMMIT)

    assert story_done(sandbox, pin, "R", "B") is story_expected
    assert run_done(sandbox, pin, "R") is run_expected


def test_the_case_is_registered_with_its_check():
    assert [case.name for case in CASES] == ["detached_board_pause_resume"]
    assert list(SCENARIOS) == ["detached_board_pause_resume"]
    assert CHECKS == {"detached_board_pause_resume": detached_board_pause_resume_failures}
    assert recorder.SCENARIOS["detached_board_pause_resume"] is SCENARIOS["detached_board_pause_resume"]
    assert recorder.CHECKS["detached_board_pause_resume"] is CHECKS["detached_board_pause_resume"]
