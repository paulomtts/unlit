"""The `detached_milestone_pause_resume` scenario: a detached milestone run watched, paused at a phase boundary,
parked with its report, and resumed in the foreground under the same run id.

Re-expresses `tests/e2e/test_detached_pause_resume.py` of the pinned `am`, on its milestone board. a1's implement is
held while the run is looked at, the follower started and the pause sent; the follower starts once a1 is held, when the
journal is still, so its hello is the same on every pass. Recorded plainly: one lane at a time. It also holds what the
pause, cancel and resume cases share: their envelope checks and the stream readers.
"""

from collections.abc import Mapping, Sequence

from tests.scenario.detached_run import HELD, clause, detached_pid, read_json, runs_folder, wait_file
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
    milestone_args,
    ok_data,
    printed,
    run_am,
    run_dir,
    stop_group,
    wait_until,
)
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import PARKED_NEVER, REPORT_NAME, build_board

CLEAN_EXIT = {"exit_code": 0, "stderr": ""}
"""What `am watch --follow` leaves when Ctrl-C ends it."""

LIVES = ("started", "stopped", "started", "done")
"""A paused and resumed run's statuses, in order, among its `run_upsert` lines."""

WATCH_SCHEMA = 2
"""The `schema` of `am watch`'s hello line."""


def run_status(entry: dict) -> str | None:
    """The `data.run.status` of an `am status` command entry; None when it has none."""
    return (data_of(entry).get("run") or {}).get("status")


def control_failures(entry: dict, run_id: object, command: str) -> list[str]:
    """A `<command>:` failure unless `am <command>` answered ok for `run_id`, effective, and not already requested."""
    data = data_of(entry)
    shown = (data.get("run_id"), data.get("command"), data.get("effective"), data.get("already_requested"))
    return clause(
        answered_ok(entry) and shown == (run_id, command, command, False),
        f"{command}: {printed(entry)}, expected run {run_id}, {command} requested and effective, not already requested",
    )


def handled_failures(entry: dict, command: str) -> list[str]:
    """A `handled:` failure unless `am status`'s control requests are exactly one `command` with `handled_at` set."""
    requests = (data_of(entry).get("control") or {}).get("requests") or []
    commands = [request.get("command") for request in requests]
    return clause(
        commands == [command] and requests[0].get("handled_at") is not None,
        f"handled: requests {requests}, expected one handled {command}",
    )


def resumed_failures(entry: dict, run_id: object, card: str, merged: Sequence[str]) -> list[str]:
    """A `resumed:` failure unless the resume answered ok, done and resumed, for `run_id`, not escalated, with `card`
    completed and exactly `merged` merged, in any order."""
    data = data_of(entry)
    integrated = set((data.get("integrated") or {}).get("merged") or [])
    ok = (
        answered_ok(entry)
        and data.get("done") is True
        and data.get("resumed") is True
        and data.get("run_id") == run_id
        and "escalated" not in data
        and card in (data.get("completed") or [])
        and integrated == set(merged)
    )
    return clause(ok, f"resumed: {printed(entry)}, expected done and resumed, run {run_id}, {card} completed, {sorted(merged)} merged")


def hello_failures(value: dict, runs_dir: object) -> list[str]:
    """A `hello:` failure unless the first stream's first line is `am watch`'s hello, not a refusal, naming `runs_dir`."""
    lines = (value["streams"][0].get("lines") or []) if value["streams"] else []
    hello = lines[0] if lines else {}
    ok = "ok" not in hello and hello.get("event") == "watch" and hello.get("schema") == WATCH_SCHEMA and "am" in hello
    return clause(ok and hello.get("runs_dir") == runs_dir, f"hello: {hello}, expected am watch's hello naming {runs_dir}")


def run_statuses(lines: Sequence[dict]) -> list[str]:
    """The `payload.status` of every `run_upsert` line, in order, each run of repeats folded into one."""
    collapsed: list[str] = []
    for line in lines:
        if line.get("event") != "run_upsert":
            continue
        status = (line.get("payload") or {}).get("status")
        if not collapsed or collapsed[-1] != status:
            collapsed.append(status)
    return collapsed


def is_subsequence(needle: Sequence[str], haystack: Sequence[str]) -> bool:
    """Whether `needle`'s items appear in `haystack` in that order, not necessarily next to each other."""
    remaining = iter(haystack)
    return all(any(item == candidate for candidate in remaining) for item in needle)


def strictly_increasing_from_one(values: Sequence[object]) -> bool:
    """Whether `values` is non-empty, all integers, the first at least 1, each greater than the one before."""
    if not values or not all(type(value) is int for value in values) or values[0] < 1:
        return False
    return all(later > earlier for earlier, later in zip(values, values[1:], strict=False))


def last_seqs(events: Sequence[dict]) -> dict[str, int]:
    """The highest `seq` of each run among `events`, by run id."""
    last: dict[str, int] = {}
    for event in events:
        last[event["run_id"]] = max(last.get(event["run_id"], 0), event["seq"])
    return last


def read_until_seqs(follower: Follower, last: Mapping[str, int]) -> None:
    """Read `follower`'s lines until, for each run of `last`, the latest line of that run read so far has a `seq` of
    at least its value. A follower that stops printing raises `RecordingError` (`Follower.next_line`)."""
    seen: dict[str, int] = {}

    def note(line: dict) -> None:
        if "run_id" in line:
            seen[line["run_id"]] = line.get("seq", 0)

    for line in follower.lines:
        note(line)
    while any(seen.get(run_id, 0) < seq for run_id, seq in last.items()):
        note(follower.next_line())


def detached_milestone_pause_resume_failures(value: dict) -> list[str]:
    """Every check of `detached_milestone_pause_resume` the recording fails; empty when it passed."""
    cards = value["cards"]
    detach, held, pause, handled, stopped, resume, once = value["commands"]
    observed = value["observed"]
    run_id = data_of(detach).get("run_id")
    failures = clause(answered_ok(detach) and data_of(detach).get("detached") is True, f"detach: {printed(detach)}, expected detached")
    failures += hello_failures(value, observed.get("runs_dir"))
    lease = (data_of(held).get("control") or {}).get("lease") or {}
    failures += clause(
        run_status(held) == "started" and lease.get("live") is True,
        f"held: run {run_status(held)!r} with lease {lease}, expected started with a live lease",
    )
    failures += control_failures(pause, run_id, "pause")
    failures += handled_failures(handled, "pause")
    report = observed.get("report") or {}
    parked = report.get("data") or {}
    expected_stop = [{"story": cards["A"], "subtask": cards["a1"], "before_phase": "review"}]
    failures += clause(
        report.get("ok") is True
        and parked.get("paused") is True
        and parked.get("run_id") == run_id
        and parked.get("resume") == f"am resume {run_id}"
        and not set(PARKED_NEVER) & set(parked)
        and cards["a1"] not in (parked.get("completed") or [])
        and parked.get("stopped") == expected_stop
        and run_status(stopped) == "stopped",
        f"parked: report {report} and status {run_status(stopped)!r}, expected paused before a1's review, stopped",
    )
    failures += resumed_failures(resume, run_id, cards["a1"], [cards["A"], cards["B"], cards["C"]])
    final = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    rows = [(row.get("id"), row.get("lease")) for row in data_of(value["listing"]).get("runs") or []]
    failures += clause(final == "done" and rows == [(run_id, None)], f"final: status {final!r} and listing {rows}, expected done, no lease")
    lines = (value["streams"][0].get("lines") or [])[1:] if value["streams"] else []
    ok = (
        lines == data_of(once).get("events")
        and strictly_increasing_from_one([line.get("seq") for line in lines])
        and is_subsequence(LIVES, run_statuses(lines))
    )
    failures += clause(
        ok, f"one stream: statuses {run_statuses(lines)}, expected the once read's events, seq increasing, {list(LIVES)} in order"
    )
    failures += clause(observed.get("interrupt") == CLEAN_EXIT, f"interrupt: {observed.get('interrupt')}, expected {CLEAN_EXIT}")
    return failures


def detached_milestone_pause_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone detached with a1's implement held, follow it, pause it, let it park, resume it in the
    foreground, read the follower to the end and end it with `SIGINT`; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    before = board_state(sandbox), git_state(sandbox)
    detach = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--detach"), switches=holds.switches)
    run_id, pid = run_id_of(detach), detached_pid(detach)
    report_path = run_dir(sandbox, run_id) / REPORT_NAME
    follower = None
    try:
        holds.wait_held(cards["a1"], HELD)
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        follower = Follower(sandbox, pin, target=(run_id,))
        follower.next_line()
        pause = run_am(sandbox, pin, "pause", run_id, "--repo-dir", root)
        wait_until(lambda: control_handled(sandbox, pin, run_id, "pause"), "the detached run to apply the pause")
        handled = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        holds.release_all()
        wait_file(report_path, "the paused run's report.json")
        wait_until(lambda: lease_released(sandbox, pin, run_id), "the detached run to release its lease")
        stopped = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
        once = run_am(sandbox, pin, "watch", run_id)
        read_until_seqs(follower, last_seqs(ok_data(once)["events"]))
        interrupt = follower.interrupt()
    except BaseException:
        stop_group(pid)
        raise
    finally:
        holds.release_all()
        if follower is not None:
            follower.stop()
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [detach, held, pause, handled, stopped, resume, once],
        "streams": [{"argv": follower.argv, "lines": follower.lines}],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"report": read_json(report_path), "runs_dir": str(runs_folder(sandbox)), "interrupt": interrupt},
    }
    return checked(body, detached_milestone_pause_resume_failures)


CASES = (
    MilestoneCase(
        "detached_milestone_pause_resume",
        runs="am run --milestone --detach with a1's implement held; am watch RUN --follow once held; pause; release; "
        "am resume --verify; am watch RUN; SIGINT to the follower",
        leaves="the hello; started and live while held; the pause handled; report.json paused before a1's review, stopped; "
        "resumed to done with A, B, C merged; the stream equal to am watch, seq increasing, started, stopped, started, done; "
        "the follower exits 0 with no stderr",
        scenario=detached_milestone_pause_resume,
        check=detached_milestone_pause_resume_failures,
    ),
)
"""The family's case."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""The case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""The case's check, by name: every way a whole recording departs from what the run must leave behind."""
