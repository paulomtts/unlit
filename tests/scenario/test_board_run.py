"""The `board_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the slugs and the planned branch names."""

import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.board_run import (
    CASES,
    CHECKS,
    LABELS,
    MILESTONE_SLUGS,
    SUBTASK_SLUGS,
    integrate_of,
    milestone_title,
    prefix_of,
    story_name,
    subtask_name,
    subtask_title,
    task_branch_of,
)
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-board-k2p9")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

BOARD_ARGV = ["run", "--board", "--max-concurrent", "1"]


def _cards(labels):
    cards = {}
    for index, label in enumerate(labels):
        for offset, name in enumerate((label, story_name(label), subtask_name(label))):
            number = index * 3 + offset + 1
            cards[name] = f"{number:02x}dddddd-0000-4000-8000-{number:012x}"
    return cards


def _sha(index):
    return f"{index:040x}"


def _run_id(cards, label, second):
    return f"20261130T1200{second:02d}Z-{cards[label][:8]}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _refused(argv, error_type, message):
    return {
        "argv": list(argv),
        "exit_code": 3,
        "envelope": {"ok": False, "error": {"type": error_type, "message": message}},
        "stdout": None,
        "stderr": "",
    }


def _done(cards, label, run_id):
    return {
        "milestone_id": cards[label],
        "status": "done",
        "run_id": run_id,
        "done": True,
        "integrated": {"branch": integrate_of(cards, label)},
    }


def _board_run(cards, entries, levels, exit_code=0):
    data = {
        "ok": all(entry["status"] == "done" for entry in entries),
        "board": True,
        "levels": [{"level": index, "milestones": [cards[label] for label in labels]} for index, labels in enumerate(levels)],
        "milestones": entries,
    }
    return _ok(BOARD_ARGV, data, exit_code)


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _listing_data(value):
    return value["listing"]["envelope"]["data"]


def _run(cards, label, run_id, base="main"):
    story, subtask = cards[story_name(label)], cards[subtask_name(label)]
    status = {
        "run": {"id": run_id, "base_branch": base},
        "stories": [{"card_id": story, "subtasks": [{"card_id": subtask, "base_branch": base}]}],
    }
    events = {
        "events": [
            {"event": "lease_acquired", "run_id": run_id, "story": None, "payload": {}},
            {"event": "run_upsert", "run_id": run_id, "story": None, "payload": {"milestone_id": cards[label]}},
            {"event": "story_upsert", "run_id": run_id, "story": story, "payload": {"card_id": story}},
            {"event": "story_upsert", "run_id": run_id, "story": "integrate", "payload": {"card_id": "integrate"}},
            {"event": "lease_released", "run_id": run_id, "story": None, "payload": {}},
        ]
    }
    return {"run": run_id, "reads": {"status": _ok(["status", run_id], status), "events": _ok(["events", run_id], events)}}


def _status(value, index):
    return value["runs"][index]["reads"]["status"]["envelope"]["data"]


def _listing(cards, runs):
    return _ok(["runs"], {"runs": [{"id": run_id, "milestone_id": cards[label]} for label, run_id in runs]})


def _git(cards, labels, inside=()):
    branches = {"main": _sha(1)}
    for index, label in enumerate(labels):
        branches[task_branch_of(cards, label)] = _sha(10 + index)
        branches[integrate_of(cards, label)] = _sha(20 + index)
    contains = {name: [] if name == "main" else ["main"] for name in branches}
    for inner, outer in inside:
        contains[outer].append(inner)
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}]
    return {
        "before": {"branches": {"main": _sha(1)}},
        "after": {"branches": branches, "contains": contains, "worktrees": worktrees},
        "changes": {"created": sorted(set(branches) - {"main"}), "deleted": [], "moved": {}},
    }


def _board(cards, statuses=None):
    return [
        {"id": card, "title": name, "status": (statuses or {}).get(name, "done"), "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _properties(count, extra=()):
    return [dict.fromkeys(LANE_PROPERTIES, True) for _ in range(count - 1)] + [dict.fromkeys((*LANE_PROPERTIES, *extra), True)]


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    after["contains"] = {
        new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()
    }
    for tree in after["worktrees"]:
        if tree["branch"] == old:
            tree["branch"] = new


def _renamed(value, label):
    """Rename milestone `label`'s subtask branch to one that keeps its short id but not its planned prefix."""
    old = task_branch_of(value["cards"], label)
    _rename_branch(value, old, "other/task-x-" + value["cards"][subtask_name(label)][:8])


def _contains(value, label_or_branch):
    branch = task_branch_of(value["cards"], label_or_branch) if label_or_branch in LABELS else label_or_branch
    return value["git"]["after"]["contains"][branch]


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied tables."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _blocked_pair():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    entries = [_done(cards, "A", runs["A"]), _done(cards, "B", runs["B"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"]])],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B")),
        "observed": {"launches": [{}, {}], "run_dirs": [runs["A"], runs["B"]], "properties": _properties(2, ("blocker_before_dependent",))},
    }


def _two_blockers():
    cards = _cards(("A", "B", "C"))
    message = (
        f"milestone {cards['C']} is blocked by 2 milestones that are not landed ({cards['A']}, {cards['B']});"
        " a milestone stacks on at most one: chain them (A <- B <- C)"
    )
    statuses = dict.fromkeys(cards, "todo")
    return {
        "cards": cards,
        "commands": [_refused(BOARD_ARGV, "MilestoneBlockersError", message)],
        "runs": [],
        "listing": _ok(["runs"], {"runs": []}),
        "board": {"before": _board(cards, statuses), "after": _board(cards, statuses)},
        "git": {
            "after": {
                "branches": {"main": _sha(1)},
                "contains": {"main": []},
                "worktrees": [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}],
            },
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {"run_dirs": []},
    }


def _stacks():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    entries = [_done(cards, "A", runs["A"]), _done(cards, "B", runs["B"])]
    inside = [
        (task_branch_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), integrate_of(cards, "B")),
    ]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"]])],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B"), inside),
        "observed": {
            "launches": [{}, {}],
            "run_dirs": [runs["A"], runs["B"]],
            "properties": _properties(2, ("blocker_before_dependent",)),
            "b_worktree": {"exists": True, "holds_a": True},
        },
    }


def _three_chain():
    cards = _cards(("A", "B", "C"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 5), "C": _run_id(cards, "C", 9)}
    entries = [_done(cards, label, runs[label]) for label in ("A", "B", "C")]
    task = {label: task_branch_of(cards, label) for label in ("A", "B", "C")}
    integrate = {label: integrate_of(cards, label) for label in ("A", "B", "C")}
    inside = [
        (task["A"], task["B"]),
        (integrate["A"], task["B"]),
        (task["A"], task["C"]),
        (task["B"], task["C"]),
        (integrate["A"], task["C"]),
        (integrate["B"], task["C"]),
        (integrate["A"], integrate["B"]),
        (integrate["B"], integrate["C"]),
    ]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"], ["C"]])],
        "runs": [
            _run(cards, "A", runs["A"]),
            _run(cards, "B", runs["B"], integrate["A"]),
            _run(cards, "C", runs["C"], integrate["B"]),
        ],
        "listing": _listing(cards, [("C", runs["C"]), ("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B", "C"), inside),
        "observed": {
            "launches": [{}, {}, {}],
            "run_dirs": [runs["A"], runs["B"], runs["C"]],
            "properties": _properties(3, ("a_before_b", "b_before_c")),
        },
    }


def _relaunch():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    inside = [
        (task_branch_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), integrate_of(cards, "B")),
    ]
    git = _git(cards, ("A", "B"), inside)
    branches = git["after"]["branches"]
    between = {
        "a_status": "done",
        "set_done": False,
        "integrate_tip": branches[integrate_of(cards, "A")],
        "a1_tip": branches[task_branch_of(cards, "A")],
        "branches": sorted(["main", task_branch_of(cards, "A"), integrate_of(cards, "A")]),
    }
    return {
        "cards": cards,
        "commands": [
            _board_run(cards, [_done(cards, "A", runs["A"])], [["A"]]),
            _board_run(cards, [_done(cards, "B", runs["B"])], [["B"]]),
        ],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": git,
        "observed": {"launches": [{}, {}], "run_dirs": [runs["A"], runs["B"]], "properties": _properties(2), "between": between},
    }


PASSING = {
    "board_blocked_pair": _blocked_pair,
    "board_two_blockers_refused": _two_blockers,
    "board_stacks_on_blocker": _stacks,
    "board_three_chain": _three_chain,
    "board_relaunch_stacks": _relaunch,
}
"""Each case's hand-built passing value, by name, in `CASES` order."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("board_blocked_pair", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a pair that exits 1 fails"),
        pytest.param("board_blocked_pair", lambda v: _data(v, 0)["levels"].reverse(), "levels:", id="levels out of order fail"),
        pytest.param("board_blocked_pair", lambda v: _data(v, 0)["milestones"].reverse(), "entries:", id="entries out of order fail"),
        pytest.param(
            "board_blocked_pair", lambda v: _data(v, 0)["milestones"][1].update(status="escalated"), "B:", id="B not done fails"
        ),
        pytest.param("board_blocked_pair", lambda v: _renamed(v, "A"), "branch:", id="a1 on a branch not planned fails"),
        pytest.param(
            "board_blocked_pair",
            lambda v: v["observed"]["properties"][1].update(blocker_before_dependent=False),
            "properties[1]",
            id="B's story starting before A's ended fails",
        ),
        pytest.param(
            "board_blocked_pair",
            lambda v: v["observed"]["properties"][1].pop("blocker_before_dependent"),
            "properties[1]",
            id="a missing cross-run property fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(type="ClaimedError"),
            "refusal:",
            id="another refusal fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(message=f"milestone {v['cards']['C']} is blocked"),
            "message:",
            id="a message without chain them fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: _listing_data(v)["runs"].append({"id": "r"}),
            "listing:",
            id="a run left in the listing fails",
        ),
        pytest.param(
            "board_two_blockers_refused", lambda v: v["observed"]["run_dirs"].append("r"), "run dirs:", id="a run folder left fails"
        ),
        pytest.param("board_two_blockers_refused", lambda v: v["runs"].append({"run": "r"}), "runs:", id="a run recorded fails"),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["git"]["after"]["branches"].update(other=_sha(2)),
            "git:",
            id="a branch made fails",
        ),
        pytest.param(
            "board_two_blockers_refused", lambda v: v["board"]["after"][0].update(status="done"), "board:", id="a status moved fails"
        ),
        pytest.param("board_stacks_on_blocker", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a stack that exits 1 fails"),
        pytest.param("board_stacks_on_blocker", lambda v: _data(v, 0)["levels"].pop(), "levels:", id="a missing level fails"),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _data(v, 0)["milestones"][0].update(status="escalated"), "A:", id="A not done fails"
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _data(v, 0)["milestones"][1]["integrated"].update(branch=integrate_of(v["cards"], "A")),
            "integrated:",
            id="B integrated into A's branch fails",
        ),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _status(v, 0)["run"].update(base_branch="other"), "base:", id="A not based on main fails"
        ),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _status(v, 1)["run"].update(base_branch="main"), "base:", id="B based on main fails"
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _status(v, 1)["stories"][0]["subtasks"][0].update(base_branch="main"),
            "base:",
            id="b1 based on main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _status(v, 1)["stories"][0].update(subtasks=[]),
            "base:",
            id="B's story with no subtask fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, "B").remove(task_branch_of(v["cards"], "A")),
            "git:",
            id="a1 not in b1 fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, integrate_of(v["cards"], "A")).append(task_branch_of(v["cards"], "B")),
            "git:",
            id="b1 in A's integrate branch fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, "main").append(task_branch_of(v["cards"], "A")),
            "git:",
            id="a1 in main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["observed"]["b_worktree"].update(holds_a=False),
            "b worktree:",
            id="b1's worktree without A's commit fails",
        ),
        pytest.param("board_stacks_on_blocker", lambda v: _renamed(v, "B"), "branch:", id="b1 on a branch not planned fails"),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a moved main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
            "properties[0]",
            id="a lane property false fails",
        ),
        pytest.param("board_three_chain", lambda v: _data(v, 0)["levels"].reverse(), "levels:", id="a chain out of order fails"),
        pytest.param(
            "board_three_chain", lambda v: _data(v, 0)["milestones"][2].update(status="escalated"), "C:", id="C not done fails"
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _status(v, 2)["run"].update(base_branch=integrate_of(v["cards"], "A")),
            "base:",
            id="C flattened onto A's integrate branch fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, integrate_of(v["cards"], "C")).remove(integrate_of(v["cards"], "B")),
            "git:",
            id="B's integrate branch not in C's fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, "B").append(task_branch_of(v["cards"], "C")),
            "git:",
            id="c1 in b1 fails",
        ),
        pytest.param("board_three_chain", lambda v: _renamed(v, "C"), "branch:", id="c1 on a branch not planned fails"),
        pytest.param(
            "board_three_chain",
            lambda v: v["observed"]["properties"][2].update(b_before_c=False),
            "properties[2]",
            id="C's story starting before B's ended fails",
        ),
        pytest.param(
            "board_relaunch_stacks", lambda v: v["commands"][0].update(exit_code=1), "first:", id="a first run that exits 1 fails"
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"]["branches"].remove(integrate_of(v["cards"], "A")),
            "between:",
            id="no A integrate branch after the first run fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"].update(a_status="merged"),
            "between:",
            id="A merged after the first run fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _data(v, 1)["milestones"].append(_done(v["cards"], "A", v["runs"][0]["run"])),
            "second:",
            id="A dispatched again fails",
        ),
        pytest.param("board_relaunch_stacks", lambda v: _data(v, 1)["levels"][0].update(level=1), "levels:", id="B not level 0 fails"),
        pytest.param(
            "board_relaunch_stacks", lambda v: _status(v, 1)["run"].update(base_branch="main"), "base:", id="B based on main fails"
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _listing_data(v)["runs"].append(
                {"id": "20261130T120005Z-" + v["cards"]["A"][:8], "milestone_id": v["cards"]["A"]}
            ),
            "listing:",
            id="A run twice fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _contains(v, "B").remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in b1 fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"].update(integrate_tip=_sha(99)),
            "tips:",
            id="A's integrate branch rewritten fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["properties"][0].update(subtasks_in_order=False),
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


def test_the_slugs_name_the_branches():
    assert {label: _slug(milestone_title(label)) for label in LABELS} == MILESTONE_SLUGS
    assert {label: _slug(subtask_title(label)) for label in LABELS} == SUBTASK_SLUGS


@pytest.mark.parametrize(
    "cards, short, subtask_short",
    [
        pytest.param(
            {"X": "0adddddd-0000-4000-8000-00000000000a", "x1": "0cdddddd-0000-4000-8000-00000000000c"},
            "0adddddd",
            "0cdddddd",
            id="raw ids give their first 8 hex",
        ),
        pytest.param({"X": "<uuid:4>", "x1": "<uuid:6>"}, "<uuid8:4>", "<uuid8:6>", id="masked ids give their short placeholders"),
    ],
)
def test_the_planned_names(cards, short, subtask_short):
    assert prefix_of(cards, "X") == f"milestone-x-a-board-run-{short}"
    assert integrate_of(cards, "X") == f"milestone-x-a-board-run-{short}-integrate"
    assert task_branch_of(cards, "X") == f"milestone-x-a-board-run-{short}/task-x1-the-only-subtask-of-{subtask_short}"


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
