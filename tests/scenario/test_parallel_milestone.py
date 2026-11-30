"""The `parallel_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the case properties on hand-built status and events."""

import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import planned_branch
from tests.scenario.parallel_milestone import (
    CASES,
    CHECKS,
    PARALLEL_SLUGS,
    PARALLEL_TITLES,
    TWO_LANE_PROPERTIES,
    a_before_b,
    implement_overlap,
    phase_lines_interleave,
)
from tests.scenario.production_wiring import AGENT_PHASES

ROOT = Path("/tmp/unlit-parallel-w7r4")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "b2", "c1")
SUBTASKS = ("a1", "a2", "b1", "b2", "c1")


def _cards():
    return {name: f"{index:02x}eeeeee-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd):
    return [{"phase": phase, "attempt": 1, "cwd": cwd} for phase in phases]


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _branch(value, name):
    return planned_branch(value["cards"], PARALLEL_SLUGS, name)


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    after["contains"] = {
        new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()
    }
    for tree in after["worktrees"]:
        if tree["branch"] == old:
            tree["branch"] = new


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied table."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _git(cards, integrate=True):
    branch = {name: planned_branch(cards, PARALLEL_SLUGS, name) for name in SUBTASKS}
    branches = {"main": _sha(1), **{branch[name]: _sha(index) for index, name in enumerate(SUBTASKS, start=2)}}
    contains = {
        branch["a1"]: ["main"],
        branch["a2"]: ["main", branch["a1"]],
        branch["b1"]: ["main"],
        branch["b2"]: ["main", branch["b1"]],
        branch["c1"]: ["main", branch["a1"], branch["a2"]],
    }
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}]
    if integrate:
        branches["m3-integrate"] = _sha(9)
        contains["m3-integrate"] = ["main", *branch.values()]
        worktrees.append({"path": f"{WORKTREES}/m3-integrate", "head": _sha(9), "branch": "m3-integrate"})
    return {
        "after": {"branches": branches, "contains": contains, "worktrees": worktrees},
        "changes": {"created": [], "deleted": [], "moved": {}},
    }


def _board(cards):
    return {"after": [{"id": card, "title": name, "status": "done"} for name, card in cards.items()]}


def _levels(cards):
    return [{"stories": [cards["A"], cards["B"]]}, {"stories": [cards["C"]]}]


def _two_lanes():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    integrated = {
        "branch": "m3-integrate",
        "worktree": f"{WORKTREES}/m3-integrate",
        "merged": [cards["A"], cards["B"], cards["C"]],
        "resolved": [],
    }
    data = {
        "run_id": run_id,
        "done": True,
        "levels": _levels(cards),
        "completed": [cards[name] for name in SUBTASKS],
        "integrated": integrated,
    }
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"], "--max-concurrent", "2"], data)],
        "runs": [{"run": run_id}],
        "board": _board(cards),
        "git": _git(cards),
        "observed": {
            "order": "lanes",
            "launches": [{name: _launches(AGENT_PHASES, f"{WORKTREES}/{name}") for name in SUBTASKS}],
            "rendezvous": 5,
            "properties": [dict.fromkeys((*LANE_PROPERTIES, *TWO_LANE_PROPERTIES), True)],
        },
    }


def _one_lane():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"], "--max-concurrent", "1"], {"run_id": run_id, "done": True})],
        "runs": [{"run": run_id}],
        "observed": {"launches": [{}], "rendezvous": 5, "properties": [dict.fromkeys((*LANE_PROPERTIES, "a_before_b"), True)]},
    }


def _relaunch():
    cards = _cards()
    run_ids = [f"20261130T12000{index}Z-{cards['milestone'][:8]}" for index in (1, 2)]
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "2"]
    escalated = _ok(
        ["status", run_ids[0]], {"stories": [{"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "status": "escalated"}]}]}
    )
    stopped = {
        "run_id": run_ids[0],
        "escalated": True,
        "story": cards["A"],
        "subtask": cards["a1"],
        "failed_phase": "review",
        "stopped": [{"story": cards["B"], "subtask": cards["b2"], "before_phase": "mark_in_progress"}],
    }
    integrated = {"branch": "m3-integrate", "merged": [cards["A"], cards["B"], cards["C"]], "resolved": []}
    done = {
        "run_id": run_ids[1],
        "done": True,
        "levels": _levels(cards),
        "integrated": integrated,
        "completed": [cards[name] for name in ("a1", "a2", "b2", "c1")],
    }
    tree = {name: f"{WORKTREES}/{name}" for name in SUBTASKS}
    return {
        "cards": cards,
        "commands": [escalated, _ok(args, stopped, exit_code=1), _ok(args, done)],
        "runs": [{"run": run_id} for run_id in run_ids],
        "board": _board(cards),
        "git": _git(cards, integrate=False),
        "observed": {
            "order": "lanes",
            "launches": [
                {
                    "a1": _launches(AGENT_PHASES, tree["a1"]),
                    "b1": _launches(AGENT_PHASES, tree["b1"]),
                    "b2": _launches(["explore"], tree["b2"]),
                },
                {
                    "a1": _launches(AGENT_PHASES, tree["a1"]),
                    "a2": _launches(AGENT_PHASES, tree["a2"]),
                    "b2": _launches(AGENT_PHASES[1:], tree["b2"]),
                    "c1": _launches(AGENT_PHASES, tree["c1"]),
                },
            ],
            "rendezvous": 2,
            "done_first": [cards["b1"]],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True), dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


PASSING = {
    "parallel_two_lanes": _two_lanes,
    "parallel_one_lane": _one_lane,
    "parallel_relaunch_after_escalation": _relaunch,
}
"""Each case's hand-built passing value, by name."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


def _parks_after_b2(value):
    """b1 and b2 both done before the escalation, with the relaunch's report and launches agreeing: only done_first breaks."""
    cards = value["cards"]
    value["observed"]["done_first"] = [cards["b1"], cards["b2"]]
    _data(value, 2)["completed"] = [cards["a1"], cards["a2"], cards["c1"]]
    value["observed"]["launches"][1].pop("b2")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("parallel_two_lanes", lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0).update(escalated=True), "run:", id="an escalated run fails"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0)["levels"].insert(0, {"stories": []}), "levels:", id="a level more fails"),
        pytest.param(
            "parallel_two_lanes", lambda v: _data(v, 0)["completed"].reverse(), "completed:", id="subtasks completed out of order fail"
        ),
        pytest.param(
            "parallel_two_lanes",
            lambda v: _data(v, 0)["integrated"].update(worktree="/elsewhere"),
            "integrated:",
            id="an integration in another worktree fails",
        ),
        pytest.param(
            "parallel_two_lanes",
            lambda v: v["git"]["after"]["contains"]["m3-integrate"].remove(_branch(v, "c1")),
            "git:",
            id="c1 not integrated fails",
        ),
        pytest.param(
            "parallel_two_lanes", lambda v: v["observed"].update(rendezvous=4), "rendezvous:", id="a subtask that skipped implement fails"
        ),
        pytest.param("parallel_two_lanes", lambda v: v["board"]["after"][4].update(status="todo"), "board:", id="a card not done fails"),
        pytest.param(
            "parallel_two_lanes",
            lambda v: v["git"]["after"]["contains"][_branch(v, "b1")].append(_branch(v, "a1")),
            "git:",
            id="b1 rooted on a1 fails",
        ),
        pytest.param(
            "parallel_two_lanes", lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]), "git: main moved", id="a moved main fails"
        ),
        pytest.param(
            "parallel_two_lanes",
            lambda v: v["observed"]["properties"][0].update(implement_overlap=False),
            "properties[0]",
            id="lanes that never overlapped in implement fail",
        ),
        pytest.param(
            "parallel_two_lanes",
            lambda v: v["observed"]["properties"][0].pop("no_journal_file"),
            "properties[0]",
            id="a missing case property fails",
        ),
        pytest.param("parallel_one_lane", lambda v: _data(v, 0).update(done=False), "run:", id="a one-lane run not done fails"),
        pytest.param("parallel_one_lane", lambda v: v["observed"].update(rendezvous=1), "rendezvous:", id="a missing marker fails"),
        pytest.param(
            "parallel_one_lane",
            lambda v: v["observed"]["properties"][0].update(a_before_b=False),
            "properties[0]",
            id="story B started before story A ended fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["observed"].pop("order"),
            "order:",
            id="a relaunch body not in the lane form fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: _data(v, 0)["stories"][0]["subtasks"][0].update(status="running"),
            "escalated:",
            id="a recorded status without a1 escalated fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["commands"][1].update(exit_code=0),
            "first:",
            id="a first run that does not exit 1 fails",
        ),
        pytest.param("parallel_relaunch_after_escalation", _parks_after_b2, "done first:", id="lane B parked at another boundary fails"),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: _data(v, 1)["stopped"][0].update(before_phase="plan"),
            "stopped:",
            id="b2 parked before another phase fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: _rename_branch(v, _branch(v, "a1"), "m3/task-other-" + _branch(v, "a1")[-8:]),
            "branch:",
            id="an a1 branch the marker did not name fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation", lambda v: _data(v, 2).update(done=False), "second:", id="a relaunch not done fails"
        ),
        pytest.param(
            "parallel_relaunch_after_escalation", lambda v: _data(v, 2)["levels"].pop(), "levels:", id="a relaunch without level C fails"
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: _data(v, 2)["completed"].append(v["cards"]["b1"]),
            "completed:",
            id="a relaunch that completes b1 again fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: _data(v, 2)["integrated"].update(resolved=["x"]),
            "integrated:",
            id="a relaunch that resolved a conflict fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["observed"]["launches"][1].update(b1=[]),
            "run 2 launches:",
            id="a launch of a done subtask in the relaunch fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["board"]["after"][1].update(status="todo"),
            "board:",
            id="a story not done fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["git"]["after"]["contains"][_branch(v, "c1")].remove(_branch(v, "a2")),
            "git:",
            id="c1 not rooted on a2 fails",
        ),
        pytest.param(
            "parallel_relaunch_after_escalation",
            lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
            "properties[0]",
            id="a property false fails",
        ),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def _t(second):
    return f"2026-11-30 12:00:{second:02d}.000000+00:00"


def _status(a1_implement, b1_implement, a_spans=((0, 4),), b_spans=((5, 9),)):
    def phases(spans, implement):
        found = [{"name": "explore", "started_at": _t(start), "ended_at": _t(end)} for start, end in spans]
        return found + [{"name": "implement", "started_at": _t(implement[0]), "ended_at": _t(implement[1])}]

    return {
        "stories": [
            {"card_id": "A", "subtasks": [{"card_id": "a1", "phases": phases(a_spans, a1_implement)}]},
            {"card_id": "B", "subtasks": [{"card_id": "b1", "phases": phases(b_spans, b1_implement)}]},
        ]
    }


@pytest.mark.parametrize(
    "a1_implement, b1_implement, overlap",
    [
        pytest.param((2, 5), (4, 7), True, id="intervals that intersect overlap"),
        pytest.param((2, 5), (5, 7), True, id="intervals that touch overlap"),
        pytest.param((2, 3), (4, 7), False, id="intervals one after the other do not overlap"),
    ],
)
def test_implement_overlap(a1_implement, b1_implement, overlap):
    assert implement_overlap(_status(a1_implement, b1_implement), "a1", "b1") is overlap


def test_implement_overlap_needs_both_intervals():
    status = _status((2, 5), (4, 7))
    status["stories"][1]["subtasks"][0]["phases"][-1]["ended_at"] = None

    assert implement_overlap(status, "a1", "b1") is False


@pytest.mark.parametrize(
    "stories, interleave",
    [
        pytest.param(["A", "B", "A", "B"], True, id="B's first phase line before A's last interleaves"),
        pytest.param(["A", "A", "B", "B"], False, id="every A line before every B line does not"),
        pytest.param(["A", "A"], False, id="no B line does not"),
    ],
)
def test_phase_lines_interleave(stories, interleave):
    events = {
        "events": [{"seq": index + 1, "event": "phase_upsert", "story": story} for index, story in enumerate(stories)]
        + [{"seq": 99, "event": "story_upsert", "story": "B"}]
    }

    assert phase_lines_interleave(events, "A", "B") is interleave


@pytest.mark.parametrize(
    "a_spans, b_spans, before",
    [
        pytest.param(((0, 4),), ((5, 9),), True, id="A ending before B starts is before"),
        pytest.param(((0, 4),), ((4, 9),), True, id="A ending as B starts is before"),
        pytest.param(((0, 6),), ((5, 9),), False, id="A ending after B starts is not"),
    ],
)
def test_a_before_b(a_spans, b_spans, before):
    assert a_before_b(_status((1, 2), (6, 7), a_spans, b_spans), "A", "B") is before


def test_the_slugs_name_the_branches():
    assert {name: _slug(PARALLEL_TITLES[name]) for name in PARALLEL_SLUGS} == PARALLEL_SLUGS


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
