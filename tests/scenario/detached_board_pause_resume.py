"""The `detached_board_pause_resume` scenario: a detached board of two milestones watched with `am watch --all`, one
milestone paused and resumed while the other finishes.

Re-expresses `tests/e2e/test_detached_board_pause_resume.py` of the pinned `am`, on its `two_milestone_board` (conftest
l. 516-545): first (A, B) and second (C, D), each story one subtask. a1's implement is held. The two milestones' runs
go at once, and within each its two stories; the case waits for story B and for second's run to finish before the
pause, which fixes what parks, and the body is recorded in the lane, board and watch forms. What `am`'s test asserts on
the raw stream is kept as two properties computed before any forming.
"""

import json
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.scenario.detached_pause_resume import (
    CLEAN_EXIT,
    LIVES,
    control_failures,
    hello_failures,
    is_subsequence,
    last_seqs,
    read_until_seqs,
    resumed_failures,
    run_status,
    run_statuses,
    strictly_increasing_from_one,
)
from tests.scenario.detached_run import HELD, clause, detached_board_args, detached_pid, runs_folder, wait_file
from tests.scenario.drive import (
    VERIFY,
    Follower,
    Holds,
    Pin,
    answered_ok,
    board_state,
    control_handled,
    data_of,
    git_state,
    lease_released,
    ok_data,
    printed,
    run_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import board_form, lane_form, watch_form
from tests.scenario.milestone_run import (
    MilestoneCase,
    checked,
    lane_order_failures,
    properties_failures,
    recorded_runs,
    run_properties,
    sides,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card
from tests.scenario.story_run import PARKED_NEVER

TWO_MILESTONE_TITLES = {
    "first": "Milestone 10a: the first of two concurrent milestones",
    "A": "Story A: one side of the first milestone",
    "B": "Story B: other side of the first milestone",
    "second": "Milestone 10b: the second of two concurrent milestones",
    "C": "Story C: one side of the second milestone",
    "D": "Story D: other side of the second milestone",
    "a1": "a1: only subtask of story A",
    "b1": "b1: only subtask of story B",
    "c1": "c1: only subtask of story C",
    "d1": "d1: only subtask of story D",
}
"""`am`'s `two_milestone_board` (conftest l. 516-545): its cards by name, in the order it adds them, with its titles."""

TWO_MILESTONE_PARENTS = {"A": "first", "B": "first", "C": "second", "D": "second", "a1": "A", "b1": "B", "c1": "C", "d1": "D"}
"""Each card's parent on that board, by name; the two milestones have none."""

STORY_ORDER = ("A", "B", "C", "D")
"""The board's stories in census order, for the lane and watch forms."""

STREAM_PROPERTIES = ("stream_equals_read", "stream_seqs_increase")
"""The properties each run of this case holds besides `lanes.LANE_PROPERTIES`, computed from the raw stream."""


def build_two_milestone_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute and add `TWO_MILESTONE_TITLES`' cards in order, each under its parent; return their
    ids by name. `brd` answers roots in creation order, so `am` dispatches first, then second."""
    write_union_attribute(sandbox)
    cards: dict[str, str] = {}
    for name, title in TWO_MILESTONE_TITLES.items():
        parent = TWO_MILESTONE_PARENTS.get(name)
        cards[name] = add_card(sandbox, title, parent=None if parent is None else cards[parent])
    return cards


def story_done(sandbox: Sandbox, pin: Pin, run_id: str, story: str) -> bool | None:
    """True once `am status <run_id>` shows the story `story` itself `done`; None before. A probe: never recorded."""
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))
    found = [item for item in data_of(status).get("stories") or [] if item.get("card_id") == story]
    return True if found and found[0].get("status") == "done" else None


def run_done(sandbox: Sandbox, pin: Pin, run_id: str) -> bool | None:
    """True once `am status <run_id>` shows the run `done`; None before. A probe: never recorded."""
    return True if run_status(run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))) == "done" else None


def named_runs(sandbox: Sandbox, pin: Pin, cards: Mapping[str, str]) -> tuple[str, str] | None:
    """`(first's run, second's run)` once `am runs` lists two runs and `am status` names story A among one's stories and
    story C among the other's; None before. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    if len(rows) != 2:
        return None
    stories: dict[str, set] = {}
    for row in rows:
        status = run_am(sandbox, pin, "status", row["id"], "--repo-dir", str(sandbox.root))
        stories[row["id"]] = {item.get("card_id") for item in data_of(status).get("stories") or []}
    first = [run_id for run_id, found in stories.items() if cards["A"] in found]
    second = [run_id for run_id, found in stories.items() if cards["C"] in found]
    return (first[0], second[0]) if len(first) == 1 and len(second) == 1 and first != second else None


def stream_properties(lines: Sequence[dict], events: Sequence[dict], run_id: str) -> dict[str, bool]:
    """From the raw lines, before any forming: whether the run's lines in the stream equal its events in the once
    read (`stream_equals_read`), and whether their `seq`s strictly increase from at least 1 (`stream_seqs_increase`)."""
    streamed = [line for line in lines if line.get("run_id") == run_id]
    read = [event for event in events if event.get("run_id") == run_id]
    return {
        "stream_equals_read": streamed == read,
        "stream_seqs_increase": strictly_increasing_from_one([line.get("seq") for line in streamed]),
    }


def _report_failures(cards: Mapping[str, str], report: dict, first: object, second: object, levels: list) -> list[str]:
    payload = report.get("data") or {}
    entries = [entry for entry in payload.get("milestones") or [] if isinstance(entry, dict)]
    by_id = {entry.get("milestone_id"): entry for entry in entries}
    stopped, finished = by_id.get(cards["first"]) or {}, by_id.get(cards["second"]) or {}
    expected_stop = [{"story": cards["A"], "subtask": cards["a1"], "before_phase": "review"}]
    ok = (
        report.get("ok") is True
        and payload.get("board") is True
        and payload.get("ok") is False
        and payload.get("levels") == levels
        and [entry.get("milestone_id") for entry in entries] == [cards["first"], cards["second"]]
        and stopped.get("status") == "stopped"
        and stopped.get("paused") is True
        and stopped.get("run_id") == first
        and stopped.get("resume") == f"am resume {first}"
        and not set(PARKED_NEVER) & set(stopped)
        and cards["a1"] not in (stopped.get("completed") or [])
        and stopped.get("stopped") == expected_stop
        and finished.get("status") == "done"
        and finished.get("done") is True
        and finished.get("run_id") == second
        and set((finished.get("integrated") or {}).get("merged") or []) == {cards["C"], cards["D"]}
    )
    return clause(ok, f"report: {report}, expected the board not ok, first stopped and paused before a1's review, second done with C, D")


def _stream_failures(value: dict, once: dict, first: object, second: object) -> list[str]:
    lines = (value["streams"][0].get("lines") or []) if value["streams"] else []
    events = data_of(once).get("events") or []
    failures = []
    for run_id in (first, second):
        mine = [line for line in lines if line.get("run_id") == run_id]
        read = [event for event in events if event.get("run_id") == run_id]
        if mine != read or not strictly_increasing_from_one([line.get("seq") for line in mine]):
            failures.append(f"one stream: run {run_id}'s lines differ from its events in am watch --all, or their seq does not increase")
    first_lives = run_statuses([line for line in lines if line.get("run_id") == first])
    second_lives = run_statuses([line for line in lines if line.get("run_id") == second])
    if not is_subsequence(LIVES, first_lives) or second_lives[-1:] != ["done"] or "stopped" in second_lives:
        failures.append(
            f"one stream: first's statuses {first_lives}, second's {second_lives}, expected {list(LIVES)} in order and done, never stopped"
        )
    return failures


def detached_board_pause_resume_failures(value: dict) -> list[str]:
    """Every check of `detached_board_pause_resume` the recording fails; empty when it passed."""
    cards = value["cards"]
    detach, held, pause, first_stopped, second_done, resume, once = value["commands"]
    observed = value["observed"]
    run_of = observed.get("run_of") or {}
    first, second = run_of.get("first"), run_of.get("second")
    levels = [{"level": 0, "milestones": [cards["first"], cards["second"]]}]
    failures = lane_order_failures(value)
    failures += clause(
        answered_ok(detach) and data_of(detach).get("levels") == levels, f"detach: {printed(detach)}, expected levels {levels}"
    )
    failures += hello_failures(value, observed.get("runs_dir"))
    lease = (data_of(held).get("control") or {}).get("lease") or {}
    failures += clause(
        run_status(held) == "started" and lease.get("live") is True,
        f"held: first's run {run_status(held)!r} with lease {lease}, expected started with a live lease",
    )
    failures += control_failures(pause, first, "pause")
    controls = (["pause"], ["cancel"], ["resume"])
    addressed = [entry["argv"] for entry in value["commands"] if entry["argv"][:1] in controls and second in entry["argv"]]
    failures += clause(not addressed, f"pause: {addressed} address second's run {second}, expected none")
    failures += _report_failures(cards, observed.get("report") or {}, first, second, levels)
    failures += clause(
        run_status(first_stopped) == "stopped" and run_status(second_done) == "done",
        f"statuses: first {run_status(first_stopped)!r}, second {run_status(second_done)!r} after the board, expected stopped and done",
    )
    failures += resumed_failures(resume, first, cards["a1"], [cards["A"], cards["B"]])
    finals = {run["run"]: run["final_status"]["run"] for run in value["runs"]}
    leases = {row.get("id"): row.get("lease") for row in data_of(value["listing"]).get("runs") or []}
    failures += clause(
        finals.get(first) == "done" and leases == {first: None, second: None},
        f"resumed: first's final status {finals.get(first)!r} and leases {leases}, expected done and none",
    )
    failures += clause(observed.get("report_unchanged") is True, f"report unchanged: {observed.get('report_unchanged')!r}, expected true")
    failures += _stream_failures(value, once, first, second)
    failures += clause(observed.get("interrupt") == CLEAN_EXIT, f"interrupt: {observed.get('interrupt')}, expected {CLEAN_EXIT}")
    failures += properties_failures(value, extra=STREAM_PROPERTIES)
    return failures


def detached_board_pause_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-milestone board detached with a1's implement held; once story B and second's run are done, follow
    every run, pause first's, let the board end, resume first's in the foreground, read the follower to the end and end
    it with `SIGINT`; return the body in the lane, board and watch forms."""
    cards = build_two_milestone_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    before = board_state(sandbox), git_state(sandbox)
    detach = run_am(sandbox, pin, *detached_board_args(sandbox), switches=holds.switches)
    pid = detached_pid(detach)
    report_path = Path(str(data_of(detach).get("report")))
    follower = None
    try:
        first, second = wait_until(lambda: named_runs(sandbox, pin, cards), "the board's two runs to be listed and named")
        holds.wait_held(cards["a1"], HELD)
        wait_until(lambda: story_done(sandbox, pin, first, cards["B"]), "story B to be done in first's run")
        wait_until(lambda: run_done(sandbox, pin, second), "second's run to be done")
        wait_until(lambda: lease_released(sandbox, pin, second), "second's run to release its lease")
        held = run_am(sandbox, pin, "status", first, "--repo-dir", root)
        follower = Follower(sandbox, pin)
        follower.next_line()
        pause = run_am(sandbox, pin, "pause", first, "--repo-dir", root)
        wait_until(lambda: control_handled(sandbox, pin, first, "pause"), "the detached board to apply first's pause")
        holds.release_all()
        wait_file(report_path, "the board's report")
        wait_until(lambda: lease_released(sandbox, pin, first), "first's run to release its lease")
        report_bytes = report_path.read_bytes()
        first_stopped = run_am(sandbox, pin, "status", first, "--repo-dir", root)
        second_done = run_am(sandbox, pin, "status", second, "--repo-dir", root)
        resume = run_am(sandbox, pin, "resume", first, "--repo-dir", root, "--verify", VERIFY)
        report_unchanged = report_path.read_bytes() == report_bytes
        once = run_am(sandbox, pin, "watch", "--all")
        events = ok_data(once)["events"]
        read_until_seqs(follower, last_seqs(events))
        interrupt = follower.interrupt()
    except BaseException:
        stop_group(pid)
        raise
    finally:
        holds.release_all()
        if follower is not None:
            follower.stop()
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [first, second])
    properties = [
        {**found, **stream_properties(follower.lines, events, run["run"])}
        for found, run in zip(run_properties(runs, {}), runs, strict=True)
    ]
    body = {
        "cards": cards,
        "commands": [detach, held, pause, first_stopped, second_done, resume, once],
        "streams": [{"argv": follower.argv, "lines": follower.lines}],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {
            "run_of": {"first": first, "second": second},
            "runs_dir": str(runs_folder(sandbox)),
            "report": json.loads(report_bytes),
            "report_unchanged": report_unchanged,
            "interrupt": interrupt,
            "properties": properties,
        },
    }
    order = [first, second]
    stories = [cards[name] for name in STORY_ORDER]
    return checked(watch_form(board_form(lane_form(body, stories), order), order, stories), detached_board_pause_resume_failures)


CASES = (
    MilestoneCase(
        "detached_board_pause_resume",
        runs="am run --board --detach over first (A, B) and second (C, D) with a1's implement held; once story B and second's run "
        "are done, am watch --all --follow; pause first's run; release; am resume --verify; am watch --all; SIGINT",
        leaves="levels [first, second]; the board's report: not ok, first stopped and paused before a1's review, second done with "
        "C, D merged; first resumed to done with A, B merged, the report unchanged; each run's stream lines equal its am watch "
        "--all events; the follower exits 0; lane, board and watch form",
        scenario=detached_board_pause_resume,
        check=detached_board_pause_resume_failures,
    ),
)
"""The family's case."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""The case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""The case's check, by name: every way a whole recording departs from what the runs must leave behind."""
