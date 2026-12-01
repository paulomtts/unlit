"""The `multi_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken clause of it; the argv helpers, the process-group probe on real children, and the readers of a command entry."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario.drive import VERIFY, RecordingError
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.multi_process import (
    CASES,
    CHECKS,
    SCENARIOS,
    SOME_CARD,
    SOME_VERIFY,
    card_args,
    error_message,
    in_group,
    lease_pid,
    listed_ids,
    multi_claimed_card_refused_failures,
    multi_milestone_args,
    multi_prefix_in_use_refused_failures,
    multi_repo_dir_refused_failures,
    multi_resume_takes_over_failures,
    multi_two_prefixes_failures,
    resume_args,
    two_run_ids,
)
from tests.scenario.story_run import branch_of

ROOT = Path("/tmp/unlit-multi-k4p7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

PROJECT = f"{ROOT}/sandbox/project"
WORKTREES = f"{PROJECT}/.claude/worktrees"
MISSING = f"{PROJECT}/no-such-repo"

RUN_ONE = "20261130T120001Z-0a0a0a0a"
RUN_TWO = "20261130T120002Z-0b0b0b0b"

MILESTONE_NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
TWO_NAMES = ("first", "A", "B", "second", "C", "D", "a1", "b1", "c1", "d1")

HOLDER = "(pid 4242 on host-1, heartbeat 1.5s ago)"
LIVE = "in pid 4242 on host-1 (heartbeat 1.5s ago)"

FAILURES = {
    "multi_repo_dir_refused": multi_repo_dir_refused_failures,
    "multi_claimed_card_refused": multi_claimed_card_refused_failures,
    "multi_two_prefixes": multi_two_prefixes_failures,
    "multi_prefix_in_use_refused": multi_prefix_in_use_refused_failures,
    "multi_resume_takes_over": multi_resume_takes_over_failures,
}


def _cards(names):
    return {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(names, start=1)}


def _sha(index):
    return f"{index:040x}"


def _entry(argv, exit_code, envelope):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": envelope, "stdout": None, "stderr": ""}


def _ok(argv, data):
    return _entry(argv, 0, {"ok": True, "data": data})


def _refused(argv, error_type, message):
    return _entry(argv, 3, {"ok": False, "error": {"type": error_type, "message": message}})


def _data(entry):
    return entry["envelope"]["data"]


def _error(value, index):
    return value["commands"][index]["envelope"]["error"]


def _branch(prefix, name, card):
    return f"{prefix}/task-{name}-subtask-{card[:8]}"


def _board(cards, open_names=()):
    return [
        {"id": card, "title": name, "status": "todo" if name in open_names else "done", "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _git(branches, contains):
    after = {"branches": branches, "contains": contains, "worktrees": [{"path": PROJECT, "head": _sha(1), "branch": "main"}]}
    created = sorted(set(branches) - {"main"})
    return {"before": {"branches": {"main": _sha(1)}}, "after": after, "changes": {"created": created, "deleted": [], "moved": {}}}


def _listing(*run_ids):
    return _ok(["runs", "--repo-dir", PROJECT], {"runs": [{"id": run_id, "lease": None} for run_id in run_ids]})


def _status(run_id, status, claims, lease):
    control = {"lease": lease, "requests": [], "claims": claims}
    return _ok(["status", run_id, "--repo-dir", PROJECT], {"run": {"status": status}, "control": control})


def _lease():
    return {"live": True, "pid": 4242, "host": "host-1"}


def _milestone_argv(milestone, prefix):
    return [
        "run", "--milestone", milestone, "--repo-dir", PROJECT, "--base-branch", "main", "--branch-prefix", prefix,
        "--verify", VERIFY, "--max-concurrent", "1", "--isolation", "none",
    ]


def _run_section(run_id):
    status = {"run": {"status": "done"}, "stories": []}
    read = _ok(["status", run_id, "--repo-dir", PROJECT], status)
    return {
        "run": run_id,
        "events": [],
        "final_status": {"run": "done", "stories": []},
        "reads": {"status": read, "events": _ok(["events", run_id], {"events": []}), "logs": []},
    }


def _moved_main(value):
    value["git"]["changes"]["moved"]["main"] = [_sha(1), _sha(9)]


def _repo_dir():
    cards = {"milestone": _cards(("milestone",))["milestone"]}
    run_argv = ["run", "--card", SOME_CARD, "--repo-dir", MISSING, "--branch-prefix", "m1", "--verify", SOME_VERIFY, "--isolation", "none"]
    board = _board(cards, open_names=("milestone",))
    return {
        "cards": cards,
        "commands": [
            _refused(["runs", "--repo-dir", MISSING], "RepoDirError", f"{MISSING} does not exist"),
            _refused(run_argv, "RepoDirError", f"{MISSING} does not exist"),
        ],
        "streams": [],
        "runs": [],
        "listing": _listing(),
        "board": {"before": board, "after": board, "changes": []},
        "git": {"changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {},
    }


def _claimed():
    cards = _cards(MILESTONE_NAMES)
    a1, a2 = cards["a1"], cards["a2"]
    named = {name: _branch("m10", name, cards[name]) for name in ("a1", "a2", "b1", "c1")}
    branches = {"main": _sha(1), "m10-integrate": _sha(2), **{branch: _sha(3 + index) for index, branch in enumerate(named.values())}}
    finished = {"run_id": RUN_ONE, "done": True, "integrated": {"branch": "m10-integrate", "merged": [cards["A"], cards["B"], cards["C"]]}}
    card_argv = ["run", "--card", a2, "--repo-dir", PROJECT, "--base-branch", "main", "--branch-prefix", "m10", "--verify", VERIFY]
    commands = [
        _ok(_milestone_argv(cards["milestone"], "m10"), finished),
        _refused(card_argv, "ClaimedError", f"card {a2} is being driven by run {RUN_ONE} {HOLDER}; wait for it, or `am pause {RUN_ONE}`"),
        _refused(
            ["resume", RUN_ONE, "--repo-dir", PROJECT, "--verify", VERIFY],
            "RunIsLiveError",
            f"run {RUN_ONE} is still running {LIVE}; wait for it to exit, or `am status {RUN_ONE}`",
        ),
        _status(RUN_ONE, "started", [f"card:{a1}", f"card:{a2}"], _lease()),
        _status(RUN_ONE, "done", [], None),
    ]
    between = {"branches": ["main", named["a1"]], "worktrees": [PROJECT, f"{WORKTREES}/{named['a1']}"]}
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE)],
        "listing": _listing(RUN_ONE),
        "board": {"after": _board(cards)},
        "git": _git(branches, {}),
        "observed": {"launches": [{}], "between": between, "lease_in_group": True},
    }


def _two_branches(cards):
    named = {name: _branch("m10a" if name in ("a1", "b1") else "m10b", name, cards[name]) for name in ("a1", "b1", "c1", "d1")}
    branches = {"main": _sha(1), "m10a-integrate": _sha(2), "m10b-integrate": _sha(3)}
    branches.update({branch: _sha(4 + index) for index, branch in enumerate(named.values())})
    contains = {
        "m10a-integrate": ["main", named["a1"], named["b1"]],
        "m10b-integrate": ["main", named["c1"], named["d1"]],
    }
    return branches, contains


def _two():
    cards = _cards(TWO_NAMES)
    branches, contains = _two_branches(cards)
    commands = [
        _ok(
            _milestone_argv(cards["first"], "m10a"),
            {"run_id": RUN_ONE, "done": True, "completed": [cards["a1"], cards["b1"]],
             "integrated": {"branch": "m10a-integrate", "merged": [cards["A"], cards["B"]]}},
        ),
        _ok(
            _milestone_argv(cards["second"], "m10b"),
            {"run_id": RUN_TWO, "done": True, "completed": [cards["c1"], cards["d1"]],
             "integrated": {"branch": "m10b-integrate", "merged": [cards["C"], cards["D"]]}},
        ),
    ]
    lane = dict.fromkeys(LANE_PROPERTIES, True)
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE), _run_section(RUN_TWO)],
        "listing": _listing(RUN_ONE, RUN_TWO),
        "board": {"after": _board(cards)},
        "git": _git(branches, contains),
        "observed": {"order": "lanes", "launches": [{}, {}], "arrived": 4, "properties": [{**lane, "implements_meet": True}, dict(lane)]},
    }


def _prefix_in_use():
    cards = _cards(TWO_NAMES)
    named = {name: _branch("m10", name, cards[name]) for name in ("a1", "b1")}
    branches = {"main": _sha(1), "m10-integrate": _sha(2), named["a1"]: _sha(3), named["b1"]: _sha(4)}
    commands = [
        _ok(
            _milestone_argv(cards["first"], "m10"),
            {"run_id": RUN_ONE, "done": True, "integrated": {"branch": "m10-integrate", "merged": [cards["A"], cards["B"]]}},
        ),
        _refused(
            _milestone_argv(cards["second"], "m10"),
            "ClaimedError",
            f"branch m10-integrate is being driven by run {RUN_ONE} {HOLDER}; wait for it, or `am pause {RUN_ONE}`",
        ),
    ]
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE)],
        "listing": _listing(RUN_ONE),
        "board": {"after": _board(cards, open_names=("second", "C", "D", "c1", "d1"))},
        "git": _git(branches, {}),
        "observed": {"launches": [{}], "between": ["main", named["a1"]]},
    }


def _takes_over():
    cards = _cards(MILESTONE_NAMES)
    commands = [
        _entry(_milestone_argv(cards["milestone"], "m10"), -9, None) | {"stdout": ""},
        _status(RUN_ONE, "started", [f"card:{cards['a1']}"], _lease()),
        _ok(
            ["resume", RUN_ONE, "--repo-dir", PROJECT, "--verify", VERIFY],
            {"run_id": RUN_ONE, "done": True, "resumed": True, "took_over": {"pid": 4242, "host": "host-1"}},
        ),
        _status(RUN_ONE, "done", [], None),
    ]
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": [_run_section(RUN_ONE)],
        "listing": _listing(RUN_ONE),
        "board": {"after": _board(cards)},
        "git": _git({"main": _sha(1), "m10-integrate": _sha(2)}, {}),
        "observed": {"launches": [{}], "stand_in_apart": True},
    }


BUILDERS = {
    "multi_repo_dir_refused": _repo_dir,
    "multi_claimed_card_refused": _claimed,
    "multi_two_prefixes": _two,
    "multi_prefix_in_use_refused": _prefix_in_use,
    "multi_resume_takes_over": _takes_over,
}


@pytest.mark.parametrize("name", list(BUILDERS))
@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_each_case_check_passes_a_passing_value(name, masked):
    value = BUILDERS[name]()

    assert FAILURES[name](mask(value, ROOT) if masked else value) == []


def _named(value, name):
    return branch_of(value["git"]["after"]["branches"], value["cards"][name])


def _contains(value, outer):
    return value["git"]["after"]["contains"][outer]


def _second_branch(value, name):
    return _branch("m10", name, value["cards"][name])


CASE_ROWS = {
    "multi_repo_dir_refused": [
        ("runs refused:", lambda v: v["commands"][0].update(exit_code=1), "runs exiting 1 fails"),
        ("runs refused:", lambda v: _error(v, 0).update(type="ClaimedError"), "runs refused with another error fails"),
        ("run refused:", lambda v: v["commands"][1].update(envelope=None, stdout="Traceback (most recent call last):\nNameError\n"),
         "a traceback instead of an envelope fails"),
        ("run refused:", lambda v: _error(v, 1).update(type="ValueError"), "run refused with another error fails"),
        ("nothing written:", lambda v: _data(v["listing"])["runs"].append({"id": RUN_ONE, "lease": None}), "a listed run fails"),
        ("nothing written:", lambda v: v["runs"].append(_run_section(RUN_ONE)), "a recorded run fails"),
        ("nothing written:", lambda v: v["board"]["changes"].append({"id": "x"}), "a board change fails"),
        ("nothing written:", lambda v: v["git"]["changes"]["created"].append("m1/task-x"), "a created branch fails"),
    ],
    "multi_claimed_card_refused": [
        ("claimed:", lambda v: _error(v, 1).update(type="RunIsLiveError"), "another error than ClaimedError fails"),
        ("claimed:", lambda v: _error(v, 1).update(message=f"card {v['cards']['a1']} is being driven by run {RUN_ONE}"),
         "a message naming another card fails"),
        ("claimed:", lambda v: _error(v, 1).update(message=f"card {v['cards']['a2']} is being driven by run {RUN_TWO}"),
         "a message naming another run fails"),
        ("no second run:", lambda v: _data(v["listing"])["runs"].append({"id": RUN_TWO, "lease": None}), "a second listed run fails"),
        ("no a2 worktree:", lambda v: v["observed"]["between"]["branches"].append(_second_branch(v, "a2")), "an a2 branch fails"),
        ("no a2 worktree:", lambda v: v["observed"]["between"]["worktrees"].append(f"{WORKTREES}/{_second_branch(v, 'a2')}"),
         "an a2 worktree fails"),
        ("live:", lambda v: _error(v, 2).update(type="ClaimedError"), "a resume refused otherwise fails"),
        ("live:", lambda v: v["commands"][2].update(exit_code=0, envelope={"ok": True, "data": {}}), "a resume that ran fails"),
        ("live status:", lambda v: _data(v["commands"][3])["run"].update(status="stopped"), "a run not started fails"),
        ("live status:", lambda v: _data(v["commands"][3])["control"]["lease"].update(live=False), "a lease not live fails"),
        ("live status:", lambda v: _data(v["commands"][3])["control"]["claims"].pop(), "a2 not claimed fails"),
        ("live status:", lambda v: v["observed"].update(lease_in_group=False), "a lease outside the child's group fails"),
        ("finished:", lambda v: v["commands"][0].update(exit_code=1), "a run that exits 1 fails"),
        ("finished:", lambda v: _data(v["commands"][0]).update(done=False), "a run not done fails"),
        ("finished:", lambda v: _data(v["commands"][0]).update(run_id=RUN_TWO), "another run id fails"),
        ("finished:", lambda v: _data(v["commands"][0])["integrated"].update(branch="m3-integrate"), "another integration branch fails"),
        ("released:", lambda v: _data(v["commands"][4])["run"].update(status="started"), "a run not done after fails"),
        ("released:", lambda v: _data(v["commands"][4])["control"]["claims"].append("card:x"), "a claim left fails"),
        ("board:", lambda v: v["board"]["after"][0].update(status="todo"), "a card not done fails"),
        ("git:", _moved_main, "a moved main fails"),
    ],
    "multi_two_prefixes": [
        ("order:", lambda v: v["observed"].pop("order"), "a body not in the board form fails"),
        ("runs:", lambda v: v["commands"][0].update(exit_code=1), "first exiting 1 fails"),
        ("runs:", lambda v: _data(v["commands"][1]).update(done=False), "second not done fails"),
        ("runs:", lambda v: _data(v["commands"][1]).update(run_id=RUN_ONE), "one run id for both fails"),
        ("completed:", lambda v: _data(v["commands"][0]).update(completed=[v["cards"]["b1"], v["cards"]["a1"]]),
         "first's completed out of order fails"),
        ("completed:", lambda v: _data(v["commands"][1]).update(completed=[v["cards"]["c1"]]), "second's completed short fails"),
        ("integrated:", lambda v: _data(v["commands"][0])["integrated"].update(branch="m10-integrate"), "first's branch fails"),
        ("integrated:", lambda v: _data(v["commands"][1])["integrated"].update(merged=[v["cards"]["D"], v["cards"]["C"]]),
         "second's merge order fails"),
        ("apart:", lambda v: _contains(v, "m10b-integrate").append(_named(v, "a1")), "a1 in m10b-integrate fails"),
        ("apart:", lambda v: _contains(v, "m10a-integrate").append(_named(v, "c1")), "c1 in m10a-integrate fails"),
        ("apart:", lambda v: _contains(v, "m10a-integrate").remove(_named(v, "b1")), "b1 not in m10a-integrate fails"),
        ("apart:", lambda v: _contains(v, "m10b-integrate").remove(_named(v, "d1")), "d1 not in m10b-integrate fails"),
        ("branches:", lambda v: v["git"]["after"]["branches"].pop("m10b-integrate"), "no m10b-integrate fails"),
        ("rendezvous:", lambda v: v["observed"].update(arrived=3), "three arrivals fail"),
        ("board:", lambda v: v["board"]["after"][-1].update(status="todo"), "a subtask not done fails"),
        ("board:", lambda v: v["board"]["after"][0].update(status="in_progress"), "a milestone not rolled up fails"),
        ("git:", _moved_main, "a moved main fails"),
        ("properties[0]", lambda v: v["observed"]["properties"][0].pop("implements_meet"), "no implements_meet fails"),
        ("properties[0]", lambda v: v["observed"]["properties"][0].update(implements_meet=False), "implements that never met fail"),
        ("properties[1]", lambda v: v["observed"]["properties"][1].update(phases_in_order=False), "second's property not true fails"),
    ],
    "multi_prefix_in_use_refused": [
        ("claimed:", lambda v: _error(v, 1).update(type="RunIsLiveError"), "another error than ClaimedError fails"),
        ("claimed:", lambda v: _error(v, 1).update(message=f"branch m10a-integrate is being driven by run {RUN_ONE}"),
         "a message naming another branch fails"),
        ("claimed:", lambda v: _error(v, 1).update(message=f"branch m10-integrate is being driven by run {RUN_TWO}"),
         "a message naming another run fails"),
        ("no second run:", lambda v: _data(v["listing"])["runs"].append({"id": RUN_TWO, "lease": None}), "a second listed run fails"),
        ("nothing of second:", lambda v: v["observed"]["between"].append(_second_branch(v, "c1")), "a c1 branch while held fails"),
        ("nothing of second:", lambda v: v["git"]["after"]["branches"].update({_second_branch(v, "d1"): _sha(9)}),
         "a d1 branch at the end fails"),
        ("finished:", lambda v: v["commands"][0].update(exit_code=1), "a run that exits 1 fails"),
        ("finished:", lambda v: _data(v["commands"][0]).update(done=False), "a run not done fails"),
        ("finished:", lambda v: _data(v["commands"][0])["integrated"].update(branch="m10a-integrate"), "another integration branch fails"),
        ("board:", lambda v: v["board"]["after"][6].update(status="todo"), "a1 not done fails"),
        ("board:", lambda v: v["board"]["after"][8].update(status="done"), "c1 done fails"),
        ("git:", _moved_main, "a moved main fails"),
    ],
    "multi_resume_takes_over": [
        ("killed:", lambda v: v["commands"][0].update(exit_code=-15), "a run not killed by SIGKILL fails"),
        ("killed:", lambda v: v["commands"][0].update(stdout=None, envelope={"ok": False, "error": {"type": "E", "message": "m"}}),
         "an envelope from the killed run fails"),
        ("held:", lambda v: _data(v["commands"][1])["run"].update(status="stopped"), "a run not started while held fails"),
        ("held:", lambda v: _data(v["commands"][1])["control"]["lease"].update(live=False), "a lease not live while held fails"),
        ("held:", lambda v: v["observed"].update(stand_in_apart=False), "a stand-in in the child's group fails"),
        ("resumed:", lambda v: v["commands"][2].update(exit_code=1), "a resume that exits 1 fails"),
        ("resumed:", lambda v: _data(v["commands"][2]).update(done=False), "a resume not done fails"),
        ("resumed:", lambda v: _data(v["commands"][2]).update(resumed=False), "a resume not resumed fails"),
        ("resumed:", lambda v: _data(v["commands"][2]).update(run_id=RUN_TWO), "another run id fails"),
        ("resumed:", lambda v: _data(v["commands"][2])["took_over"].update(pid=4243), "another taken-over pid fails"),
        ("released:", lambda v: _data(v["commands"][3])["run"].update(status="started"), "a run not done after fails"),
        ("released:", lambda v: _data(v["commands"][3])["control"]["claims"].append("card:x"), "a claim left fails"),
        ("board:", lambda v: v["board"]["after"][0].update(status="todo"), "a card not done fails"),
        ("git:", _moved_main, "a moved main fails"),
    ],
}
"""Each case's rows: `(prefix, change, id)`; each change breaks exactly one clause."""


def _rows():
    for name, rows in CASE_ROWS.items():
        for prefix, change, label in rows:
            yield pytest.param(name, change, prefix, id=f"{name}: {label}")


@pytest.mark.parametrize("name, change, start", list(_rows()))
def test_each_case_check_names_each_failure(name, change, start):
    value = BUILDERS[name]()
    change(value)

    failures = FAILURES[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_argv_helpers_are_those_of_am_s_tests(sandbox):
    root = str(sandbox.root)

    assert card_args(sandbox, "c-id", "m10") == (
        "run", "--card", "c-id", "--repo-dir", root, "--base-branch", "main", "--branch-prefix", "m10", "--verify", VERIFY,
    )
    assert resume_args(sandbox, "r-id") == ("resume", "r-id", "--repo-dir", root, "--verify", VERIFY)
    assert multi_milestone_args(sandbox, "m-id", "m10a") == (
        "run", "--milestone", "m-id", "--repo-dir", root, "--base-branch", "main", "--branch-prefix", "m10a",
        "--verify", VERIFY, "--max-concurrent", "1", "--isolation", "none",
    )


def test_in_group_is_true_only_for_a_member_of_the_group():
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"], start_new_session=True)
    try:
        assert in_group(child.pid, child.pid) is True
        assert in_group(os.getpid(), child.pid) is False
    finally:
        child.kill()
        child.wait()


def test_in_group_is_false_for_a_pid_that_is_gone():
    child = subprocess.Popen([sys.executable, "-c", "pass"], start_new_session=True)
    child.wait()

    assert in_group(child.pid, child.pid) is False


@pytest.mark.parametrize("pid", [pytest.param(None, id="none"), pytest.param("4242", id="a string"), pytest.param(True, id="a bool")])
def test_in_group_is_false_for_a_value_that_is_not_a_pid(pid):
    assert in_group(pid, os.getpgid(0)) is False


def test_lease_pid_reads_the_status_lease_or_none():
    assert lease_pid(_status(RUN_ONE, "started", [], _lease())) == 4242
    assert lease_pid(_status(RUN_ONE, "done", [], None)) is None
    assert lease_pid(_refused(["status", RUN_ONE], "UnknownRunError", "no run")) is None


def test_error_message_reads_a_failed_envelope_or_nothing():
    assert error_message(_refused(["run"], "ClaimedError", "card x is")) == "card x is"
    assert error_message(_ok(["run"], {})) == ""
    assert error_message(_entry(["run"], -9, None) | {"stdout": ""}) == ""


def test_listed_ids_reads_the_listing_in_order():
    assert listed_ids({"listing": _listing(RUN_TWO, RUN_ONE)}) == [RUN_TWO, RUN_ONE]
    assert listed_ids({"listing": _refused(["runs"], "RepoDirError", "x")}) == []


def test_two_run_ids_are_the_commands_run_ids_in_order():
    assert two_run_ids([_ok(["run"], {"run_id": RUN_ONE}), _ok(["run"], {"run_id": RUN_TWO})]) == [RUN_ONE, RUN_TWO]


def test_two_commands_with_one_run_id_raise():
    with pytest.raises(RecordingError, match="one run id"):
        two_run_ids([_ok(["run"], {"run_id": RUN_ONE}), _ok(["run"], {"run_id": RUN_ONE})])


def test_the_cases_are_listed_in_order_with_their_checks():
    names = [case.name for case in CASES]

    assert names == [
        "multi_repo_dir_refused",
        "multi_claimed_card_refused",
        "multi_two_prefixes",
        "multi_prefix_in_use_refused",
        "multi_resume_takes_over",
    ]
    assert list(SCENARIOS) == names
    assert list(CHECKS) == names
    assert [CHECKS[name] for name in names] == [FAILURES[name] for name in names]
