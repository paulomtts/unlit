"""The `live_*` scenario family: a foreground milestone paused, cancelled, or paused and reset after its worktree was
removed, and what `am resume` and a relaunch then do.

Re-expresses `tests/e2e/test_live_control.py` of the pinned `am`, on its two-story board. `am`'s test holds a1's
`plan` with a patched launcher and learns the control was applied from a wrapped `control.apply_pending`, both inside
`am`'s own process. Here the stand-in's targeted hold holds a1's `plan`, `am` runs in the foreground as a command,
`am pause` or `am cancel` sends the control, and `am status` is polled until it is handled. Every case waits, before
the control, until story B is done: in `am`'s test b1 may park anywhere, which would change what each pass records.
The two lanes run at once, so every case is recorded in the lane form.
"""

import shutil
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from tests.scenario.detached_board_pause_resume import story_done
from tests.scenario.detached_pause_resume import control_failures, resumed_failures, run_status
from tests.scenario.detached_run import clause
from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    control_handled,
    data_of,
    finish_am,
    git_state,
    launches_by_card,
    milestone_args,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import lane_form
from tests.scenario.milestone_run import (
    TWO_STORY_ORDER,
    TWO_STORY_TITLES,
    MilestoneCase,
    build_two_story_board,
    checked,
    each_phase,
    lane_order_failures,
    listed_run,
    phase_counts,
    properties_failures,
    recorded_runs,
    run_id_of,
    run_properties,
    sides,
    worktree_of,
)
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import INTEGRATION_BRANCH, PARKED_NEVER, branch_of

HELD_PHASE = "plan"
"""The phase a1 is held in while the control is sent (*live* `HELD_PHASE`)."""

NEVER_CANCELED = ("canceled", "cancelled")
"""Keys a paused run's envelope never holds."""

NEVER_IN_A_CANCEL = ("cancelled", "resume", "paused")
"""Keys a canceled run's envelope never holds."""

RESET_KEYS = frozenset({"run_id", "previous_status", "status", "already_canceled", "cards", "message"})
"""The keys of `am reset`'s data, exactly (pin `cli.py` l. 4444-4535)."""


def build_reset_board(sandbox: Sandbox) -> dict[str, str]:
    """The two-story board, with b1 deleted and added again under B until its id sorts after a1's.

    `am reset` lists its `cards` by card id (pin `store/checkpoints.py` l. 223-227), and ids are random; drawing b1
    again fixes that order. The redraws have no bound, as in `milestone_resume.build_merged_base_board`.
    """
    cards = build_two_story_board(sandbox)
    while cards["b1"] < cards["a1"]:
        brd(sandbox, "delete", cards["b1"])
        cards["b1"] = add_card(sandbox, TWO_STORY_TITLES["b1"], parent=cards["B"])
    return cards


def local_branches(sandbox: Sandbox) -> list[str]:
    """The sandbox repository's local branch names, sorted."""
    return sorted(git_state(sandbox)["branches"])


def subtask_node(entry: dict, card: str) -> dict:
    """The subtask `card` in an `am status` command entry's stories; `{}` when it holds none."""
    stories = data_of(entry).get("stories") or []
    return next((node for story in stories for node in story.get("subtasks") or [] if node.get("card_id") == card), {})


def _merged(data: dict) -> set:
    return set((data.get("integrated") or {}).get("merged") or [])


def _status(sandbox: Sandbox, pin: Pin, run_id: str) -> dict:
    return run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))


def _control_while_held(sandbox: Sandbox, pin: Pin, cards: Mapping[str, str], command: str) -> tuple[str, dict, dict]:
    holds = Holds(sandbox, [(cards["a1"], HELD_PHASE)])
    args = milestone_args(sandbox, cards["milestone"])
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], HELD_PHASE)
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        wait_until(lambda: story_done(sandbox, pin, run_id, cards["B"]), "story B to be done")
        control = run_am(sandbox, pin, command, run_id, "--repo-dir", str(sandbox.root))
        wait_until(lambda: control_handled(sandbox, pin, run_id, command), f"the run to apply the {command}")
        holds.release_all()
        first = finish_am(process, args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    return run_id, control, first


def _formed(
    sandbox: Sandbox,
    pin: Pin,
    cards: dict[str, str],
    before: tuple,
    commands: list[dict],
    run_ids: Sequence[str],
    facts: dict,
    check: Callable[[dict], list[str]],
) -> dict:
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    body = {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {**facts, "properties": run_properties(runs, {})},
    }
    return checked(lane_form(body, [cards[name] for name in TWO_STORY_ORDER]), check)


def live_pause_resume_failures(value: dict) -> list[str]:
    """Every check of `live_pause_resume` the recording fails; empty when it passed."""
    cards = value["cards"]
    pause, first, paused_status, resume, resumed_status = value["commands"]
    observed = value["observed"]
    run_id = value["runs"][0]["run"]
    parked = data_of(first)
    failures = lane_order_failures(value)
    failures += control_failures(pause, run_id, "pause")
    failures += clause(
        first["exit_code"] == 0
        and parked.get("paused") is True
        and parked.get("run_id") == run_id
        and parked.get("resume") == f"am resume {run_id}"
        and not {*NEVER_CANCELED, *PARKED_NEVER} & set(parked)
        and run_status(paused_status) == "stopped"
        and INTEGRATION_BRANCH not in observed["branches_paused"],
        f"parked: {printed(first)}, status {run_status(paused_status)!r}, branches {observed['branches_paused']}, "
        f"expected paused and stopped with no {INTEGRATION_BRANCH}",
    )
    paused_counts = phase_counts(observed["launches_paused"])
    failures += clause(
        paused_counts.get("a1") == each_phase(HELD_PHASE),
        f"held plan ran once: a1's launches {paused_counts.get('a1')}, expected {each_phase(HELD_PHASE)}",
    )
    failures += resumed_failures(resume, run_id, cards["a1"], [cards["A"], cards["B"]])
    failures += clause(
        run_status(resumed_status) == "done" and INTEGRATION_BRANCH in observed["branches"],
        f"resumed: status {run_status(resumed_status)!r}, branches {observed['branches']}, expected done with {INTEGRATION_BRANCH}",
    )
    counts = phase_counts(observed["launches"])
    grew = sorted(
        f"{card}:{phase}" for card, phases in paused_counts.items() for phase, n in phases.items() if counts.get(card, {}).get(phase) != n
    )
    failures += clause(
        counts == {"a1": each_phase(), "b1": each_phase()} and not grew,
        f"nothing twice: launches {counts}, grown since the pause {grew}, expected every phase once for a1 and b1",
    )
    failures += properties_failures(value)
    return failures


def live_cancel_relaunch_failures(value: dict) -> list[str]:
    """Every check of `live_cancel_relaunch` the recording fails; empty when it passed."""
    cards = value["cards"]
    cancel, first, canceled_status, refused, refused_status, relaunch, old_status, _new_status = value["commands"]
    observed = value["observed"]
    run_id = value["runs"][0]["run"]
    canceled = data_of(first)
    failures = lane_order_failures(value)
    failures += control_failures(cancel, run_id, "cancel")
    failures += clause(
        first["exit_code"] == 0
        and canceled.get("canceled") is True
        and canceled.get("run_id") == run_id
        and not {*NEVER_IN_A_CANCEL, *PARKED_NEVER} & set(canceled)
        and run_status(canceled_status) == "canceled"
        and INTEGRATION_BRANCH not in observed["branches_canceled"]
        and phase_counts(observed["launches_canceled"]).get("a1") == each_phase(HELD_PHASE),
        f"canceled: {printed(first)}, status {run_status(canceled_status)!r}, a1's launches "
        f"{phase_counts(observed['launches_canceled']).get('a1')}, expected canceled after a1's plan, no {INTEGRATION_BRANCH}",
    )
    message = str((((refused["envelope"] or {}).get("error")) or {}).get("message") or "")
    failures += clause(
        refused_as(refused, "NotResumableError")
        and "canceled" in message
        and observed["launches_refused"] == observed["launches_canceled"]
        and run_status(refused_status) == "canceled",
        f"refused: {printed(refused)}, status {run_status(refused_status)!r}, expected NotResumableError naming canceled, "
        "nothing launched, still canceled",
    )
    finished = data_of(relaunch)
    relaunched = phase_counts(observed["launches_relaunch"]).get("a1")
    failures += clause(
        answered_ok(relaunch)
        and finished.get("done") is True
        and "escalated" not in finished
        and finished.get("run_id") not in (None, run_id)
        and cards["a1"] in (finished.get("completed") or [])
        and _merged(finished) == {cards["A"], cards["B"]}
        and relaunched == each_phase()
        and run_status(old_status) == "canceled",
        f"relaunched: {printed(relaunch)}, a1's launches {relaunched}, the canceled run {run_status(old_status)!r}, "
        "expected a new run done from explore with A and B merged",
    )
    failures += properties_failures(value)
    return failures


def live_reset_relaunch_failures(value: dict) -> list[str]:
    """Every check of `live_reset_relaunch` the recording fails; empty when it passed."""
    cards = value["cards"]
    _pause, first, paused_status, reset, refused, relaunch, old_status, new_status = value["commands"]
    observed = value["observed"]
    run_id = value["runs"][0]["run"]
    failures = lane_order_failures(value)
    paused_a1 = phase_counts(observed["launches_paused"]).get("a1")
    failures += clause(
        first["exit_code"] == 0
        and data_of(first).get("paused") is True
        and run_status(paused_status) == "stopped"
        and paused_a1 == each_phase(HELD_PHASE),
        f"paused: {printed(first)}, status {run_status(paused_status)!r}, a1's launches {paused_a1}, expected paused after a1's plan",
    )
    removed = {key: observed.get(key) for key in ("worktree_before", "worktree_removed", "branch_kept")}
    failures += clause(all(found is True for found in removed.values()), f"removed: {removed}, expected all true")
    closed = data_of(reset)
    rows = closed.get("cards") or []
    message = f"run {run_id} is canceled; `am resume {run_id}` refuses it, and a relaunch starts its cards from their first phase"
    failures += clause(
        answered_ok(reset)
        and set(closed) == RESET_KEYS
        and closed.get("run_id") == run_id
        and (closed.get("previous_status"), closed.get("status"), closed.get("already_canceled")) == ("stopped", "canceled", False)
        and {"card_id": cards["a1"], "workflow": "task", "open_in": None} in rows
        and all(isinstance(row, dict) and row.get("open_in") is None for row in rows)
        and closed.get("message") == message,
        f"reset: {printed(reset)}, expected run {run_id} canceled from stopped, a1's row, nothing open, and am's message",
    )
    expected_error = {"type": "NotResumableError", "message": f"run {run_id} was canceled; start new work with `am run --milestone`"}
    failures += clause(
        refused["exit_code"] == 3
        and (refused["envelope"] or {}).get("error") == expected_error
        and observed["launches_refused"] == observed["launches_paused"],
        f"refused: {printed(refused)}, expected exit 3 with {expected_error} and nothing launched",
    )
    finished = data_of(relaunch)
    node = subtask_node(new_status, cards["a1"])
    first_phase = (node.get("phases") or [{}])[0]
    relaunched = phase_counts(observed["launches_relaunch"]).get("a1")
    failures += clause(
        answered_ok(relaunch)
        and finished.get("done") is True
        and "escalated" not in finished
        and finished.get("run_id") not in (None, run_id)
        and cards["a1"] in (finished.get("completed") or [])
        and _merged(finished) == {cards["A"], cards["B"]}
        and node.get("status") == "done"
        and (first_phase.get("name"), first_phase.get("status")) == ("worktree", "done")
        and observed.get("worktree_after") is True
        and relaunched == each_phase()
        and run_status(old_status) == "canceled",
        f"relaunched: {printed(relaunch)}, a1 {node.get('status')!r} from {first_phase.get('name')!r}, worktree "
        f"{observed.get('worktree_after')!r}, launches {relaunched}, the reset run {run_status(old_status)!r}, "
        "expected a new run done from worktree, a1's worktree back on its branch, every agent phase once",
    )
    failures += properties_failures(value)
    return failures


def live_pause_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone in the foreground, pause it while a1's plan is held and story B is done, let it park,
    then resume it; return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    root = str(sandbox.root)
    before = board_state(sandbox), git_state(sandbox)
    run_id, pause, first = _control_while_held(sandbox, pin, cards, "pause")
    paused_status = _status(sandbox, pin, run_id)
    facts = {"launches_paused": launches_by_card(sandbox, run_id, cards), "branches_paused": local_branches(sandbox)}
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    resumed_status = _status(sandbox, pin, run_id)
    facts |= {"launches": launches_by_card(sandbox, run_id, cards), "branches": local_branches(sandbox)}
    commands = [pause, first, paused_status, resume, resumed_status]
    return _formed(sandbox, pin, cards, before, commands, [run_id], facts, live_pause_resume_failures)


def live_cancel_relaunch(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone in the foreground, cancel it while a1's plan is held and story B is done, try to
    resume it, then relaunch the milestone; return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    root = str(sandbox.root)
    before = board_state(sandbox), git_state(sandbox)
    run_id, cancel, first = _control_while_held(sandbox, pin, cards, "cancel")
    canceled_status = _status(sandbox, pin, run_id)
    facts = {"launches_canceled": launches_by_card(sandbox, run_id, cards), "branches_canceled": local_branches(sandbox)}
    refused = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    facts["launches_refused"] = launches_by_card(sandbox, run_id, cards)
    refused_status = _status(sandbox, pin, run_id)
    relaunch = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"]))
    new_run = run_id_of(relaunch)
    old_status, new_status = _status(sandbox, pin, run_id), _status(sandbox, pin, new_run)
    facts["launches_relaunch"] = launches_by_card(sandbox, new_run, cards)
    commands = [cancel, first, canceled_status, refused, refused_status, relaunch, old_status, new_status]
    return _formed(sandbox, pin, cards, before, commands, [run_id, new_run], facts, live_cancel_relaunch_failures)


def live_reset_relaunch(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone (b1 drawn after a1) in the foreground, pause it while a1's plan is held and story B is
    done, remove a1's worktree by hand, reset the run, try to resume it, then relaunch the milestone; return the body in
    the lane form."""
    cards = build_reset_board(sandbox)
    root = str(sandbox.root)
    before = board_state(sandbox), git_state(sandbox)
    run_id, pause, first = _control_while_held(sandbox, pin, cards, "pause")
    paused_status = _status(sandbox, pin, run_id)
    facts = {"launches_paused": launches_by_card(sandbox, run_id, cards)}
    state = git_state(sandbox)
    branch = branch_of(state["branches"], cards["a1"])
    tree = worktree_of(state, branch)
    if tree is None:
        raise RecordingError(f"no worktree is on a1's branch {branch!r} after the pause: {state['worktrees']}")
    worktree = Path(tree)
    facts["worktree_before"] = worktree.is_dir()
    shutil.rmtree(worktree)
    facts["worktree_removed"] = not worktree.exists()
    facts["branch_kept"] = branch in git_state(sandbox)["branches"]
    reset = run_am(sandbox, pin, "reset", run_id, "--repo-dir", root)
    refused = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    facts["launches_refused"] = launches_by_card(sandbox, run_id, cards)
    relaunch = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"]))
    new_run = run_id_of(relaunch)
    old_status, new_status = _status(sandbox, pin, run_id), _status(sandbox, pin, new_run)
    facts["launches_relaunch"] = launches_by_card(sandbox, new_run, cards)
    facts["worktree_after"] = worktree.is_dir() and git(sandbox.env, worktree, "rev-parse", "--abbrev-ref", "HEAD").strip() == branch
    commands = [pause, first, paused_status, reset, refused, relaunch, old_status, new_status]
    return _formed(sandbox, pin, cards, before, commands, [run_id, new_run], facts, live_reset_relaunch_failures)


CASES = (
    MilestoneCase(
        "live_pause_resume",
        runs="am run --milestone (foreground) with a1's plan held; once story B is done, am pause; release; am resume --verify",
        leaves="parked: exit 0, paused, stopped, no m3-integrate, a1's explore to plan once; resumed: done, A and B merged, "
        "m3-integrate made; every agent phase of a1 and b1 exactly once over both lives; lane form",
        scenario=live_pause_resume,
        check=live_pause_resume_failures,
    ),
    MilestoneCase(
        "live_cancel_relaunch",
        runs="am run --milestone (foreground) with a1's plan held; once story B is done, am cancel; release; am resume --verify; "
        "am run --milestone again",
        leaves="canceled: exit 0, no resume hint, canceled, no m3-integrate; the resume refused at exit 3 (NotResumableError), "
        "nothing launched; a new run done from a1's explore, A and B merged; the canceled run still canceled; lane form",
        scenario=live_cancel_relaunch,
        check=live_cancel_relaunch_failures,
    ),
    MilestoneCase(
        "live_reset_relaunch",
        runs="b1 drawn after a1; am run --milestone (foreground) with a1's plan held; once story B is done, am pause; release; "
        "a1's worktree removed; am reset; am resume --verify; am run --milestone again",
        leaves="paused; the branch kept; reset: canceled from stopped, a1's row, nothing open, am's message; the resume refused "
        "with am's exact error; a new run done, a1 from worktree, its worktree back on its branch; lane form",
        scenario=live_reset_relaunch,
        check=live_reset_relaunch_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
