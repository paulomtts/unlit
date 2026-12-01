"""The `timeout_killed_and_resumed` scenario: a harness past its timeout is killed, and a resume keeps the timeout.

Re-expresses `tests/e2e/test_harness_timeout.py` of the pinned `am`, on its milestone board. `am`'s test passes 2 s
through the Python API, below the CLI's 60 s floor; here the command passes `--harness-timeout 60`. a1's `explore` is
held by a targeted hold (120 s) that nothing releases, so the timeout kills the stand-in first; the resume is given the
same hold, so its `explore` is held and killed again. About two minutes a pass. Recorded plainly.
"""

from tests.scenario.detached_run import clause
from tests.scenario.drive import VERIFY, Holds, Pin, board_state, data_of, git_state, milestone_args, ok_data, printed, run_am
from tests.scenario.fake_claude import HOLD_AT_TIMEOUT
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import build_board

HARNESS_TIMEOUT = "60"
"""The run's harness timeout in seconds: the CLI's floor (pin `cli.py` l. 1824, 1852)."""

TIMEOUT_SECONDS = 60.0
"""The same timeout as `am` records it in a dispatch and in the run's config."""

HELD_PHASE = "explore"
"""The phase a1 is held in, never released while a run is live."""


def explore_phase(status_data: dict, card: str) -> dict:
    """Subtask `card`'s `explore` phase in `am status`'s data; `{}` when it has none."""
    return next(
        (
            phase
            for story in status_data.get("stories") or []
            for node in story.get("subtasks") or []
            if node.get("card_id") == card
            for phase in node.get("phases") or []
            if phase.get("name") == HELD_PHASE
        ),
        {},
    )


def killed(phase: dict) -> list[bool]:
    """For each attempt of `phase`, whether its raw `duration` is at least the timeout and below the stand-in's own
    give-up (`fake_claude.HOLD_AT_TIMEOUT`): killed by the timeout, not ended by the hold."""
    return [
        type(attempt.get("duration")) in (int, float) and TIMEOUT_SECONDS <= attempt["duration"] < HOLD_AT_TIMEOUT
        for attempt in phase.get("attempts") or []
    ]


def timeout_killed_and_resumed_failures(value: dict) -> list[str]:
    """Every check of `timeout_killed_and_resumed` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, first_status, resume = value["commands"]
    observed = value["observed"]
    stopped, resumed = data_of(first), data_of(resume)
    failures = clause(
        first["exit_code"] == 1
        and stopped.get("escalated") is True
        and (stopped.get("subtask"), stopped.get("failed_phase")) == (cards["a1"], HELD_PHASE)
        and observed.get("held_first") is True,
        f"first: {printed(first)}, held {observed.get('held_first')!r}, expected exit 1 escalated at a1's held explore",
    )
    first_life = explore_phase(data_of(first_status), cards["a1"]).get("attempts") or []
    failures += clause(len(first_life) == 1, f"first life: a1's explore has {len(first_life)} attempts after the first run, expected 1")
    failures += clause(
        resume["exit_code"] == 1 and resumed.get("escalated") is True and resumed.get("resumed") is True,
        f"resumed: {printed(resume)}, expected exit 1, escalated and resumed",
    )
    phase = explore_phase(data_of(value["runs"][0]["reads"]["status"]), cards["a1"]) if value["runs"] else {}
    shown = [
        (attempt.get("n"), attempt.get("status"), attempt.get("exit_code"), (attempt.get("dispatch") or {}).get("timeout"))
        for attempt in phase.get("attempts") or []
    ]
    expected = [(1, "harness_error", None, TIMEOUT_SECONDS), (2, "harness_error", None, TIMEOUT_SECONDS)]
    failures += clause(
        phase.get("status") == "failed" and shown == expected and observed.get("killed") == [True, True],
        f"attempts: explore {phase.get('status')!r} with {shown}, killed {observed.get('killed')}, expected failed with {expected}",
    )
    failures += clause("timed out" in str(phase.get("detail")), f"detail: {phase.get('detail')!r}, expected it to say timed out")
    events = (data_of(value["runs"][0]["reads"]["events"]).get("events") or []) if value["runs"] else []
    upserts = [event for event in events if event.get("event") == "run_upsert"]
    timeouts = [((event.get("payload") or {}).get("config") or {}).get("harness_timeout") for event in upserts]
    failures += clause(
        len(timeouts) >= 2 and all(found == TIMEOUT_SECONDS for found in timeouts),
        f"kept: run_upsert harness timeouts {timeouts}, expected {TIMEOUT_SECONDS} in every one, before and after the resume",
    )
    status = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    failures += clause(status == "escalated", f"status: {status!r}, expected 'escalated'")
    return failures


def timeout_killed_and_resumed(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone with `--harness-timeout 60` and a1's explore held, then resume it with the same hold; release
    the hold only at the end; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD_PHASE)])
    before = board_state(sandbox), git_state(sandbox)
    try:
        args = milestone_args(sandbox, cards["milestone"], "--harness-timeout", HARNESS_TIMEOUT)
        first = run_am(sandbox, pin, *args, switches=holds.switches)
        held_first = holds.held(cards["a1"], HELD_PHASE) is not None
        run_id = run_id_of(first)
        first_status = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY, switches=holds.switches)
    finally:
        holds.release_all()
    runs = recorded_runs(sandbox, pin, [run_id])
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, first_status, resume],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"held_first": held_first, "killed": killed(explore_phase(ok_data(runs[0]["reads"]["status"]), cards["a1"]))},
    }
    return checked(body, timeout_killed_and_resumed_failures)


CASES = (
    MilestoneCase(
        "timeout_killed_and_resumed",
        runs="am run --milestone --harness-timeout 60 with a1's explore held and never released; am status; am resume --verify "
        "with the same hold",
        leaves="escalated at a1's explore, one attempt; resumed and escalated again; two harness_error attempts, no exit status, "
        "timeout 60, each killed between 60 and 120 s; the detail says timed out; every run_upsert keeps harness_timeout 60",
        scenario=timeout_killed_and_resumed,
        check=timeout_killed_and_resumed_failures,
    ),
)
"""The family's case."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""The case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""The case's check, by name: every way a whole recording departs from what the run must leave behind."""
