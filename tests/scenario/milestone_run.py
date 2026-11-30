"""The `milestone_*` scenario family: a milestone run stopped by a review failure and relaunched, a card run killed in
`plan` and resumed, and a parked lane continued by a relaunch.

Re-expresses `tests/e2e/test_milestone_run.py` of the pinned `am`. It also holds what the three milestone families
share: the case shape, the branch names a marker must name before `am` makes them, the board markers, and the readers
a check uses. The plain cases wait for each step. `milestone_parked_continues` runs two lanes at once, held where `am`'s
own test holds them, and is recorded in the lane form (`lanes.lane_form`).
"""

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_changes,
    board_state,
    data_of,
    finish_am,
    git_changes,
    git_state,
    kill_am,
    launches_by_card,
    milestone_args,
    ok_data,
    printed,
    run_am,
    run_section,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import REVIEW_FAIL_MARKER, short_id
from tests.scenario.lanes import LANE_PROPERTIES, lane_form, order_properties
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.sandbox import Sandbox, add_card, git
from tests.scenario.story_run import INTEGRATION_BRANCH, PREFIX, branch_of, build_board

UNION_ATTRIBUTE = "IMPLEMENTATION.md merge=union\n"
"""What `am`'s conftest writes to `.git/info/attributes` (conftest l. 94): git's union merge for the stand-in's one file."""

MILESTONE_SLUGS = {
    "a1": "a1-first-subtask-of",
    "a2": "a2-second-subtask-of",
    "b1": "b1-only-subtask-of",
    "c1": "c1-only-subtask-of",
}
"""The slug in each subtask's branch on the milestone board (`story_run.TITLES`), by `am`'s rule (pin `dag.py`
l. 58-87): the title lower-cased, every run of other characters as `-`, cut to 24 characters at a dash."""

TWO_STORY_TITLES = {
    "milestone": "Milestone 5: integrate under a fake claude",
    "A": "Story A: one side of the merge",
    "B": "Story B: the other side of the merge",
    "a1": "a1: only subtask of story A",
    "b1": "b1: only subtask of story B",
}
"""The two-story board's cards by name, with the titles of `am`'s `two_story_board` (conftest l. 482-515)."""

TWO_STORY_SLUGS = {"a1": "a1-only-subtask-of", "b1": "b1-only-subtask-of"}
"""The slug in each subtask's branch on the two-story board, by the rule `MILESTONE_SLUGS` cites."""

TWO_STORY_ORDER = ("A", "B")
"""The two-story board's stories in census order."""

PARKED_PHASES = ("explore", "spec", "validate_spec", "plan")
"""The phases b1 runs before the stop parks it, in `milestone_parked_continues`'s first run."""

CONTINUED_PHASES = ("validate_plan", "implement", "review")
"""The phases the relaunch dispatches for the parked b1, from its checkpoint on."""


@dataclass(frozen=True)
class MilestoneCase:
    """One case of a milestone family: its scenario name, what it runs, and what the runs must leave behind."""

    name: str
    runs: str
    leaves: str
    scenario: Callable[[Sandbox, Pin], dict]
    check: Callable[[dict], list[str]]


def short_of(card: str) -> str:
    """A card id's short form as a branch name holds it: its first 8 hex, or `<uuid8:N>` for a masked `<uuid:N>`."""
    if card.startswith("<uuid:"):
        return card.replace("<uuid:", "<uuid8:")
    return short_id(card)


def planned_branch(cards: Mapping[str, str], slugs: Mapping[str, str], name: str) -> str:
    """The branch `am` will make for the subtask `name`, `<prefix>/task-<slug>-<short id>`, raw or masked."""
    return f"{PREFIX}/task-{slugs[name]}-{short_of(cards[name])}"


def mark_review_fail(sandbox: Sandbox, branch: str) -> Path:
    """Write the stand-in's review-fail marker naming `branch`, and return its path."""
    path = sandbox.root / ".git" / REVIEW_FAIL_MARKER
    path.write_text(f"{branch}\n", encoding="utf-8")
    return path


def write_union_attribute(sandbox: Sandbox) -> None:
    """Write `UNION_ATTRIBUTE` to the sandbox repository's `.git/info/attributes`, as `am`'s conftest does."""
    path = sandbox.root / ".git" / "info" / "attributes"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(UNION_ATTRIBUTE, encoding="utf-8")


def build_two_story_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the two-story board in conftest's order, and return its cards' ids by name."""
    write_union_attribute(sandbox)
    cards = {"milestone": add_card(sandbox, TWO_STORY_TITLES["milestone"])}
    cards["A"] = add_card(sandbox, TWO_STORY_TITLES["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, TWO_STORY_TITLES["B"], parent=cards["milestone"])
    cards["a1"] = add_card(sandbox, TWO_STORY_TITLES["a1"], parent=cards["A"])
    cards["b1"] = add_card(sandbox, TWO_STORY_TITLES["b1"], parent=cards["B"])
    return cards


def sides(before: tuple[list, dict], sandbox: Sandbox) -> tuple[dict, dict]:
    """The `board` and `git` sections of a body: `before`'s board and git state, the state now, and their changes."""
    board_before, git_before = before
    board_after, git_after = board_state(sandbox), git_state(sandbox)
    board = {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)}
    return board, {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)}


def checked(body: dict, check: Callable[[dict], list[str]]) -> dict:
    """`body`, when `check` finds nothing wrong with it; otherwise `RecordingError` naming the first failure."""
    failures = check(body)
    if failures:
        raise RecordingError(failures[0])
    return body


def run_id_of(entry: dict) -> str:
    """The `data.run_id` of a command entry; an entry without one raises `RecordingError`."""
    run_id = data_of(entry).get("run_id")
    if not isinstance(run_id, str):
        raise RecordingError(f"am {' '.join(entry['argv'])} printed no data.run_id: {printed(entry)}")
    return run_id


def listed_run(sandbox: Sandbox, pin: Pin) -> str | None:
    """The id of the only run `am runs` lists in the sandbox, or None while it lists none. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    return rows[0]["id"] if len(rows) == 1 else None


def subtask_statuses(status_data: dict) -> dict[str, str]:
    """Each subtask's status in `am status`'s data, by card id."""
    return {node["card_id"]: node["status"] for story in status_data.get("stories") or [] for node in story["subtasks"]}


def escalated_status(sandbox: Sandbox, pin: Pin, run_id: str, card: str) -> dict | None:
    """`am status <run_id>`'s command entry once it shows subtask `card` escalated; None before."""
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))
    return status if subtask_statuses(data_of(status)).get(card) == "escalated" else None


def recorded_runs(sandbox: Sandbox, pin: Pin, run_ids: Sequence[str]) -> list[dict]:
    """`run_section(..., logs=False)` of each distinct run id, in first-seen order."""
    return [run_section(sandbox, pin, run_id, logs=False) for run_id in dict.fromkeys(run_ids)]


def run_properties(runs: list[dict], blockers: Mapping[str, Sequence[str]]) -> list[dict]:
    """`lanes.order_properties` of each run section, from its raw `am status` and `am events` reads."""
    return [order_properties(ok_data(run["reads"]["status"]), ok_data(run["reads"]["events"]), blockers) for run in runs]


def final_subtasks(final_status: dict) -> dict[str, dict]:
    """Each subtask of a run section's `final_status`, by card id."""
    return {node["card_id"]: node for story in final_status["stories"] for node in story["subtasks"]}


def board_statuses(board: list[dict], cards: Mapping[str, str]) -> dict[str, str | None]:
    """The board status of each card of `cards`, by name; None for a card the board does not hold."""
    by_id = {card["id"]: card["status"] for card in board}
    return {name: by_id.get(card) for name, card in cards.items()}


def phase_counts(launches: Mapping[str, list[dict]]) -> dict[str, dict[str, int]]:
    """How many times each card's phases were launched, from one `launches_by_card`."""
    return {name: dict(Counter(entry["phase"] for entry in entries)) for name, entries in launches.items()}


def each_phase(last: str | None = None) -> dict[str, int]:
    """Every agent phase once, up to and including `last` (all seven when None)."""
    upto = len(AGENT_PHASES) if last is None else AGENT_PHASES.index(last) + 1
    return dict.fromkeys(AGENT_PHASES[:upto], 1)


def phases_of(launches: Mapping[str, list[dict]], name: str) -> list[str]:
    """The phases launched for the card `name`, in log order."""
    return [entry["phase"] for entry in launches.get(name, [])]


def worktree_of(state: dict, branch: str | None) -> str | None:
    """The path of the worktree a `git_state` shows on `branch`; None when there is none."""
    return next((tree["path"] for tree in state.get("worktrees", []) if branch is not None and tree["branch"] == branch), None)


def all_done(value: dict) -> list[str]:
    """A failure when any card of `board.after` is not `done`."""
    names = {card: name for name, card in value["cards"].items()}
    open_cards = {names.get(card["id"], card["id"]): card["status"] for card in value["board"]["after"] if card["status"] != "done"}
    return [f"board: {open_cards} not done, expected every card done"] if open_cards else []


def main_unmoved(value: dict) -> list[str]:
    """A failure when the run moved `main`."""
    moved = value["git"]["changes"]["moved"]
    return [f"git: main moved {moved['main']}, expected it unchanged"] if "main" in moved else []


def _branch_named(value: dict, name: str) -> str | None:
    if name in value["cards"]:
        return branch_of(value["git"]["after"]["branches"], value["cards"][name])
    return name


def contained(value: dict, pairs: Sequence[tuple[str, str, bool]]) -> list[str]:
    """One failure per `(inner, outer, expected)` where whether `inner`'s branch is in `outer`'s `contains` is not
    `expected`; a name in `cards` stands for its subtask's branch, any other name for itself."""
    contains = value["git"]["after"]["contains"]
    failures = []
    for inner, outer, expected in pairs:
        inner_branch, outer_branch = _branch_named(value, inner), _branch_named(value, outer)
        held = inner_branch is not None and inner_branch in contains.get(outer_branch, [])
        if held != expected:
            failures.append(f"git: {inner} {'is' if held else 'is not'} in {outer}'s branch, expected the opposite")
    return failures


def properties_failures(value: dict, extra: Sequence[str] = ()) -> list[str]:
    """One failure per run whose `observed.properties` lacks one of `LANE_PROPERTIES` and `extra`, or holds one not true."""
    held = value["observed"].get("properties")
    if not isinstance(held, list) or len(held) != len(value["runs"]):
        return [f"properties: {held!r}, expected one set per run"]
    failures = []
    for index, properties in enumerate(held):
        missing = [name for name in (*LANE_PROPERTIES, *extra) if name not in properties]
        false = [name for name, holds in properties.items() if holds is not True]
        if missing or false:
            failures.append(f"properties[{index}]: missing {missing}, not true {false}")
    return failures


def lane_order_failures(value: dict) -> list[str]:
    """A failure when the body is not in the lane form."""
    order = value["observed"].get("order")
    return [] if order == "lanes" else [f"order: observed.order is {order!r}, expected 'lanes'"]


def milestone_review_fail_relaunch_failures(value: dict) -> list[str]:
    """Every check of `milestone_review_fail_relaunch` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second, third = value["commands"]
    stopped, finished, idle = data_of(first), data_of(second), data_of(third)
    failures = []
    shown = (first["exit_code"], (first["envelope"] or {}).get("ok"), stopped.get("escalated"), stopped.get("story"),
             stopped.get("subtask"), stopped.get("failed_phase"))
    if shown != (1, True, True, cards["B"], cards["b1"], "review"):
        failures.append(f"first: {printed(first)}, expected exit 1, ok, escalated at b1's review in story B")
    detail = str(stopped.get("detail"))
    if "review_blockers_gate" not in detail or "review-fail marker" not in detail or {"integrated", "phase"} & set(stopped):
        failures.append(
            f"first: detail {detail!r} with keys {sorted(stopped)}, expected the gate and the marker named, no integrated, no phase"
        )
    between = value["observed"]["between"]
    if INTEGRATION_BRANCH in between["branches"] or branch_of(between["branches"], cards["c1"]) is not None:
        failures.append(f"between: branches {between['branches']}, expected neither {INTEGRATION_BRANCH} nor c1's")
    if between["b1_status"] != "":
        failures.append(f"between: b1's worktree status {between['b1_status']!r}, expected clean")
    marked, found = planned_branch(cards, MILESTONE_SLUGS, "b1"), branch_of(value["git"]["after"]["branches"], cards["b1"])
    if found != marked:
        failures.append(f"branch: b1's branch is {found!r}, the marker named {marked!r}")
    nodes = final_subtasks(value["runs"][0]["final_status"])
    b1, c1 = nodes.get(cards["b1"], {}), nodes.get(cards["c1"], {})
    if (b1.get("status"), c1.get("status"), c1.get("phases")) != ("escalated", "pending", []):
        failures.append(
            f"run 1 status: b1 {b1.get('status')!r}, c1 {c1.get('status')!r} with phases {c1.get('phases')}, "
            "expected escalated, pending, none"
        )
    launches = value["observed"]["launches"]
    if not launches[0] or "c1" in launches[0]:
        failures.append(f"run 1 launches: cards {sorted(launches[0])}, expected some and none of c1")
    c1_before = board_statuses(value["board"]["before"], cards)["c1"]
    if between["c1"] != c1_before or between["c1"] not in ("todo", "blocked"):
        failures.append(f"c1: board status {between['c1']!r} after the stop, {c1_before!r} before, expected the same, todo or blocked")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id"):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id")
    integrated = finished.get("integrated") or {}
    if (finished.get("completed"), integrated.get("merged"), integrated.get("resolved")) != (
        [cards["b1"], cards["c1"]], [cards["A"], cards["B"], cards["C"]], []
    ):
        failures.append(f"second: completed {finished.get('completed')} and integrated {integrated}, expected b1, c1 and A, B, C merged")
    if not launches[1] or {"a1", "a2"} & set(launches[1]):
        failures.append(f"run 2 launches: cards {sorted(launches[1])}, expected some and none of a1 or a2")
    failures += all_done(value)
    failures += contained(value, [("a2", "b1", True), ("b1", "c1", True)])
    shown = (idle.get("done"), idle.get("completed"), idle.get("integrated"))
    if not answered_ok(third) or shown != (True, [], finished.get("integrated")):
        failures.append(f"third: {printed(third)}, expected exit 0, done, nothing completed, the second run's integrated")
    if launches[2] != {}:
        failures.append(f"run 3 launches: {sorted(launches[2])}, expected none")
    return failures


def milestone_card_killed_in_plan_failures(value: dict) -> list[str]:
    """Every check of `milestone_card_killed_in_plan` the recording fails; empty when it passed."""
    cards = value["cards"]
    held, killed, after_kill, resume = value["commands"]
    held_data = data_of(held)
    lease = (held_data.get("control") or {}).get("lease") or {}
    failures = []
    if (held_data.get("run") or {}).get("status") != "started" or lease.get("live") is not True:
        failures.append(f"held: {printed(held)}, expected the run started with a live lease")
    if killed["exit_code"] != -9 or killed["envelope"] is not None:
        failures.append(f"kill: {printed(killed)}, expected exit -9 and no envelope")
    if (data_of(after_kill).get("run") or {}).get("status") != "started":
        failures.append(f"after the kill: {printed(after_kill)}, expected the run still started")
    counts = phase_counts(value["observed"]["between"]["launches"])
    if counts != {"a1": each_phase("plan")}:
        failures.append(f"between: launches {counts}, expected a1's explore to plan once each")
    done = data_of(resume)
    if not answered_ok(resume) or (done.get("status"), done.get("resumed_from"), done.get("discarded_attempts")) != (
        "done", "plan", [{"phase": "plan", "n": 1}]
    ):
        failures.append(f"resume: {printed(resume)}, expected done, resumed from plan, plan attempt 1 discarded")
    if lease.get("pid") is None or (done.get("took_over") or {}).get("pid") != lease.get("pid"):
        failures.append(f"took over: {done.get('took_over')}, expected the pid of the held lease {lease.get('pid')!r}")
    launches = value["observed"]["launches"][0]
    if phase_counts(launches) != {"a1": {**each_phase(), "plan": 2}}:
        failures.append(f"launches: {phase_counts(launches)}, expected every phase of a1 once and plan twice")
    plans = [entry["attempt"] for entry in launches.get("a1", []) if entry["phase"] == "plan"]
    if plans != [1, 2]:
        failures.append(f"plan attempts: {plans}, expected 1 then 2")
    if board_statuses(value["board"]["after"], cards)["a1"] != "done":
        failures.append("board: a1 is not done")
    return failures


def milestone_parked_continues_failures(value: dict) -> list[str]:
    """Every check of `milestone_parked_continues` the recording fails; empty when it passed."""
    cards = value["cards"]
    escalated, first, second = value["commands"]
    stopped, finished = data_of(first), data_of(second)
    failures = lane_order_failures(value)
    if subtask_statuses(data_of(escalated)).get(cards["a1"]) != "escalated":
        failures.append(f"escalated: {printed(escalated)}, expected a1 escalated")
    if first["exit_code"] != 1 or stopped.get("subtask") != cards["a1"] or stopped.get("failed_phase") != "review":
        failures.append(f"first: {printed(first)}, expected exit 1 escalated at a1's review")
    expected_stop = [{"story": cards["B"], "subtask": cards["b1"], "before_phase": "validate_plan"}]
    if stopped.get("stopped") != expected_stop:
        failures.append(f"stopped: {stopped.get('stopped')}, expected b1 of story B parked before validate_plan")
    after = value["git"]["after"]
    marked, found = planned_branch(cards, TWO_STORY_SLUGS, "a1"), branch_of(after["branches"], cards["a1"])
    if found != marked:
        failures.append(f"branch: a1's branch is {found!r}, the marker named {marked!r}")
    b1_tree = worktree_of(after, branch_of(after["branches"], cards["b1"]))
    run_one, run_two = value["observed"]["launches"]
    if phases_of(run_one, "b1") != list(PARKED_PHASES) or any(entry["cwd"] != b1_tree for entry in run_one.get("b1", [])):
        failures.append(f"run 1 launches: b1 {run_one.get('b1')}, expected {list(PARKED_PHASES)} in {b1_tree}")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id") or (
        finished.get("completed") != [cards["a1"], cards["b1"]]
    ):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id, completed a1 then b1")
    if phases_of(run_two, "b1") != list(CONTINUED_PHASES):
        failures.append(f"run 2 launches: b1 {phases_of(run_two, 'b1')}, expected {list(CONTINUED_PHASES)}")
    if phases_of(run_two, "a1")[:1] != ["explore"]:
        failures.append(f"run 2 launches: a1 {phases_of(run_two, 'a1')}, expected it to start at explore")
    statuses = board_statuses(value["board"]["after"], cards)
    if any(statuses[name] != "done" for name in ("milestone", "A", "B", "a1", "b1")):
        failures.append(f"board: {statuses}, expected every card done")
    failures += properties_failures(value)
    return failures


def milestone_review_fail_relaunch(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone with b1's review failing, read what the stop left, then relaunch it twice; return the body."""
    cards = build_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, MILESTONE_SLUGS, "b1"))
    before = board_state(sandbox), git_state(sandbox)
    args = milestone_args(sandbox, cards["milestone"])
    first = run_am(sandbox, pin, *args)
    state = git_state(sandbox)
    b1_tree = worktree_of(state, branch_of(state["branches"], cards["b1"]))
    between = {
        "branches": sorted(state["branches"]),
        "b1_status": None if b1_tree is None else git(sandbox.env, Path(b1_tree), "status", "--porcelain"),
        "c1": board_statuses(board_state(sandbox), cards)["c1"],
    }
    marker.unlink()
    second = run_am(sandbox, pin, *args)
    third = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(entry) for entry in (first, second, third)]
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, second, third],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, run_ids),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)], "between": between},
    }
    return checked(body, milestone_review_fail_relaunch_failures)


def milestone_card_killed_in_plan(sandbox: Sandbox, pin: Pin) -> dict:
    """Run a1 alone with `--isolation none`, `SIGKILL` `am` while a1's plan is held, let the orphan finish, then resume
    the run; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], "plan")])
    args = ("run", "--card", cards["a1"], "--repo-dir", root, "--base-branch", "main", "--branch-prefix", PREFIX,
            "--verify", VERIFY, "--isolation", "none")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], "plan")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        killed = kill_am(process, args)
        holds.release_all()
        wait_until(
            lambda: True if "plan" in phases_of(launches_by_card(sandbox, run_id, cards), "a1") else None,
            "a1's orphaned plan launch to log",
        )
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    after_kill = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    between = {"launches": launches_by_card(sandbox, run_id, cards)}
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [held, killed, after_kill, resume],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "between": between},
    }
    return checked(body, milestone_card_killed_in_plan_failures)


def milestone_parked_continues(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone with a1's review failing, a1's review held until b1 is in plan and b1's plan held
    until a1 is escalated; then relaunch it; return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, TWO_STORY_SLUGS, "a1"))
    holds = Holds(sandbox, [(cards["a1"], "review"), (cards["b1"], "plan")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], "review")
        holds.wait_held(cards["b1"], "plan")
        holds.release(cards["a1"], "review")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        escalated = wait_until(lambda: escalated_status(sandbox, pin, run_id, cards["a1"]), "a1 to be escalated")
        holds.release(cards["b1"], "plan")
        first = finish_am(process, args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    marker.unlink()
    second = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(first), run_id_of(second)]
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    body = {
        "cards": cards,
        "commands": [escalated, first, second],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)],
            "properties": run_properties(runs, {}),
        },
    }
    return checked(lane_form(body, [cards[name] for name in TWO_STORY_ORDER]), milestone_parked_continues_failures)


CASES = (
    MilestoneCase(
        "milestone_review_fail_relaunch",
        runs="am run --milestone with b1's review failing; the marker removed; the same command twice more",
        leaves="escalated at b1's review, C never started; then done with b1 and c1, A, B, C merged; then done with nothing",
        scenario=milestone_review_fail_relaunch,
        check=milestone_review_fail_relaunch_failures,
    ),
    MilestoneCase(
        "milestone_card_killed_in_plan",
        runs="am run --card a1 --isolation none, SIGKILL while a1's plan is held; the orphan released; am resume",
        leaves="started after the kill; resumed from plan, plan 1 discarded, the dead lease taken over; plan twice, the rest once",
        scenario=milestone_card_killed_in_plan,
        check=milestone_card_killed_in_plan_failures,
    ),
    MilestoneCase(
        "milestone_parked_continues",
        runs="am run --milestone --max-concurrent 2 with a1's review failing, held as am's test holds; the marker removed; again",
        leaves="b1 parked before validate_plan; the relaunch continues b1 from validate_plan and a1 from explore; lane form",
        scenario=milestone_parked_continues,
        check=milestone_parked_continues_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
