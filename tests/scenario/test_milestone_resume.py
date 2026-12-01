"""The `resume_*` family without `am`: the check passes a hand-built passing value, raw and masked, and names each
broken part of it."""

from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.drive import board_state
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_resume import (
    CASES,
    CHECKS,
    IMPLEMENT_SUBJECT,
    MERGED_BASE_TITLES,
    base_branch_of,
    build_merged_base_board,
    merges_over_main,
)
from tests.scenario.production_wiring import AGENT_PHASES

ROOT = Path("/tmp/unlit-resume-k2p9")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

NAMES = ("milestone", "A", "B", "C", "D", "a1", "b1", "c1", "d1", "d2", "d3")
SUBTASKS = ("a1", "b1", "c1", "d1", "d2", "d3")


def _cards():
    return {name: f"{index:02x}dddddd-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd, attempt=1):
    return [{"phase": phase, "attempt": attempt, "cwd": cwd} for phase in phases]


def _upto(last):
    return AGENT_PHASES[: AGENT_PHASES.index(last) + 1]


def _commit(sha, parents, subject):
    return {"sha": _sha(sha), "parents": [_sha(parent) for parent in parents], "subject": subject, "body": ""}


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _branch(value, name):
    return f"m3/task-{name}-sub-{value['cards'][name][:8]}"


def _killed_milestone():
    cards = _cards()
    branch = {name: f"m3/task-{name}-sub-{cards[name][:8]}" for name in SUBTASKS}
    tree = {name: f"{WORKTREES}/{name}" for name in SUBTASKS}
    base = f"m3/base-{cards['C'][:8]}"
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "3", "--isolation", "none"]
    lease = {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00", "accepting": True, "live": True}
    held = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": {"lease": lease, "requests": [], "claims": []}})
    killed = {"argv": args, "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    after_kill = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}})
    resume = _ok(
        ["resume", run_id],
        {
            "run_id": run_id, "done": True, "resumed": True, "completed": [cards["d3"], cards["c1"]],
            "took_over": {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00"},
            "bases": [{"story": cards["C"], "branch": base, "blockers": [cards["A"], cards["B"]]}],
            "integrated": {"branch": "m3-integrate", "merged": [cards["D"], cards["A"], cards["B"], cards["C"]], "resolved": []},
        },
    )
    again = {
        "argv": ["resume", run_id], "exit_code": 3, "stdout": None, "stderr": "",
        "envelope": {"ok": False, "error": {"type": "NotResumableError", "message": f"run {run_id} is finished"}},
    }
    upsert = {"branch_prefix": "m3", "base_branch": "main", "config": {"max_concurrent_stories": 3}}
    events = _ok(["events", run_id], {"events": [
        {"event": "run_upsert", "payload": {**upsert, "status": "started"}},
        {"event": "run_upsert", "payload": {**upsert, "status": "done"}},
    ]})
    main_log = [_commit(2, [1], "brd init"), _commit(1, [], "base")]
    log = {
        "main": main_log,
        base: [_commit(20, [11, 12], "merge"), _commit(12, [2], "b1"), _commit(11, [2], "a1"), *main_log],
        branch["d2"]: [_commit(15, [14], "d2"), _commit(14, [2], "d1"), *main_log],
        branch["d3"]: [_commit(17, [16], IMPLEMENT_SUBJECT), _commit(16, [15], "docs: spec and plan"), _commit(15, [14], "d2"),
                       _commit(14, [2], "d1"), *main_log],
    }
    subtask_tips = {branch[name]: _sha(40 + index) for index, name in enumerate(SUBTASKS)}
    branches = {"main": _sha(2), base: _sha(20), "m3-integrate": _sha(30), **subtask_tips}
    between_launches = {
        **{name: _launches(AGENT_PHASES, tree[name]) for name in ("a1", "b1", "d1", "d2")},
        "c1": _launches(_upto("plan"), tree["c1"]),
        "d3": _launches(_upto("implement"), tree["d3"]),
    }
    final_launches = {
        **{name: _launches(AGENT_PHASES, tree[name]) for name in SUBTASKS},
    }
    final_launches["c1"] = final_launches["c1"] + _launches(["plan"], tree["c1"], attempt=2)
    final_launches["d3"] = final_launches["d3"] + _launches(["implement"], tree["d3"], attempt=2)
    return {
        "cards": cards,
        "commands": [held, killed, after_kill, resume, again],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}, "reads": {"events": events}}],
        "listing": _ok(["runs"], {"runs": [{"id": run_id, "status": "done"}]}),
        "board": {"after": [{"id": card, "title": name, "status": "done"} for name, card in cards.items()]},
        "git": {
            "after": {"branches": branches, "log": log, "contains": {branch["c1"]: ["main", base, branch["a1"], branch["b1"]]}},
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {
            "order": "lanes",
            "launches": [final_launches],
            "between": {
                "base": _sha(20),
                "base_merges": 1,
                "branches": sorted(set(branches) - {"m3-integrate"}),
                "launches": between_launches,
            },
            "worktrees": {"c1": "", "d3": ""},
            "remotes": [],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_resume_killed_milestone_check_passes_a_passing_value(masked):
    value = _killed_milestone()

    assert CHECKS["resume_killed_milestone"](mask(value, ROOT) if masked else value) == []


def _second_implement(value):
    log = value["git"]["after"]["log"][_branch(value, "d3")]
    log.insert(0, {"sha": f"{99:040x}", "parents": [log[0]["sha"]], "subject": IMPLEMENT_SUBJECT, "body": ""})


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param(lambda v: _data(v, 0)["run"].update(status="done"), "held:", id="a held run that is not started fails"),
        pytest.param(lambda v: v["commands"][1].update(exit_code=0), "kill:", id="an am that was not killed fails"),
        pytest.param(lambda v: _data(v, 2)["run"].update(status="done"), "after the kill:", id="a killed run recorded done fails"),
        pytest.param(lambda v: v["observed"]["between"]["branches"].append("m3-integrate"), "between:",
                     id="an integration branch after the kill fails"),
        pytest.param(lambda v: v["observed"]["between"].update(base_merges=2), "between:", id="a base merged twice before the kill fails"),
        pytest.param(lambda v: v["observed"]["between"]["launches"]["c1"].append({"phase": "validate_plan", "attempt": 1, "cwd": "x"}),
                     "between launches:", id="c1 past plan at the kill fails"),
        pytest.param(lambda v: _data(v, 3).update(resumed=False), "resume:", id="a resume that does not say resumed fails"),
        pytest.param(lambda v: _data(v, 3)["took_over"].update(pid=99), "took over:", id="a takeover of another pid fails"),
        pytest.param(lambda v: _data(v, 3).update(completed=[v["cards"]["c1"]]), "completed:", id="a resume that completes only c1 fails"),
        pytest.param(lambda v: _data(v, 3)["bases"][0].update(blockers=[v["cards"]["B"], v["cards"]["A"]]), "bases:",
                     id="a base merged from the blockers in another order fails"),
        pytest.param(lambda v: _data(v, 3)["integrated"]["merged"].remove(v["cards"]["D"]), "integrated:",
                     id="an integration without story D fails"),
        pytest.param(lambda v: v["observed"]["launches"][0]["a1"].append({"phase": "explore", "attempt": 2, "cwd": "x"}), "launches:",
                     id="a finished phase dispatched again fails"),
        pytest.param(lambda v: v["git"]["after"]["branches"].update({base_branch_of(v["cards"]): f"{98:040x}"}), "base:",
                     id="a base moved by the resume fails"),
        pytest.param(lambda v: v["git"]["after"]["contains"][_branch(v, "c1")].remove(base_branch_of(v["cards"])), "contains:",
                     id="c1 not rooted on the base fails"),
        pytest.param(_second_implement, "d3:", id="a second implement commit on d3 fails"),
        pytest.param(lambda v: v["observed"]["worktrees"].update(c1="?? x\n"), "worktrees:", id="a dirty resumed worktree fails"),
        pytest.param(lambda v: v["board"]["after"][3].update(status="todo"), "board:", id="a card not done fails"),
        pytest.param(lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]), "git: main moved", id="a moved main fails"),
        pytest.param(lambda v: v["observed"].update(remotes=["origin"]), "remotes:", id="a remote fails"),
        pytest.param(lambda v: v["commands"][4]["envelope"]["error"].update(type="CliError"), "again:",
                     id="a second resume refused otherwise fails"),
        pytest.param(lambda v: v["listing"]["envelope"]["data"]["runs"].append({"id": "x", "status": "done"}), "listing:",
                     id="a second run listed fails"),
        pytest.param(lambda v: v["runs"][0]["reads"]["events"]["envelope"]["data"]["events"][-1]["payload"]["config"]
                     .update(max_concurrent_stories=2), "run_upsert:", id="a run recorded with another concurrency fails"),
        pytest.param(lambda v: v["observed"]["properties"][0].update(subtasks_in_order=False), "properties[0]",
                     id="a property false fails"),
    ],
)
def test_resume_killed_milestone_check_names_each_failure(change, start):
    value = _killed_milestone()
    change(value)

    failures = CHECKS["resume_killed_milestone"](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_merges_over_main_counts_merge_commits_the_branch_adds():
    state = _killed_milestone()["git"]["after"]

    assert merges_over_main(state, base_branch_of(_cards())) == 1
    assert merges_over_main(state, "main") == 0
    assert merges_over_main(state, "m3/missing") is None


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == ["resume_killed_milestone"]
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []


@pytest.mark.parametrize("draw", range(4))
def test_the_merged_base_board_puts_a_before_b_in_c_s_blockers(sandbox, draw):
    """`brd` lists `blocked_by` by card id and ids are random; the board redraws B until C's blockers read [A, B]."""
    cards = build_merged_base_board(sandbox)

    board = {card["id"]: card for card in board_state(sandbox)}

    assert cards["A"] < cards["B"]
    assert board[cards["C"]]["blocked_by"] == [cards["A"], cards["B"]]
    assert sorted(card["title"] for card in board.values()) == sorted(MERGED_BASE_TITLES.values())
