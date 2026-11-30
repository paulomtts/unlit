"""The `milestone_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it."""

import copy
import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import CASES, CHECKS, MILESTONE_SLUGS, TWO_STORY_SLUGS, TWO_STORY_TITLES, planned_branch
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.story_run import TITLES

ROOT = Path("/tmp/unlit-milestone-q8z3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

MILESTONE_NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
TWO_STORY_NAMES = ("milestone", "A", "B", "a1", "b1")


def _cards(names):
    return {name: f"{index:02x}cccccc-0000-4000-8000-{index:012x}" for index, name in enumerate(names, start=1)}


def _sha(index):
    return f"{index:040x}"


def _run_id(index, cards):
    return f"20261130T12000{index}Z-{cards['milestone'][:8]}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd, attempt=1):
    return [{"phase": phase, "attempt": attempt, "cwd": cwd} for phase in phases]


def _board(cards, status, overrides=None):
    return [
        {"id": card, "title": name, "status": (overrides or {}).get(name, status), "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _set_status(value, name, status):
    next(card for card in value["board"]["after"] if card["id"] == value["cards"][name]).update(status=status)


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    if "contains" in after:
        after["contains"] = {
            new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()
        }
    for tree in after.get("worktrees", []):
        if tree["branch"] == old:
            tree["branch"] = new


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied tables."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _review_fail_relaunch():
    cards = _cards(MILESTONE_NAMES)
    branch = {name: planned_branch(cards, MILESTONE_SLUGS, name) for name in ("a1", "a2", "b1", "c1")}
    tree = {name: f"{WORKTREES}/{name}" for name in branch}
    run_ids = [_run_id(index, cards) for index in (1, 2, 3)]
    args = ["run", "--milestone", cards["milestone"]]
    merged = [cards["A"], cards["B"], cards["C"]]
    integrated = {"branch": "m3-integrate", "worktree": f"{WORKTREES}/integrate", "merged": merged, "resolved": []}
    stopped = {
        "run_id": run_ids[0], "escalated": True, "story": cards["B"], "subtask": cards["b1"], "failed_phase": "review",
        "detail": "review_blockers_gate: ?? fake-claude: the review-fail marker names this branch",
    }
    done = {"run_id": run_ids[1], "done": True, "completed": [cards["b1"], cards["c1"]], "integrated": integrated}
    idle = {"run_id": run_ids[2], "done": True, "completed": [], "integrated": copy.deepcopy(integrated)}
    final_one = {
        "run": "escalated",
        "stories": [
            {"card_id": cards["B"], "status": "escalated", "subtasks": [{"card_id": cards["b1"], "status": "escalated", "phases": []}]},
            {"card_id": cards["C"], "status": "pending", "subtasks": [{"card_id": cards["c1"], "status": "pending", "phases": []}]},
        ],
    }
    branches = {"main": _sha(1), **{branch[name]: _sha(index) for index, name in enumerate(branch, start=2)}, "m3-integrate": _sha(9)}
    contains = {
        branch["a2"]: ["main", branch["a1"]],
        branch["b1"]: ["main", branch["a1"], branch["a2"]],
        branch["c1"]: ["main", branch["a1"], branch["a2"], branch["b1"]],
    }
    return {
        "cards": cards,
        "commands": [_ok(args, stopped, exit_code=1), _ok(args, done), _ok(args, idle)],
        "runs": [
            {"run": run_id, "final_status": final_one if index == 0 else {"run": "done", "stories": []}}
            for index, run_id in enumerate(run_ids)
        ],
        "board": {"before": _board(cards, "todo", {"C": "blocked", "c1": "blocked"}), "after": _board(cards, "done")},
        "git": {"after": {"branches": branches, "contains": contains}, "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {
            "launches": [
                {name: _launches(AGENT_PHASES, tree[name]) for name in ("a1", "a2", "b1")},
                {name: _launches(AGENT_PHASES, tree[name]) for name in ("b1", "c1")},
                {},
            ],
            "between": {"branches": sorted(["main", branch["a1"], branch["a2"], branch["b1"]]), "b1_status": "", "c1": "blocked"},
        },
    }


def _card_killed_in_plan():
    cards = _cards(MILESTONE_NAMES)
    run_id = _run_id(1, cards)
    tree = f"{WORKTREES}/a1"
    lease = {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00", "accepting": True, "live": True}
    held = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": {"lease": lease, "requests": [], "claims": []}})
    killed = {"argv": ["run", "--card", cards["a1"]], "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    dead = {**lease, "live": False}
    control = {"lease": dead, "requests": [], "claims": []}
    after_kill = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": control})
    resume = _ok(
        ["resume", run_id],
        {
            "run_id": run_id, "status": "done", "resumed_from": "plan", "discarded_attempts": [{"phase": "plan", "n": 1}],
            "took_over": {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00"},
        },
    )
    before_kill = _launches(["explore", "spec", "validate_spec", "plan"], tree)
    final = before_kill + _launches(["plan"], tree, attempt=2) + _launches(["validate_plan", "implement", "review"], tree)
    return {
        "cards": cards,
        "commands": [held, killed, after_kill, resume],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}}],
        "board": {"before": _board(cards, "todo"), "after": _board(cards, "todo", {"a1": "done"})},
        "git": {"after": {"branches": {"main": _sha(1)}, "contains": {}}, "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": [{"a1": final}], "between": {"launches": {"a1": before_kill}}},
    }


def _parked_continues():
    cards = _cards(TWO_STORY_NAMES)
    branch = {name: planned_branch(cards, TWO_STORY_SLUGS, name) for name in ("a1", "b1")}
    tree = {name: f"{WORKTREES}/{name}" for name in branch}
    run_ids = [_run_id(index, cards) for index in (1, 2)]
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "2"]
    escalated = _ok(
        ["status", run_ids[0]],
        {"stories": [
            {"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "status": "escalated"}]},
            {"card_id": cards["B"], "subtasks": [{"card_id": cards["b1"], "status": "running"}]},
        ]},
    )
    stopped = {
        "run_id": run_ids[0], "escalated": True, "story": cards["A"], "subtask": cards["a1"], "failed_phase": "review",
        "stopped": [{"story": cards["B"], "subtask": cards["b1"], "before_phase": "validate_plan"}],
    }
    done = {"run_id": run_ids[1], "done": True, "completed": [cards["a1"], cards["b1"]]}
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}] + [
        {"path": tree[name], "head": _sha(index), "branch": branch[name]} for index, name in enumerate(("a1", "b1"), start=2)
    ]
    return {
        "cards": cards,
        "commands": [escalated, _ok(args, stopped, exit_code=1), _ok(args, done)],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}} for run_id in run_ids],
        "board": {"before": _board(cards, "todo"), "after": _board(cards, "done")},
        "git": {
            "after": {"branches": {"main": _sha(1), branch["a1"]: _sha(2), branch["b1"]: _sha(3)}, "contains": {}, "worktrees": worktrees},
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {
            "order": "lanes",
            "launches": [
                {"a1": _launches(AGENT_PHASES, tree["a1"]), "b1": _launches(["explore", "spec", "validate_spec", "plan"], tree["b1"])},
                {"a1": _launches(AGENT_PHASES, tree["a1"]), "b1": _launches(["validate_plan", "implement", "review"], tree["b1"])},
            ],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True), dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


PASSING = {
    "milestone_review_fail_relaunch": _review_fail_relaunch,
    "milestone_card_killed_in_plan": _card_killed_in_plan,
    "milestone_parked_continues": _parked_continues,
}
"""Each case's hand-built passing value, by name."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


def _b1_branch(value):
    return planned_branch(value["cards"], MILESTONE_SLUGS, "b1")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("milestone_review_fail_relaunch", lambda v: v["commands"][0].update(exit_code=0), "first: exit",
                     id="a first run that does not exit 1 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 0).update(detail="review_blockers_gate"), "first: detail",
                     id="an escalation that does not name the marker fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 0).update(integrated={}), "first: detail",
                     id="an escalation that integrated fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"]["branches"].append("m3-integrate"),
                     "between: branches", id="an integration branch after the stop fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"].update(b1_status="?? x\n"), "between: b1",
                     id="b1's worktree dirtied by the marker fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _rename_branch(v, _b1_branch(v), "m3/task-other-" + _b1_branch(v)[-8:]),
                     "branch:", id="a b1 branch the marker did not name fails"),
        pytest.param("milestone_review_fail_relaunch",
                     lambda v: v["runs"][0]["final_status"]["stories"][1]["subtasks"][0].update(status="done"), "run 1 status",
                     id="c1 not pending after the stop fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][0].update(c1=[]), "run 1 launches",
                     id="a c1 launch in the stopped run fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"].update(c1="todo"), "c1:",
                     id="c1's board status moved by the stopped run fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 1).update(done=False), "second: exit",
                     id="a relaunch not done fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 1).update(completed=[v["cards"]["b1"]]), "second: completed",
                     id="a relaunch that completes only b1 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][1].update(a1=[]), "run 2 launches",
                     id="an a1 launch in the relaunch fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _set_status(v, "C", "todo"), "board:", id="a card not done fails"),
        pytest.param("milestone_review_fail_relaunch",
                     lambda v: v["git"]["after"]["contains"][_b1_branch(v)].remove(planned_branch(v["cards"], MILESTONE_SLUGS, "a2")),
                     "git:", id="b1 not rooted on a2 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 2).update(completed=[v["cards"]["c1"]]), "third:",
                     id="a third launch that completes something fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][2].update(b1=[]), "run 3 launches",
                     id="a launch in the third run fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 0)["run"].update(status="done"), "held:",
                     id="a held run that is not started fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: v["commands"][1].update(exit_code=0), "kill:",
                     id="an am that was not killed fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 2)["run"].update(status="stopped"), "after the kill:",
                     id="a killed run not left started fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: v["observed"]["between"]["launches"]["a1"].append({"phase": "explore", "attempt": 2, "cwd": "x"}),
                     "between:", id="a second explore before the resume fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 3).update(resumed_from="explore"), "resume:",
                     id="a resume from another phase fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 3)["took_over"].update(pid=99), "took over:",
                     id="a takeover of another pid fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: v["observed"]["launches"][0]["a1"].append({"phase": "spec", "attempt": 2, "cwd": "x"}), "launches:",
                     id="a spec dispatched again fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: [entry.update(attempt=3 - entry["attempt"]) for entry in v["observed"]["launches"][0]["a1"]
                                if entry["phase"] == "plan"], "plan attempts:", id="plan attempts out of order fail"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _set_status(v, "a1", "todo"), "board:", id="a1 not done fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 0)["stories"][0]["subtasks"][0].update(status="running"),
                     "escalated:", id="a recorded status without a1 escalated fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 1).update(failed_phase="implement"), "first: exit",
                     id="an escalation at another phase fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 1)["stopped"][0].update(before_phase="spec"), "stopped:",
                     id="b1 parked at another boundary fails"),
        pytest.param("milestone_parked_continues",
                     lambda v: _rename_branch(v, planned_branch(v["cards"], TWO_STORY_SLUGS, "a1"),
                                              "m3/task-other-" + planned_branch(v["cards"], TWO_STORY_SLUGS, "a1")[-8:]),
                     "branch:", id="an a1 branch the marker did not name fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["launches"][0]["b1"][0].update(cwd="/elsewhere"),
                     "run 1 launches", id="a b1 launch outside b1's worktree fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 2).update(completed=[v["cards"]["b1"]]), "second: exit",
                     id="a relaunch that completes only b1 fails"),
        pytest.param("milestone_parked_continues",
                     lambda v: v["observed"]["launches"][1].update(
                         b1=_launches(AGENT_PHASES, v["observed"]["launches"][1]["b1"][0]["cwd"])
                     ),
                     "run 2 launches: b1", id="b1 driven again from explore fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["launches"][1].update(a1=v["observed"]["launches"][1]["a1"][1:]),
                     "run 2 launches: a1", id="a1 not started fresh at explore fails"),
        pytest.param("milestone_parked_continues", lambda v: _set_status(v, "B", "todo"), "board:", id="story B not done fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["properties"][1].update(phases_in_order=False),
                     "properties[1]", id="a property false fails"),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_slugs_name_the_branches():
    assert {name: _slug(TITLES[name]) for name in MILESTONE_SLUGS} == MILESTONE_SLUGS
    assert {name: _slug(TWO_STORY_TITLES[name]) for name in TWO_STORY_SLUGS} == TWO_STORY_SLUGS


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
