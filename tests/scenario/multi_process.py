"""The `multi_*` scenario family: several `am` processes on one repository and one store.

Re-expresses `tests/e2e/test_multi_process.py` of the pinned `am`. A run pointed at a missing repository is refused
through the console entry `uv run` starts; a live milestone's claims refuse a card run and a resume from other
processes; two milestones on different prefixes run at once and stay apart; a second milestone on a prefix in use is
refused by its integration branch; a killed milestone's lease is taken over by `am resume`. The held cases hold only
a1's `implement` and are recorded plainly; the two-process case is recorded in the lane and board form. It also holds
what `store_contention.py` shares: the argv of `am`'s tests, two milestones started at once, and their common checks.
"""

import os
from collections.abc import Mapping, Sequence

from tests.scenario.detached_board_pause_resume import STORY_ORDER, build_two_milestone_board
from tests.scenario.detached_run import HELD, clause
from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    kill_am,
    launches_by_card,
    milestone_args,
    ok_data,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import board_form, lane_form, phases_meet
from tests.scenario.milestone_run import (
    MilestoneCase,
    all_done,
    board_statuses,
    checked,
    contained,
    lane_order_failures,
    listed_run,
    main_unmoved,
    properties_failures,
    recorded_runs,
    run_id_of,
    run_properties,
    short_of,
    sides,
)
from tests.scenario.parallel_milestone import arrived, rendezvous_switches
from tests.scenario.sandbox import Sandbox, add_card
from tests.scenario.story_run import build_board

PREFIX = "m10"
"""The branch prefix of every single-prefix case, as `am`'s test gives it."""

FIRST_PREFIX = "m10a"
"""The branch prefix of the first of two milestones run at once."""

SECOND_PREFIX = "m10b"
"""The branch prefix of the second of two milestones run at once."""

CONSOLE_PREFIX = "m1"
"""The branch prefix of the console-seam run refused for its repository."""

SOME_CARD = "0123abcd-4567-89ef-0123-456789abcdef"
"""A card id shaped like `brd`'s, which the refused console-seam run names (`am`'s `SOME_CARD`)."""

SOME_VERIFY = "test -n am-a6-console-seam"
"""The console-seam run's `--verify`, which never runs (`am`'s `SOME_VERIFY`)."""

MISSING_REPO = "no-such-repo"
"""The folder, in the sandbox's repository, the console-seam commands name and nothing creates."""

REPO_DIR_TITLE = "Milestone 1"
"""The one card of `multi_repo_dir_refused`'s board: no command uses it."""

ARRIVALS = 4
"""How many implement rendezvous markers two two-story milestones leave."""

MEET_PHASE = "implement"
"""The phase the two milestones' first subtasks must be inside at once."""

FIRST_DONE = ("first", "A", "B", "a1", "b1")
"""First's cards on the two-milestone board."""

SECOND_OPEN = ("second", "C", "D", "c1", "d1")
"""Second's cards on the two-milestone board, which the refused milestone must leave not done."""


def card_args(sandbox: Sandbox, card: str, prefix: str) -> tuple[str, ...]:
    """`am run --card` as `am`'s tests run it (`_common`): the sandbox's repository, base `main`, `prefix`, `VERIFY`."""
    return (
        "run", "--card", card, "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", prefix,
        "--verify", VERIFY,
    )


def resume_args(sandbox: Sandbox, run_id: str) -> tuple[str, ...]:
    """`am resume <run_id>` on the sandbox's repository with `VERIFY`."""
    return ("resume", run_id, "--repo-dir", str(sandbox.root), "--verify", VERIFY)


def multi_milestone_args(sandbox: Sandbox, milestone: str, prefix: str) -> tuple[str, ...]:
    """`am run --milestone` as `am`'s `_milestone_argv`: under `prefix`, one slot, `--isolation none`."""
    return milestone_args(sandbox, milestone, "--max-concurrent", "1", "--isolation", "none", prefix=prefix)


def in_group(pid: object, group: int) -> bool:
    """Whether `pid` is an int whose process is in the process group `group`; a pid that is gone counts as false."""
    if type(pid) is not int:
        return False
    try:
        return os.getpgid(pid) == group
    except ProcessLookupError:
        return False


def lease_pid(entry: dict) -> object:
    """The `control.lease.pid` of an `am status` command entry; None when it has none."""
    return ((data_of(entry).get("control") or {}).get("lease") or {}).get("pid")


def error_message(entry: dict) -> str:
    """The `error.message` of a command entry's failed envelope; `""` when it has none."""
    error = (entry["envelope"] or {}).get("error")
    return str(error.get("message", "")) if isinstance(error, dict) else ""


def listed_ids(value: dict) -> list:
    """The run ids the body's final `am runs` lists, in its order."""
    return [row.get("id") for row in data_of(value["listing"]).get("runs") or [] if isinstance(row, dict)]


def run_two_at_once(sandbox: Sandbox, pin: Pin, argvs: Sequence[Sequence[str]]) -> list[dict]:
    """Start every argv with `start_am` at once, each with an implement rendezvous of 2, finish them in order, and
    return their command entries; on any failure every child still running has its group killed and is reaped."""
    switches = rendezvous_switches(sandbox, 2)
    processes = []
    try:
        for argv in argvs:
            processes.append(start_am(sandbox, pin, *argv, switches=switches))
        return [finish_am(process, argv) for process, argv in zip(processes, argvs, strict=True)]
    finally:
        for process in processes:
            if process.poll() is None:
                stop_group(process.pid)
                process.communicate()


def two_run_ids(commands: Sequence[dict]) -> list[str]:
    """The `data.run_id` of each command, in order; one missing, or two equal, raises `RecordingError`."""
    run_ids = [run_id_of(entry) for entry in commands]
    if len(set(run_ids)) != len(run_ids):
        raise RecordingError(f"the milestones answered one run id, {run_ids}, expected one each")
    return run_ids


def formed_two(body: dict, cards: Mapping[str, str], run_ids: Sequence[str]) -> dict:
    """`body` in the lane form over the two-milestone board's four stories, then the board form in `run_ids`' order."""
    return board_form(lane_form(body, [cards[name] for name in STORY_ORDER]), run_ids)


def two_runs_failures(value: dict) -> list[str]:
    """The clauses every two-milestone case shares: the lane form, both runs done with two run ids, four rendezvous
    markers, every card done, `main` unmoved."""
    first, second = value["commands"][:2]
    run_ids = [data_of(entry).get("run_id") for entry in (first, second)]
    done = all(answered_ok(entry) and data_of(entry).get("done") is True for entry in (first, second))
    failures = lane_order_failures(value)
    failures += clause(
        done and run_ids[0] != run_ids[1], f"runs: {printed(first)} and {printed(second)}, expected both exit 0, ok, done, two run ids"
    )
    failures += clause(
        value["observed"].get("arrived") == ARRIVALS, f"rendezvous: {value['observed'].get('arrived')!r} markers, expected {ARRIVALS}"
    )
    failures += all_done(value)
    failures += main_unmoved(value)
    return failures


def _ends_in(names: Sequence[str], card: str) -> list[str]:
    short = short_of(card)
    return [name for name in names if isinstance(name, str) and name.endswith(short)]


def multi_repo_dir_refused_failures(value: dict) -> list[str]:
    """Every check of `multi_repo_dir_refused` the recording fails; empty when it passed."""
    runs_entry, run_entry = value["commands"]
    changes = value["git"]["changes"]
    listing = value["listing"]
    failures = clause(
        refused_as(runs_entry, "RepoDirError"), f"runs refused: {printed(runs_entry)}, expected exit 3 refused as RepoDirError"
    )
    failures += clause(
        refused_as(run_entry, "RepoDirError"), f"run refused: {printed(run_entry)}, expected exit 3 with a RepoDirError envelope"
    )
    nothing = (
        answered_ok(listing)
        and data_of(listing).get("runs") == []
        and value["runs"] == []
        and value["board"]["changes"] == []
        and not changes["created"]
        and not changes["deleted"]
        and not changes["moved"]
    )
    failures += clause(
        nothing,
        f"nothing written: listing {printed(listing)}, {len(value['runs'])} runs, board changes {value['board']['changes']}, "
        f"git changes {changes}, expected none",
    )
    return failures


def multi_claimed_card_refused_failures(value: dict) -> list[str]:
    """Every check of `multi_claimed_card_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, claimed, live, status, after = value["commands"]
    run_id = live["argv"][1] if len(live["argv"]) > 1 else None
    message = error_message(claimed)
    between = value["observed"].get("between") or {}
    failures = clause(
        refused_as(claimed, "ClaimedError") and f"card {cards['a2']} is" in message and str(run_id) in message,
        f"claimed: {printed(claimed)}, expected exit 3 refused as ClaimedError naming card a2 and run {run_id}",
    )
    failures += clause(listed_ids(value) == [run_id], f"no second run: listed {listed_ids(value)}, expected only {run_id}")
    stray = _ends_in(between.get("branches") or [], cards["a2"]) + _ends_in(between.get("worktrees") or [], cards["a2"])
    failures += clause(not stray, f"no a2 worktree: {stray} while a1 was held, expected no branch or worktree of a2")
    failures += clause(refused_as(live, "RunIsLiveError"), f"live: {printed(live)}, expected exit 3 refused as RunIsLiveError")
    held = data_of(status)
    control = held.get("control") or {}
    shown = (
        (held.get("run") or {}).get("status") == "started"
        and (control.get("lease") or {}).get("live") is True
        and f"card:{cards['a2']}" in (control.get("claims") or [])
        and value["observed"].get("lease_in_group") is True
    )
    failures += clause(
        shown,
        f"live status: {printed(status)} with lease_in_group {value['observed'].get('lease_in_group')!r}, "
        "expected started, a live lease of the started child's group, card a2 claimed",
    )
    finished = data_of(first)
    failures += clause(
        answered_ok(first)
        and finished.get("done") is True
        and finished.get("run_id") == run_id
        and (finished.get("integrated") or {}).get("branch") == f"{PREFIX}-integrate",
        f"finished: {printed(first)}, expected exit 0, done, run {run_id}, integrated on {PREFIX}-integrate",
    )
    ended = data_of(after)
    failures += clause(
        (ended.get("run") or {}).get("status") == "done" and (ended.get("control") or {}).get("claims") == [],
        f"released: {printed(after)}, expected done with no claims",
    )
    failures += all_done(value)
    failures += main_unmoved(value)
    return failures


def _meet_failures(value: dict) -> list[str]:
    held = value["observed"].get("properties")
    first = held[0] if isinstance(held, list) and held and isinstance(held[0], dict) else {}
    return clause("implements_meet" in first, f"properties[0]: {first}, expected implements_meet among first's properties")


def multi_two_prefixes_failures(value: dict) -> list[str]:
    """Every check of `multi_two_prefixes` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second = (data_of(entry) for entry in value["commands"])
    first_merged = (first.get("integrated") or {}, [cards["A"], cards["B"]], f"{FIRST_PREFIX}-integrate")
    second_merged = (second.get("integrated") or {}, [cards["C"], cards["D"]], f"{SECOND_PREFIX}-integrate")
    failures = two_runs_failures(value)
    failures += clause(
        first.get("completed") == [cards["a1"], cards["b1"]] and second.get("completed") == [cards["c1"], cards["d1"]],
        f"completed: first {first.get('completed')}, second {second.get('completed')}, expected a1, b1 and c1, d1",
    )
    failures += clause(
        all(
            integrated.get("branch") == branch and integrated.get("merged") == merged
            for integrated, merged, branch in (first_merged, second_merged)
        ),
        f"integrated: first {first_merged[0]}, second {second_merged[0]}, expected A, B on {FIRST_PREFIX}-integrate and C, D on "
        f"{SECOND_PREFIX}-integrate",
    )
    pairs = [
        *((name, f"{FIRST_PREFIX}-integrate", name in ("a1", "b1")) for name in ("a1", "b1", "c1", "d1")),
        *((name, f"{SECOND_PREFIX}-integrate", name in ("c1", "d1")) for name in ("a1", "b1", "c1", "d1")),
    ]
    failures += [f"apart: {failure}" for failure in contained(value, pairs)]
    branches = value["git"]["after"]["branches"]
    expected = {f"{FIRST_PREFIX}-integrate", f"{SECOND_PREFIX}-integrate"}
    failures += clause(expected <= set(branches), f"branches: {sorted(branches)}, expected both {sorted(expected)}")
    failures += properties_failures(value)
    failures += _meet_failures(value)
    return failures


def multi_prefix_in_use_refused_failures(value: dict) -> list[str]:
    """Every check of `multi_prefix_in_use_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second = value["commands"]
    finished = data_of(first)
    run_id = finished.get("run_id")
    message = error_message(second)
    failures = clause(
        refused_as(second, "ClaimedError") and f"branch {PREFIX}-integrate is" in message and str(run_id) in message,
        f"claimed: {printed(second)}, expected exit 3 refused as ClaimedError naming branch {PREFIX}-integrate and run {run_id}",
    )
    failures += clause(listed_ids(value) == [run_id], f"no second run: listed {listed_ids(value)}, expected only {run_id}")
    names = [*(value["observed"].get("between") or []), *value["git"]["after"]["branches"]]
    stray = _ends_in(names, cards["c1"]) + _ends_in(names, cards["d1"])
    failures += clause(not stray, f"nothing of second: branches {stray}, expected none of c1 or d1")
    failures += clause(
        answered_ok(first) and finished.get("done") is True and (finished.get("integrated") or {}).get("branch") == f"{PREFIX}-integrate",
        f"finished: {printed(first)}, expected exit 0, done, integrated on {PREFIX}-integrate",
    )
    statuses = board_statuses(value["board"]["after"], cards)
    failures += clause(
        all(statuses[name] == "done" for name in FIRST_DONE) and all(statuses[name] != "done" for name in SECOND_OPEN),
        f"board: {statuses}, expected first, A, B, a1, b1 done and second, C, D, c1, d1 not",
    )
    failures += main_unmoved(value)
    return failures


def multi_resume_takes_over_failures(value: dict) -> list[str]:
    """Every check of `multi_resume_takes_over` the recording fails; empty when it passed."""
    killed, held, resumed, after = value["commands"]
    run_id = resumed["argv"][1] if len(resumed["argv"]) > 1 else None
    held_data, done, ended = data_of(held), data_of(resumed), data_of(after)
    lease = (held_data.get("control") or {}).get("lease") or {}
    failures = clause(
        killed["exit_code"] == -9 and killed["envelope"] is None, f"killed: {printed(killed)}, expected exit -9 and no envelope"
    )
    failures += clause(
        (held_data.get("run") or {}).get("status") == "started"
        and lease.get("live") is True
        and value["observed"].get("stand_in_apart") is True,
        f"held: {printed(held)} with stand_in_apart {value['observed'].get('stand_in_apart')!r}, "
        "expected started, a live lease, the stand-in outside the child's group",
    )
    took_over = (done.get("took_over") or {}).get("pid")
    failures += clause(
        answered_ok(resumed)
        and done.get("done") is True
        and done.get("resumed") is True
        and done.get("run_id") == run_id
        and lease.get("pid") is not None
        and took_over == lease.get("pid"),
        f"resumed: {printed(resumed)}, expected exit 0, done, resumed, run {run_id}, the held lease's pid {lease.get('pid')!r} taken over",
    )
    failures += clause(
        (ended.get("run") or {}).get("status") == "done" and (ended.get("control") or {}).get("claims") == [],
        f"released: {printed(after)}, expected done with no claims",
    )
    failures += all_done(value)
    failures += main_unmoved(value)
    return failures


def multi_repo_dir_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run `am runs` and a console-seam `am run --card` on a repository that does not exist; return the body."""
    cards = {"milestone": add_card(sandbox, REPO_DIR_TITLE)}
    missing = str(sandbox.root / MISSING_REPO)
    before = board_state(sandbox), git_state(sandbox)
    runs = run_am(sandbox, pin, "runs", "--repo-dir", missing)
    run = run_am(
        sandbox, pin, "run", "--card", SOME_CARD, "--repo-dir", missing, "--branch-prefix", CONSOLE_PREFIX, "--verify", SOME_VERIFY,
        "--isolation", "none",
    )
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [runs, run],
        "streams": [],
        "runs": [],
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {},
    }
    return checked(body, multi_repo_dir_refused_failures)


def _stopped(process) -> None:
    if process.poll() is None:
        stop_group(process.pid)
        process.communicate()


def multi_claimed_card_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone with a1's implement held; while held, try a2 as a card run, resume the run and read its status
    from other processes; release; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    args = multi_milestone_args(sandbox, cards["milestone"], PREFIX)
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], HELD)
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        claimed = run_am(sandbox, pin, *card_args(sandbox, cards["a2"], PREFIX))
        state = git_state(sandbox)
        between = {"branches": sorted(state["branches"]), "worktrees": [tree["path"] for tree in state["worktrees"]]}
        live = run_am(sandbox, pin, *resume_args(sandbox, run_id))
        status = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        lease_in_group = in_group(lease_pid(status), process.pid)
        holds.release(cards["a1"], HELD)
        first = finish_am(process, args)
    finally:
        _stopped(process)
        holds.release_all()
    after = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, claimed, live, status, after],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "between": between, "lease_in_group": lease_in_group},
    }
    return checked(body, multi_claimed_card_refused_failures)


def multi_two_prefixes(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two milestones at once, under `m10a` and `m10b`, one slot each, with an implement rendezvous of 2;
    return the body in the lane and board form."""
    cards = build_two_milestone_board(sandbox)
    argvs = [multi_milestone_args(sandbox, cards["first"], FIRST_PREFIX), multi_milestone_args(sandbox, cards["second"], SECOND_PREFIX)]
    before = board_state(sandbox), git_state(sandbox)
    commands = run_two_at_once(sandbox, pin, argvs)
    run_ids = two_run_ids(commands)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    first_status, second_status = (ok_data(run["reads"]["status"]) for run in runs)
    properties = run_properties(runs, {})
    properties[0]["implements_meet"] = phases_meet(first_status, cards["a1"], second_status, cards["c1"], MEET_PHASE)
    body = {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in run_ids],
            "arrived": arrived(sandbox),
            "properties": properties,
        },
    }
    return checked(formed_two(body, cards, run_ids), multi_two_prefixes_failures)


def multi_prefix_in_use_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run first's milestone under `m10` with a1's implement held; while held, run second's under `m10` to its end;
    release; return the body."""
    cards = build_two_milestone_board(sandbox)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    args = multi_milestone_args(sandbox, cards["first"], PREFIX)
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], HELD)
        wait_until(lambda: listed_run(sandbox, pin), "first's run to be listed")
        refused = run_am(sandbox, pin, *multi_milestone_args(sandbox, cards["second"], PREFIX))
        between = sorted(git_state(sandbox)["branches"])
        holds.release(cards["a1"], HELD)
        first = finish_am(process, args)
    finally:
        _stopped(process)
        holds.release_all()
    run_id = run_id_of(first)
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, refused],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "between": between},
    }
    return checked(body, multi_prefix_in_use_refused_failures)


def multi_resume_takes_over(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone with a1's implement held; read its status, `SIGKILL` `am`, kill the orphaned stand-in by the
    pid it wrote, release, resume; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    args = multi_milestone_args(sandbox, cards["milestone"], PREFIX)
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], HELD)
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        stand_in = holds.wait_held(cards["a1"], HELD)
        stand_in_apart = not in_group(stand_in, process.pid)
        killed = kill_am(process, args)
        stop_group(stand_in)
        holds.release(cards["a1"], HELD)
    finally:
        _stopped(process)
        holds.release_all()
    resumed = run_am(sandbox, pin, *resume_args(sandbox, run_id))
    after = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [killed, held, resumed, after],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "stand_in_apart": stand_in_apart},
    }
    return checked(body, multi_resume_takes_over_failures)


CASES = (
    MilestoneCase(
        "multi_repo_dir_refused",
        runs="am runs --repo-dir <missing>; am run --card SOME_CARD --repo-dir <missing> --branch-prefix m1 --verify "
        "'test -n am-a6-console-seam' --isolation none",
        leaves="both refused at exit 3 as RepoDirError, the run's an envelope; no run, no board change, no branch",
        scenario=multi_repo_dir_refused,
        check=multi_repo_dir_refused_failures,
    ),
    MilestoneCase(
        "multi_claimed_card_refused",
        runs="am run --milestone (m10, one slot, --isolation none) held in a1's implement; am run --card a2, am resume and "
        "am status from other processes; released",
        leaves="a2 refused as ClaimedError naming the run, no a2 worktree; the resume refused as RunIsLiveError; started with a "
        "live lease of the child's group claiming a2; then done on m10-integrate with no claims",
        scenario=multi_claimed_card_refused,
        check=multi_claimed_card_refused_failures,
    ),
    MilestoneCase(
        "multi_two_prefixes",
        runs="two am run --milestone at once, m10a and m10b, one slot each, an implement rendezvous of 2",
        leaves="both done; a1, b1 merged into m10a-integrate only and c1, d1 into m10b-integrate only; four markers; every "
        "card done; implements meet; lane and board form",
        scenario=multi_two_prefixes,
        check=multi_two_prefixes_failures,
    ),
    MilestoneCase(
        "multi_prefix_in_use_refused",
        runs="first's am run --milestone (m10) held in a1's implement; second's am run --milestone (m10); released",
        leaves="second refused as ClaimedError naming branch m10-integrate and first's run; no branch of c1 or d1; first done; "
        "second's cards not done",
        scenario=multi_prefix_in_use_refused,
        check=multi_prefix_in_use_refused_failures,
    ),
    MilestoneCase(
        "multi_resume_takes_over",
        runs="am run --milestone (m10) held in a1's implement; SIGKILL; the orphaned stand-in killed; am resume --verify",
        leaves="killed at -9 with no envelope; the resume done, resumed, the held lease's pid taken over; no claims left; every "
        "card done",
        scenario=multi_resume_takes_over,
        check=multi_resume_takes_over_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
