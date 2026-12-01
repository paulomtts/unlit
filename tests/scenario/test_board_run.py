"""The `board_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the slugs and the planned branch names."""

import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.board_run import (
    CASES,
    CHECKS,
    HOLD_PREFIX,
    LABELS,
    MILESTONE_SLUGS,
    SUBTASK_SLUGS,
    holder_is_the_lease,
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


def _events(value, index):
    return value["runs"][index]["reads"]["events"]["envelope"]["data"]["events"]


def _set_board(value, name, status):
    next(card for card in value["board"]["after"] if card["id"] == value["cards"][name]).update(status=status)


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


def _two_independent():
    cards = _cards(("X", "Y"))
    runs = {"X": _run_id(cards, "X", 1), "Y": _run_id(cards, "Y", 1)}
    entries = [_done(cards, "X", runs["X"]), _done(cards, "Y", runs["Y"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["X", "Y"]])],
        "runs": [_run(cards, "X", runs["X"]), _run(cards, "Y", runs["Y"])],
        "listing": _listing(cards, [("X", runs["X"]), ("Y", runs["Y"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("X", "Y")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["X"], runs["Y"]],
            "rendezvous": 2,
            "properties": _properties(2, ("implements_meet",)),
        },
    }


def _escalated():
    cards = _cards(("A", "C", "B"))
    runs = {"A": _run_id(cards, "A", 1), "C": _run_id(cards, "C", 1)}
    escalated = {
        "milestone_id": cards["A"],
        "status": "escalated",
        "run_id": runs["A"],
        "escalated": True,
        "story": cards["A.story"],
        "subtask": cards["a1"],
        "failed_phase": "review",
    }
    blocked = {"milestone_id": cards["B"], "status": "blocked", "blocked_by": [cards["A"]]}
    after = {"A": "in_progress", "A.story": "in_progress", "a1": "in_progress", "B": "todo", "B.story": "todo", "b1": "todo"}
    return {
        "cards": cards,
        "commands": [_board_run(cards, [escalated, _done(cards, "C", runs["C"]), blocked], [["A", "C"], ["B"]], exit_code=1)],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "C", runs["C"])],
        "listing": _listing(cards, [("A", runs["A"]), ("C", runs["C"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards, after)},
        "git": _git(cards, ("A", "C")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["A"], runs["C"]],
            "b1_before": "todo",
            "properties": _properties(2),
        },
    }


def _one_slot():
    cards = _cards(("X", "Y"))
    runs = {"X": _run_id(cards, "X", 1), "Y": _run_id(cards, "Y", 9)}
    entries = [_done(cards, "X", runs["X"]), _done(cards, "Y", runs["Y"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["X", "Y"]])],
        "runs": [_run(cards, "X", runs["X"]), _run(cards, "Y", runs["Y"])],
        "listing": _listing(cards, [("X", runs["X"]), ("Y", runs["Y"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("X", "Y")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["X"], runs["Y"]],
            "properties": _properties(2, ("spans_disjoint",)),
        },
    }


CARD_RUN_MESSAGE = (
    "card {card} is being driven by run {run} (pid 4242 on build-01.example.net, heartbeat 2s ago); wait for it, or `am pause {run}`"
)
"""A `ClaimedError` message as `am` words it (pin `cli.py` l. 935-946)."""


def _claim():
    cards = _cards(("A", "B"))
    card_run = f"20261130T120001Z-{cards['b1'][:8]}"
    view = {
        "runs": [card_run],
        "run_dirs": [card_run],
        "branches": sorted(["main", f"{HOLD_PREFIX}/task-b1-the-only-subtask-of-{cards['b1'][:8]}"]),
        "board": dict.fromkeys(cards, "todo"),
    }
    return {
        "cards": cards,
        "commands": [
            _refused(BOARD_ARGV, "ClaimedError", CARD_RUN_MESSAGE.format(card=cards["b1"], run=card_run)),
            _ok(["run", "--card", cards["b1"]], {"run_id": card_run, "status": "done"}),
        ],
        "runs": [{"run": card_run}],
        "observed": {
            "launches": [{}],
            "run_dirs": [card_run],
            "properties": _properties(1),
            "between": {"before": view, "after": {**view, "runs": list(view["runs"])}},
            "holder_is_the_lease": True,
        },
    }


PASSING = {
    "board_two_independent": _two_independent,
    "board_blocked_pair": _blocked_pair,
    "board_escalated_blocks_dependent": _escalated,
    "board_one_slot": _one_slot,
    "board_claim_refused": _claim,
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
            "board_two_blockers_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(message="milestone m is blocked: chain them"),
            "message:",
            id="a message naming another milestone fails",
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
            lambda v: _contains(v, "B").remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in b1 fails under a stack",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, integrate_of(v["cards"], "B")).remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in B's fails under a stack",
        ),
        pytest.param("board_stacks_on_blocker", lambda v: _contains(v, "B").remove("main"), "git:", id="main not in b1 fails"),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, "main").append(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch in main fails",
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
        pytest.param(
            "board_three_chain", lambda v: _contains(v, "C").remove(task_branch_of(v["cards"], "A")), "git:", id="a1 not in c1 fails"
        ),
        pytest.param(
            "board_three_chain", lambda v: _contains(v, "C").remove(task_branch_of(v["cards"], "B")), "git:", id="b1 not in c1 fails"
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, "C").remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in c1 fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, "C").remove(integrate_of(v["cards"], "B")),
            "git:",
            id="B's integrate branch not in c1 fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, integrate_of(v["cards"], "B")).remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in B's fails in a chain",
        ),
        pytest.param("board_three_chain", lambda v: _contains(v, "C").remove("main"), "git:", id="main not in c1 fails"),
        pytest.param(
            "board_three_chain", lambda v: _contains(v, "A").append(task_branch_of(v["cards"], "B")), "git:", id="b1 in a1 fails"
        ),
        pytest.param(
            "board_three_chain",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a chain that moved main fails",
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
            lambda v: _contains(v, "B").remove(task_branch_of(v["cards"], "A")),
            "git:",
            id="a1 not in b1 fails after a relaunch",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _contains(v, integrate_of(v["cards"], "B")).remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in B's fails after a relaunch",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"].update(a1_tip=_sha(99)),
            "tips:",
            id="a1's branch rewritten fails",
        ),
        pytest.param(
            "board_relaunch_stacks", lambda v: _renamed(v, "B"), "branch:", id="b1 on a branch not planned fails after a relaunch"
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a relaunch that moved main fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["properties"][0].update(subtasks_in_order=False),
            "properties[0]",
            id="a property false fails",
        ),
        pytest.param("board_two_independent", lambda v: v["observed"].pop("order"), "order:", id="a body not in the board form fails"),
        pytest.param("board_two_independent", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a board that exits 1 fails"),
        pytest.param("board_two_independent", lambda v: _data(v, 0).update(board=False), "run:", id="a payload not a board's fails"),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0).update(
                levels=[{"level": 0, "milestones": [v["cards"]["X"]]}, {"level": 1, "milestones": [v["cards"]["Y"]]}]
            ),
            "levels:",
            id="X and Y on two levels fail",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"].append({"milestone_id": "z", "status": "done"}),
            "entries:",
            id="an entry more fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"][0]["integrated"].update(branch=integrate_of(v["cards"], "Y")),
            "X:",
            id="X integrated into Y's branch fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"][1].update(run_id=v["runs"][0]["run"]),
            "run ids:",
            id="one run for both milestones fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _listing_data(v)["runs"][0].update(milestone_id=v["cards"]["Y"]),
            "listing:",
            id="a run listed under the other milestone fails",
        ),
        pytest.param("board_two_independent", lambda v: _events(v, 0).pop(1), "journal X:", id="a journal not headed by run_upsert fails"),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2].update(run_id=v["runs"][1]["run"]),
            "journal X:",
            id="a journal line of the other run fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0).append({"event": "run_upsert", "run_id": v["runs"][0]["run"], "story": None,
                                            "payload": {"milestone_id": v["cards"]["Y"]}}),
            "journal X:",
            id="a run_upsert naming the other milestone fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2]["payload"].update(milestone_id=v["cards"]["X"]),
            "journal X:",
            id="a story_upsert naming a milestone fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2].update(story="integrate"),
            "journal X:",
            id="a journal without its own story fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 1).append({"event": "phase_upsert", "run_id": v["runs"][1]["run"], "story": v["cards"]["X.story"],
                                            "payload": {}}),
            "stories:",
            id="a story in both journals fails",
        ),
        pytest.param("board_two_independent", lambda v: _set_board(v, "x1", "todo"), "board:", id="x1 not done fails"),
        pytest.param(
            "board_two_independent", lambda v: v["observed"].update(rendezvous=1), "rendezvous:", id="implements that never met fail"
        ),
        pytest.param("board_two_independent", lambda v: _renamed(v, "Y"), "branch:", id="y1 on a branch not planned fails"),
        pytest.param(
            "board_two_independent",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a moved main fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: v["observed"]["properties"][1].update(implements_meet=False),
            "properties[1]",
            id="implement intervals that never meet fail",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"].pop("order"),
            "order:",
            id="an escalation not in the board form fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: v["commands"][0].update(exit_code=0), "run:", id="an escalation exiting 0 fails"
        ),
        pytest.param("board_escalated_blocks_dependent", lambda v: _data(v, 0).update(ok=True), "run:", id="data.ok true fails"),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["levels"][0]["milestones"].reverse(),
            "levels:",
            id="C before A fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["milestones"][0].update(failed_phase="plan"),
            "A:",
            id="A escalated in another phase fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["milestones"][1].update(status="escalated"),
            "C:",
            id="the sibling escalated fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _data(v, 0)["milestones"][2].update(run_id="r"), "B:", id="B dispatched fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _listing_data(v)["runs"].append({"id": _run_id(v["cards"], "B", 5), "milestone_id": v["cards"]["B"]}),
            "listing:",
            id="a run of B listed fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"]["run_dirs"].append(_run_id(v["cards"], "B", 5)),
            "run dirs:",
            id="a run folder of B fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["git"]["after"]["branches"].update({task_branch_of(v["cards"], "B"): _sha(30)}),
            "git:",
            id="a branch of b1 fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["git"]["after"]["worktrees"].append(
                {"path": f"{ROOT}/b1", "head": _sha(30), "branch": task_branch_of(v["cards"], "B")}
            ),
            "git:",
            id="a worktree on b1's branch fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _set_board(v, "b1", "in_progress"), "b1:", id="b1's status moved fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _renamed(v, "A"), "branch:", id="a1 on a branch the marker did not name fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
            "properties[0]",
            id="an escalated run's property false fails",
        ),
        pytest.param("board_one_slot", lambda v: v["observed"].pop("order"), "order:", id="one slot not in the board form fails"),
        pytest.param("board_one_slot", lambda v: v["commands"][0].update(exit_code=1), "run:", id="one slot exiting 1 fails"),
        pytest.param("board_one_slot", lambda v: _data(v, 0)["milestones"][1].update(status="escalated"), "Y:", id="Y not done fails"),
        pytest.param("board_one_slot", lambda v: _renamed(v, "Y"), "branch:", id="y1 on a branch not planned fails on one slot"),
        pytest.param(
            "board_one_slot",
            lambda v: v["observed"]["properties"][1].update(spans_disjoint=False),
            "properties[1]",
            id="spans that overlap under one slot fail",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(type="MilestoneBlockersError"),
            "refusal:",
            id="another refusal of a claimed board fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(
                message=CARD_RUN_MESSAGE.format(card=v["cards"]["b1"], run="20261130T120009Z-0fffffff")
            ),
            "message:",
            id="a message naming another run fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(
                message=f"card {v['cards']['b1']} is being driven by run {v['runs'][0]['run']}; wait for it"
            ),
            "holder form:",
            id="a message without the holder fails",
        ),
        pytest.param(
            "board_claim_refused", lambda v: v["observed"].update(holder_is_the_lease=False), "holder:", id="a holder not the lease fails"
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["observed"]["between"]["after"]["runs"].append("r"),
            "between:",
            id="a run left by the refused board fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: [v["observed"]["between"][side]["runs"].append("r") for side in ("before", "after")],
            "before:",
            id="another run before the board fails",
        ),
        pytest.param(
            "board_claim_refused", lambda v: _data(v, 1).update(status="escalated"), "card run:", id="a card run not done fails"
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["observed"]["properties"][0].update(events_strictly_increasing=False),
            "properties[0]",
            id="the card run's property false fails",
        ),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


HOLDER_RUN = "20261130T120001Z-0bdddddd"
HOLDER_MESSAGE = f"card c is being driven by run {HOLDER_RUN} (pid 4242 on build-01.example.net, heartbeat 2s ago); wait for it"


@pytest.mark.parametrize(
    "message, rows, holds",
    [
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": {"pid": 4242}}], True, id="the pid of the run's lease is the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": {"pid": 1}}], False, id="another pid is not the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": None}], False, id="a run with no lease is not the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": "other", "lease": {"pid": 4242}}], False, id="another run's lease is not the holder"),
        pytest.param("card c is claimed", [{"id": HOLDER_RUN, "lease": {"pid": 4242}}], False, id="a message without a holder names none"),
    ],
)
def test_holder_is_the_lease(message, rows, holds):
    assert holder_is_the_lease(_refused(BOARD_ARGV, "ClaimedError", message), rows, HOLDER_RUN) is holds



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
