"""The `live_*` family without `am`: each check passes a hand-built passing value in the lane form, raw and masked,
and names each broken clause of it; the reset board's redraw with the real `brd`."""

from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.drive import VERIFY, board_state
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.live_control import (
    CASES,
    CHECKS,
    SCENARIOS,
    build_reset_board,
    live_cancel_relaunch_failures,
    live_pause_resume_failures,
    live_reset_relaunch_failures,
    subtask_node,
)
from tests.scenario.masking import mask
from tests.scenario.milestone_run import TWO_STORY_TITLES
from tests.scenario.production_wiring import AGENT_PHASES

ROOT = Path("/tmp/unlit-live-q8v3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
WORKTREES = f"{PROJECT}/.claude/worktrees"
NAMES = ("milestone", "A", "B", "a1", "b1")
PLANNED = AGENT_PHASES[: AGENT_PHASES.index("plan") + 1]


def _cards():
    return {name: f"{index:02x}bbbbbb-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _run(cards, n):
    return f"20261130T12000{n}Z-{cards['milestone'][:8]}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _refused(argv, message):
    error = {"type": "NotResumableError", "message": message}
    return {"argv": list(argv), "exit_code": 3, "envelope": {"ok": False, "error": error}, "stdout": None, "stderr": ""}


def _status(run_id, status, stories=()):
    return _ok(["status", run_id, "--repo-dir", PROJECT], {"run": {"status": status}, "stories": list(stories)})


def _launches(a1_phases):
    entries = {"a1": a1_phases, "b1": AGENT_PHASES}
    return {name: [{"phase": phase, "attempt": 1, "cwd": f"{WORKTREES}/{name}"} for phase in phases] for name, phases in entries.items()}


def _relaunched():
    return {"a1": [{"phase": phase, "attempt": 1, "cwd": f"{WORKTREES}/a1"} for phase in AGENT_PHASES]}


def _control(run_id, command):
    data = {"run_id": run_id, "command": command, "effective": command, "already_requested": False}
    return _ok([command, run_id, "--repo-dir", PROJECT], data)


def _finished(cards, run_id, **extra):
    return {"run_id": run_id, "done": True, "completed": [cards["a1"]], "integrated": {"merged": [cards["A"], cards["B"]]}, **extra}


def _runs(*run_ids):
    return [{"run": run_id, "final_status": {"run": "done", "stories": []}} for run_id in run_ids]


def _properties(count):
    return [dict.fromkeys(LANE_PROPERTIES, True) for _ in range(count)]


def _pause():
    cards = _cards()
    run_id = _run(cards, 1)
    parked = {"run_id": run_id, "paused": True, "resume": f"am resume {run_id}", "completed": [cards["b1"]]}
    return {
        "cards": cards,
        "commands": [
            _control(run_id, "pause"),
            _ok(["run", "--milestone", cards["milestone"]], parked),
            _status(run_id, "stopped"),
            _ok(["resume", run_id, "--repo-dir", PROJECT, "--verify", VERIFY], _finished(cards, run_id, resumed=True)),
            _status(run_id, "done"),
        ],
        "runs": _runs(run_id),
        "observed": {
            "order": "lanes",
            "properties": _properties(1),
            "launches_paused": _launches(PLANNED),
            "branches_paused": ["m3/task-a1", "m3/task-b1", "main"],
            "launches": _launches(AGENT_PHASES),
            "branches": ["m3-integrate", "m3/task-a1", "m3/task-b1", "main"],
        },
    }


def _cancel():
    cards = _cards()
    run_id, new_run = _run(cards, 1), _run(cards, 2)
    message = f"run {run_id} was canceled; start new work with `am run --milestone`"
    return {
        "cards": cards,
        "commands": [
            _control(run_id, "cancel"),
            _ok(["run", "--milestone", cards["milestone"]], {"run_id": run_id, "canceled": True, "completed": [cards["b1"]]}),
            _status(run_id, "canceled"),
            _refused(["resume", run_id, "--repo-dir", PROJECT, "--verify", VERIFY], message),
            _status(run_id, "canceled"),
            _ok(["run", "--milestone", cards["milestone"]], _finished(cards, new_run)),
            _status(run_id, "canceled"),
            _status(new_run, "done"),
        ],
        "runs": _runs(run_id, new_run),
        "observed": {
            "order": "lanes",
            "properties": _properties(2),
            "launches_canceled": _launches(PLANNED),
            "branches_canceled": ["m3/task-a1", "m3/task-b1", "main"],
            "launches_refused": _launches(PLANNED),
            "launches_relaunch": _relaunched(),
        },
    }


def _reset():
    cards = _cards()
    run_id, new_run = _run(cards, 1), _run(cards, 2)
    closed = {
        "run_id": run_id,
        "previous_status": "stopped",
        "status": "canceled",
        "already_canceled": False,
        "cards": [
            {"card_id": cards["a1"], "workflow": "task", "open_in": None},
            {"card_id": cards["b1"], "workflow": "task", "open_in": None},
        ],
        "message": f"run {run_id} is canceled; `am resume {run_id}` refuses it, and a relaunch starts its cards from their first phase",
    }
    phases = [{"name": "worktree", "status": "done"}, {"name": "explore", "status": "done"}]
    stories = [{"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "status": "done", "phases": phases}]}]
    return {
        "cards": cards,
        "commands": [
            _control(run_id, "pause"),
            _ok(["run", "--milestone", cards["milestone"]], {"run_id": run_id, "paused": True, "resume": f"am resume {run_id}"}),
            _status(run_id, "stopped"),
            _ok(["reset", run_id, "--repo-dir", PROJECT], closed),
            _refused(
                ["resume", run_id, "--repo-dir", PROJECT, "--verify", VERIFY],
                f"run {run_id} was canceled; start new work with `am run --milestone`",
            ),
            _ok(["run", "--milestone", cards["milestone"]], _finished(cards, new_run)),
            _status(run_id, "canceled"),
            _status(new_run, "done", stories),
        ],
        "runs": _runs(run_id, new_run),
        "observed": {
            "order": "lanes",
            "properties": _properties(2),
            "launches_paused": _launches(PLANNED),
            "launches_refused": _launches(PLANNED),
            "launches_relaunch": _relaunched(),
            "worktree_before": True,
            "worktree_removed": True,
            "branch_kept": True,
            "worktree_after": True,
        },
    }


BUILDERS = {"live_pause_resume": _pause, "live_cancel_relaunch": _cancel, "live_reset_relaunch": _reset}

FAILURES = {
    "live_pause_resume": live_pause_resume_failures,
    "live_cancel_relaunch": live_cancel_relaunch_failures,
    "live_reset_relaunch": live_reset_relaunch_failures,
}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _error(value, index):
    return value["commands"][index]["envelope"]["error"]


def _status_of(value, index):
    return _data(value, index)["run"]


def _drop_plan(*keys):
    def change(value):
        for key in keys:
            value["observed"][key]["a1"].pop()

    return change


def _a1_node(value):
    return _data(value, 7)["stories"][0]["subtasks"][0]


SHARED_ROWS = [
    ("order:", lambda v: v["observed"].pop("order"), "a body not in the lane form fails"),
    ("properties[0]", lambda v: v["observed"]["properties"][0].update(phases_in_order=False), "a property not true fails"),
]
"""Rows every case's check has: `(prefix, change, id)`."""

CASE_ROWS = {
    "live_pause_resume": [
        ("pause:", lambda v: _data(v, 0).update(effective="cancel"), "another effective control fails"),
        ("pause:", lambda v: _data(v, 0).update(already_requested=True), "a pause already requested fails"),
        ("pause:", lambda v: _data(v, 0).update(run_id="20261130T120009Z-0fffffff"), "a pause of another run fails"),
        ("parked:", lambda v: v["commands"][1].update(exit_code=1), "a run that exits 1 fails"),
        ("parked:", lambda v: _data(v, 1).update(paused=False), "a run not paused fails"),
        ("parked:", lambda v: _data(v, 1).update(resume="am resume x"), "another resume hint fails"),
        ("parked:", lambda v: _data(v, 1).update(canceled=True), "a canceled key fails"),
        ("parked:", lambda v: _data(v, 1).update(integrated={}), "an integrated key fails"),
        ("parked:", lambda v: _status_of(v, 2).update(status="started"), "a run not stopped fails"),
        ("parked:", lambda v: v["observed"]["branches_paused"].append("m3-integrate"), "an integration branch while paused fails"),
        ("held plan ran once:", _drop_plan("launches_paused"), "a held plan that never logged fails"),
        ("resumed:", lambda v: v["commands"][3].update(exit_code=1), "a resume that exits 1 fails"),
        ("resumed:", lambda v: _data(v, 3).update(escalated=True), "an escalated resume fails"),
        ("resumed:", lambda v: _data(v, 3)["completed"].clear(), "a1 not completed fails"),
        ("resumed:", lambda v: _data(v, 3)["integrated"]["merged"].pop(), "a story not merged fails"),
        ("resumed:", lambda v: _status_of(v, 4).update(status="stopped"), "a run not done after the resume fails"),
        ("resumed:", lambda v: v["observed"]["branches"].remove("m3-integrate"), "no integration branch fails"),
        ("nothing twice:", lambda v: v["observed"]["launches"]["b1"].append(v["observed"]["launches"]["b1"][0]), "a phase run twice fails"),
        ("nothing twice:", lambda v: v["observed"]["launches"]["a1"].pop(), "a phase never run fails"),
    ],
    "live_cancel_relaunch": [
        ("cancel:", lambda v: _data(v, 0).update(effective="pause"), "another effective control fails"),
        ("cancel:", lambda v: _data(v, 0).update(already_requested=True), "a cancel already requested fails"),
        ("canceled:", lambda v: v["commands"][1].update(exit_code=1), "a run that exits 1 fails"),
        ("canceled:", lambda v: _data(v, 1).update(canceled=False), "a run not canceled fails"),
        ("canceled:", lambda v: _data(v, 1).update(cancelled=True), "the British spelling fails"),
        ("canceled:", lambda v: _data(v, 1).update(resume="am resume x"), "a resume hint fails"),
        ("canceled:", lambda v: _data(v, 1).update(paused=True), "a paused key fails"),
        ("canceled:", lambda v: _data(v, 1).update(escalated=True), "an escalated key fails"),
        ("canceled:", lambda v: _status_of(v, 2).update(status="stopped"), "a run not canceled in status fails"),
        ("canceled:", lambda v: v["observed"]["branches_canceled"].append("m3-integrate"), "an integration branch fails"),
        ("canceled:", _drop_plan("launches_canceled", "launches_refused"), "a held plan that never logged fails"),
        ("refused:", lambda v: v["commands"][3].update(exit_code=1), "a refusal that exits 1 fails"),
        ("refused:", lambda v: _error(v, 3).update(type="StoppedError"), "another error fails"),
        ("refused:", lambda v: _error(v, 3).update(message="no"), "a message without canceled fails"),
        ("refused:", lambda v: v["observed"]["launches_refused"]["a1"].append({"phase": "validate_plan", "attempt": 1, "cwd": "x"}),
         "a launch by the refused resume fails"),
        ("refused:", lambda v: _status_of(v, 4).update(status="stopped"), "a run not canceled after the refusal fails"),
        ("relaunched:", lambda v: v["commands"][5].update(exit_code=1), "a relaunch that exits 1 fails"),
        ("relaunched:", lambda v: _data(v, 5).update(done=False), "a relaunch not done fails"),
        ("relaunched:", lambda v: _data(v, 5).update(escalated=True), "an escalated relaunch fails"),
        ("relaunched:", lambda v: _data(v, 5).update(run_id=v["runs"][0]["run"]), "the canceled run id fails"),
        ("relaunched:", lambda v: _data(v, 5)["completed"].clear(), "a1 not completed fails"),
        ("relaunched:", lambda v: _data(v, 5)["integrated"]["merged"].pop(), "a story not merged fails"),
        ("relaunched:", lambda v: v["observed"]["launches_relaunch"]["a1"].pop(0), "a relaunch that skips explore fails"),
        ("relaunched:", lambda v: _status_of(v, 6).update(status="done"), "a canceled run that changed fails"),
        ("properties[1]", lambda v: v["observed"]["properties"][1].update(phases_in_order=False), "a property of the relaunch fails"),
    ],
    "live_reset_relaunch": [
        ("paused:", lambda v: v["commands"][1].update(exit_code=1), "a run that exits 1 fails"),
        ("paused:", lambda v: _data(v, 1).update(paused=False), "a run not paused fails"),
        ("paused:", lambda v: _status_of(v, 2).update(status="started"), "a run not stopped fails"),
        ("paused:", _drop_plan("launches_paused", "launches_refused"), "a held plan that never logged fails"),
        ("removed:", lambda v: v["observed"].update(worktree_before=False), "no worktree to remove fails"),
        ("removed:", lambda v: v["observed"].update(worktree_removed=False), "a worktree left fails"),
        ("removed:", lambda v: v["observed"].update(branch_kept=False), "a branch gone fails"),
        ("reset:", lambda v: v["commands"][3].update(exit_code=1), "a reset that exits 1 fails"),
        ("reset:", lambda v: _data(v, 3).update(extra=1), "an extra key fails"),
        ("reset:", lambda v: _data(v, 3).update(run_id="20261130T120009Z-0fffffff"), "a reset of another run fails"),
        ("reset:", lambda v: _data(v, 3).update(previous_status="started"), "another previous status fails"),
        ("reset:", lambda v: _data(v, 3).update(status="stopped"), "a run not canceled fails"),
        ("reset:", lambda v: _data(v, 3).update(already_canceled=True), "an already canceled run fails"),
        ("reset:", lambda v: _data(v, 3)["cards"].pop(0), "no row for a1 fails"),
        ("reset:", lambda v: _data(v, 3)["cards"][1].update(open_in="m3/task-b1"), "a card left open fails"),
        ("reset:", lambda v: _data(v, 3).update(message="canceled"), "another message fails"),
        ("refused:", lambda v: v["commands"][4].update(exit_code=1), "a refusal that exits 1 fails"),
        ("refused:", lambda v: _error(v, 4).update(message="run was canceled"), "another message fails"),
        ("refused:", lambda v: v["observed"]["launches_refused"]["a1"].append({"phase": "validate_plan", "attempt": 1, "cwd": "x"}),
         "a launch by the refused resume fails"),
        ("relaunched:", lambda v: v["commands"][5].update(exit_code=1), "a relaunch that exits 1 fails"),
        ("relaunched:", lambda v: _data(v, 5).update(escalated=True), "an escalated relaunch fails"),
        ("relaunched:", lambda v: _data(v, 5).update(run_id=v["runs"][0]["run"]), "the reset run id fails"),
        ("relaunched:", lambda v: _data(v, 5)["integrated"]["merged"].pop(), "a story not merged fails"),
        ("relaunched:", lambda v: _a1_node(v).update(status="escalated"), "a1 not done in the new run fails"),
        ("relaunched:", lambda v: _a1_node(v)["phases"].pop(0), "a first phase other than worktree fails"),
        ("relaunched:", lambda v: v["observed"].update(worktree_after=False), "no worktree on a1's branch fails"),
        ("relaunched:", lambda v: v["observed"]["launches_relaunch"]["a1"].append(v["observed"]["launches_relaunch"]["a1"][0]),
         "explore twice fails"),
        ("relaunched:", lambda v: _status_of(v, 6).update(status="done"), "a reset run that changed fails"),
    ],
}
"""Each case's own rows: `(prefix, change, id)`."""


def _rows():
    for name, rows in CASE_ROWS.items():
        for prefix, change, label in [*SHARED_ROWS, *rows]:
            yield pytest.param(name, change, prefix, id=f"{name}: {label}")


@pytest.mark.parametrize("name, change, start", list(_rows()))
def test_each_case_check_names_each_failure(name, change, start):
    value = BUILDERS[name]()
    change(value)

    failures = FAILURES[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_build_reset_board_draws_b1_after_a1(sandbox):
    cards = build_reset_board(sandbox)

    on_board = {card["id"]: (card["title"], card["parent_id"]) for card in board_state(sandbox)}
    assert cards["b1"] > cards["a1"]
    assert list(cards) == list(NAMES)
    assert on_board[cards["b1"]] == (TWO_STORY_TITLES["b1"], cards["B"])
    assert set(on_board) == set(cards.values())


def test_subtask_node_finds_a_card_in_am_status():
    entry = _ok(["status"], {"stories": [{"card_id": "A", "subtasks": [{"card_id": "a1", "status": "done"}]}]})

    assert subtask_node(entry, "a1") == {"card_id": "a1", "status": "done"}
    assert subtask_node(entry, "b1") == {}


def test_the_cases_are_registered_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == ["live_pause_resume", "live_cancel_relaunch", "live_reset_relaunch"]
    assert list(SCENARIOS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
    assert [name for name in names if recorder.SCENARIOS.get(name) is not SCENARIOS[name]] == []
    assert [name for name in names if recorder.CHECKS.get(name) is not CHECKS[name]] == []
