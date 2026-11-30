"""The `parallel_*` scenario family: two lanes that overlap in `implement`, one lane at a time, and a relaunch after one
lane escalated.

Re-expresses `tests/e2e/test_parallel_milestone.py` of the pinned `am`, on its parallel board: A (a1, a2) and B (b1,
b2) independent, C (c1) blocked by A. The stand-in's implement rendezvous makes lanes meet. The two-lane cases are
recorded in the lane form; where lane B parks when lane A escalates is pinned by two targeted holds, since `am` does not
fix it.
"""

from tests.scenario.drive import (
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    launches_by_card,
    milestone_args,
    ok_data,
    printed,
    run_am,
    run_dir,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import RENDEZVOUS_COUNT_ENV, RENDEZVOUS_DIR_ENV, RENDEZVOUS_SUFFIX
from tests.scenario.lanes import lane_form, order_properties, phase_interval, story_span
from tests.scenario.milestone_run import (
    MilestoneCase,
    all_done,
    board_statuses,
    checked,
    contained,
    escalated_status,
    lane_order_failures,
    listed_run,
    main_unmoved,
    mark_review_fail,
    planned_branch,
    properties_failures,
    recorded_runs,
    run_id_of,
    run_properties,
    sides,
    subtask_statuses,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card
from tests.scenario.story_run import INTEGRATION_BRANCH, branch_of

PARALLEL_TITLES = {
    "milestone": "Milestone 4: parallel stories under a fake claude",
    "A": "Story A: an independent root story",
    "B": "Story B: independent of story A",
    "C": "Story C: blocked by story A",
    "a1": "a1: first subtask of story A",
    "a2": "a2: second subtask of story A",
    "b1": "b1: first subtask of story B",
    "b2": "b2: second subtask of story B",
    "c1": "c1: only subtask of story C",
}
"""The parallel board's cards by name, with the titles of `am`'s `parallel_board` (conftest l. 391-428)."""

PARALLEL_SLUGS = {
    "a1": "a1-first-subtask-of",
    "a2": "a2-second-subtask-of",
    "b1": "b1-first-subtask-of",
    "b2": "b2-second-subtask-of",
    "c1": "c1-only-subtask-of",
}
"""The slug in each subtask's branch on the parallel board, by `am`'s rule (pin `dag.py` l. 58-87): the title
lower-cased, every run of other characters as `-`, cut to 24 characters at a dash."""

PARALLEL_ORDER = ("A", "B", "C")
"""The parallel board's stories in census order."""

SUBTASKS = ("a1", "a2", "b1", "b2", "c1")
"""The parallel board's subtasks in census order."""

RENDEZVOUS_FOLDER = "rendezvous"
"""The folder, in the sandbox's base folder, where each implement leaves its marker."""

JOURNAL_NAME = "journal.jsonl"
"""The file an `am` before 3.1.1 wrote a run's journal to, in its run folder; the production wiring writes none."""

TWO_LANE_PROPERTIES = ("implement_overlap", "phase_lines_interleave", "no_journal_file")
"""The case properties of `parallel_two_lanes`, beside `lanes.LANE_PROPERTIES`."""

SUBTASK_COUNT = 5
"""How many subtasks the parallel board has, so how many rendezvous markers a finished run leaves."""


def build_parallel_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the parallel board in conftest's order, and return its cards' ids by name."""
    write_union_attribute(sandbox)
    titles = PARALLEL_TITLES
    cards = {"milestone": add_card(sandbox, titles["milestone"])}
    cards["A"] = add_card(sandbox, titles["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    cards["C"] = add_card(sandbox, titles["C"], parent=cards["milestone"], blocked_by=[cards["A"]])
    cards["a1"] = add_card(sandbox, titles["a1"], parent=cards["A"])
    cards["a2"] = add_card(sandbox, titles["a2"], parent=cards["A"], blocked_by=[cards["a1"]])
    cards["b1"] = add_card(sandbox, titles["b1"], parent=cards["B"])
    cards["b2"] = add_card(sandbox, titles["b2"], parent=cards["B"], blocked_by=[cards["b1"]])
    cards["c1"] = add_card(sandbox, titles["c1"], parent=cards["C"])
    return cards


def rendezvous_switches(sandbox: Sandbox, count: int) -> dict[str, str]:
    """The stand-in's variables that make each implement wait until `count` lanes have arrived."""
    return {RENDEZVOUS_DIR_ENV: str(sandbox.base / RENDEZVOUS_FOLDER), RENDEZVOUS_COUNT_ENV: str(count)}


def arrived(sandbox: Sandbox) -> int:
    """How many rendezvous markers the run left; their names hash a temporary path, so only the count is recorded."""
    folder = sandbox.base / RENDEZVOUS_FOLDER
    return len(list(folder.glob(f"*{RENDEZVOUS_SUFFIX}"))) if folder.is_dir() else 0


def implement_overlap(status_data: dict, first: str, second: str) -> bool:
    """Whether subtasks `first`'s and `second`'s `implement` phases' raw intervals intersect in `am status`."""
    (first_start, first_end), (second_start, second_end) = (phase_interval(status_data, card, "implement") for card in (first, second))
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_start <= second_end and second_start <= first_end


def phase_lines_interleave(events_data: dict, earlier_story: str, later_story: str) -> bool:
    """Whether, in `am events`' own order, `later_story`'s first `phase_upsert` comes before `earlier_story`'s last."""
    lines = [event for event in events_data.get("events") or [] if event.get("event") == "phase_upsert"]
    later = [event["seq"] for event in lines if event.get("story") == later_story]
    earlier = [event["seq"] for event in lines if event.get("story") == earlier_story]
    return bool(later and earlier) and min(later) < max(earlier)


def a_before_b(status_data: dict, first_story: str, second_story: str) -> bool:
    """Whether `first_story`'s latest phase end is no later than `second_story`'s earliest phase start (`am status`)."""
    _, first_end = story_span(status_data, first_story)
    second_start, _ = story_span(status_data, second_story)
    return first_end is not None and second_start is not None and first_end <= second_start


def _levels(data: dict) -> list:
    return [level.get("stories") for level in data.get("levels") or []]


def parallel_two_lanes_failures(value: dict) -> list[str]:
    """Every check of `parallel_two_lanes` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    data = data_of(run)
    after = value["git"]["after"]
    failures = lane_order_failures(value)
    if not answered_ok(run) or data.get("done") is not True or "escalated" in data:
        failures.append(f"run: {printed(run)}, expected exit 0, done, not escalated")
    if _levels(data) != [[cards["A"], cards["B"]], [cards["C"]]]:
        failures.append(f"levels: {_levels(data)}, expected A and B, then C")
    if data.get("completed") != [cards[name] for name in SUBTASKS]:
        failures.append(f"completed: {data.get('completed')}, expected a1, a2, b1, b2, c1")
    expected = {
        "branch": INTEGRATION_BRANCH,
        "worktree": worktree_of(after, INTEGRATION_BRANCH),
        "merged": [cards["A"], cards["B"], cards["C"]],
        "resolved": [],
    }
    if data.get("integrated") != expected:
        failures.append(f"integrated: {data.get('integrated')}, expected {expected}")
    failures += contained(value, [(name, INTEGRATION_BRANCH, True) for name in ("a2", "b2", "c1")])
    if value["observed"]["rendezvous"] != SUBTASK_COUNT:
        failures.append(f"rendezvous: {value['observed']['rendezvous']} markers, expected {SUBTASK_COUNT}")
    failures += all_done(value)
    failures += contained(
        value, [("a1", "a2", True), ("b1", "b2", True), ("main", "b1", True), ("a1", "b1", False), ("a2", "c1", True), ("b2", "c1", False)]
    )
    failures += main_unmoved(value)
    failures += properties_failures(value, TWO_LANE_PROPERTIES)
    return failures


def parallel_one_lane_failures(value: dict) -> list[str]:
    """Every check of `parallel_one_lane` the recording fails; empty when it passed."""
    (run,) = value["commands"]
    failures = []
    if not answered_ok(run) or data_of(run).get("done") is not True:
        failures.append(f"run: {printed(run)}, expected exit 0, done")
    if value["observed"]["rendezvous"] != SUBTASK_COUNT:
        failures.append(f"rendezvous: {value['observed']['rendezvous']} markers, expected {SUBTASK_COUNT}")
    failures += properties_failures(value, ("a_before_b",))
    return failures


def parallel_relaunch_after_escalation_failures(value: dict) -> list[str]:
    """Every check of `parallel_relaunch_after_escalation` the recording fails; empty when it passed."""
    cards = value["cards"]
    escalated, first, second = value["commands"]
    stopped, finished = data_of(first), data_of(second)
    done_first = value["observed"]["done_first"]
    after = value["git"]["after"]
    failures = lane_order_failures(value)
    if subtask_statuses(data_of(escalated)).get(cards["a1"]) != "escalated":
        failures.append(f"escalated: {printed(escalated)}, expected a1 escalated")
    if first["exit_code"] != 1 or cards["a1"] in done_first or cards["c1"] in done_first:
        failures.append(f"first: {printed(first)} with {done_first} done, expected exit 1 and neither a1 nor c1 done")
    if done_first != [cards["b1"]]:
        failures.append(f"done first: {done_first}, expected b1 alone, as the holds pin it")
    if stopped.get("stopped") != [{"story": cards["B"], "subtask": cards["b2"], "before_phase": "mark_in_progress"}]:
        failures.append(f"stopped: {stopped.get('stopped')}, expected b2 of story B parked before mark_in_progress")
    marked, found = planned_branch(cards, PARALLEL_SLUGS, "a1"), branch_of(after["branches"], cards["a1"])
    if found != marked:
        failures.append(f"branch: a1's branch is {found!r}, the marker named {marked!r}")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id"):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id")
    if _levels(finished) != [[cards["A"], cards["B"]], [cards["C"]]]:
        failures.append(f"levels: {_levels(finished)}, expected A and B, then C")
    expected = [cards[name] for name in SUBTASKS if cards[name] not in done_first]
    if finished.get("completed") != expected:
        failures.append(f"completed: {finished.get('completed')}, expected {expected}, every subtask not done before")
    integrated = finished.get("integrated") or {}
    if (integrated.get("merged"), integrated.get("resolved")) != ([cards["A"], cards["B"], cards["C"]], []):
        failures.append(f"integrated: {integrated}, expected A, B, C merged and nothing resolved")
    names = {card: name for name, card in cards.items()}
    run_two = value["observed"]["launches"][1]
    again = {names.get(card, card) for card in done_first} & set(run_two)
    if not run_two or again or "c1" not in run_two:
        failures.append(f"run 2 launches: cards {sorted(run_two)}, expected some, c1 among them, none of {sorted(again)}")
    failures += all_done(value)
    failures += contained(value, [("a1", "a2", True), ("b1", "b2", True), ("a2", "c1", True)])
    failures += main_unmoved(value)
    failures += properties_failures(value)
    return failures


def _blockers(cards: dict[str, str]) -> dict[str, list[str]]:
    return {cards["C"]: [cards["A"]]}


def _story_order(cards: dict[str, str]) -> list[str]:
    return [cards[name] for name in PARALLEL_ORDER]


def parallel_two_lanes(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the parallel milestone with two lanes and an implement rendezvous of 2; return the body in the lane form."""
    cards = build_parallel_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(
        sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2"), switches=rendezvous_switches(sandbox, 2)
    )
    run_id = run_id_of(run)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    status_data, events_data = ok_data(runs[0]["reads"]["status"]), ok_data(runs[0]["reads"]["events"])
    properties = {
        **order_properties(status_data, events_data, _blockers(cards)),
        "implement_overlap": implement_overlap(status_data, cards["a1"], cards["b1"]),
        "phase_lines_interleave": phase_lines_interleave(events_data, cards["A"], cards["B"]),
        "no_journal_file": not (run_dir(sandbox, run_id) / JOURNAL_NAME).exists(),
    }
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "rendezvous": arrived(sandbox), "properties": [properties]},
    }
    return checked(lane_form(body, _story_order(cards)), parallel_two_lanes_failures)


def parallel_one_lane(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the parallel milestone with one lane and a rendezvous of 1; return the body in the plain form."""
    cards = build_parallel_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(
        sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--max-concurrent", "1"), switches=rendezvous_switches(sandbox, 1)
    )
    run_id = run_id_of(run)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    status_data = ok_data(runs[0]["reads"]["status"])
    properties = {**run_properties(runs, _blockers(cards))[0], "a_before_b": a_before_b(status_data, cards["A"], cards["B"])}
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "rendezvous": arrived(sandbox), "properties": [properties]},
    }
    return checked(body, parallel_one_lane_failures)


def parallel_relaunch_after_escalation(sandbox: Sandbox, pin: Pin) -> dict:
    """Run two lanes with a1's review failing, a1's review held until b1 is done and b2 is inside explore, b2's explore
    held until a1 is escalated; then relaunch without the rendezvous; return the body in the lane form."""
    cards = build_parallel_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, PARALLEL_SLUGS, "a1"))
    holds = Holds(sandbox, [(cards["a1"], "review"), (cards["b2"], "explore")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches={**rendezvous_switches(sandbox, 2), **holds.switches})
    try:
        holds.wait_held(cards["a1"], "review")
        holds.wait_held(cards["b2"], "explore")
        wait_until(lambda: True if board_statuses(board_state(sandbox), cards)["b1"] == "done" else None, "b1 to be done on the board")
        holds.release(cards["a1"], "review")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        escalated = wait_until(lambda: escalated_status(sandbox, pin, run_id, cards["a1"]), "a1 to be escalated")
        holds.release(cards["b2"], "explore")
        first = finish_am(process, args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    statuses = board_statuses(board_state(sandbox), cards)
    done_first = [cards[name] for name in SUBTASKS if statuses[name] == "done"]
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
            "rendezvous": arrived(sandbox),
            "done_first": done_first,
            "properties": run_properties(runs, _blockers(cards)),
        },
    }
    return checked(lane_form(body, _story_order(cards)), parallel_relaunch_after_escalation_failures)


CASES = (
    MilestoneCase(
        "parallel_two_lanes",
        runs="am run --milestone --max-concurrent 2 with an implement rendezvous of 2",
        leaves="done; levels [A, B], [C]; a1, a2, b1, b2, c1 completed and integrated; a1 and b1 overlap in implement; lane form",
        scenario=parallel_two_lanes,
        check=parallel_two_lanes_failures,
    ),
    MilestoneCase(
        "parallel_one_lane",
        runs="am run --milestone --max-concurrent 1 with an implement rendezvous of 1",
        leaves="done; five markers; story A's last phase ends no later than story B's first starts",
        scenario=parallel_one_lane,
        check=parallel_one_lane_failures,
    ),
    MilestoneCase(
        "parallel_relaunch_after_escalation",
        runs="two lanes with a1's review failing, held so lane B parks before b2's mark_in_progress; the marker removed; relaunched",
        leaves="escalated with b1 alone done and b2 parked before mark_in_progress; the relaunch completes a1, a2, b2, c1 and integrates",
        scenario=parallel_relaunch_after_escalation,
        check=parallel_relaunch_after_escalation_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
