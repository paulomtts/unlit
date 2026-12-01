"""The control commands' contract: `contract_resume`, `contract_pause`, `contract_cancel` and `contract_reset`.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `resume`, `pause`, `cancel`
and `reset`. The states `am`'s tests plant in its store are made here by command: a done card run (D), a canceled one
(C, canceled while held), a killed one (K, `started` with a dead lease), a done milestone run (MD), a live one (L,
held), and a run resumed after a kill and canceled mid-phase (Q). `pause` and `cancel` share one shape, recorded twice
so each command's replay is its own. A run left `started` is a fact of the recording, not a failure.
"""

from functools import partial

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    HELD,
    MILESTONE_AGENT_PHASES,
    MILESTONE_BOARD,
    TASK_AGENT_PHASES,
    Log,
    Row,
    add_cards,
    answered,
    canceled_card_run,
    contract_body,
    contract_card_args,
    contract_failures,
    done_card_run,
    done_milestone_run,
    entry_of,
    expects_of,
    held_card_run,
    help_text,
    hold_while,
    killed_card_run,
    missing_dir,
    numbered,
    probed,
    refusal,
    resume_argv,
    stopped,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import VERIFY, VERIFY_VARIABLE, Pin, board_state, data_of, finish_am, git_state, printed
from tests.scenario.masking import DEAD_LEASE, DEAD_LEASE_PLACEHOLDER
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs
from tests.scenario.multi_process import error_message
from tests.scenario.sandbox import Sandbox

ISOLATIONS = ("bwrap", "unshare", "auto", "bogus")
"""`test_resume_isolation_accepts_only_none`'s values: each is run as `am resume D --repo-dir <root> --isolation <v>`."""

RESUME_TIMEOUTS = ((("59",), ()), (("bogus=600",), MILESTONE_AGENT_PHASES), (("600", "900"), ()), (("nan",), ()))
"""`test_resume_refuses_a_bad_harness_timeout_with_exit_2_and_loads_nothing`'s table, `(values, phases the error
lists)`: each is run as `am resume D --repo-dir <root>` with one `--harness-timeout=<value>` per value."""

CLAIMED_BY_LIVE = refusal("ClaimedError", "card {s3} is being driven by run {L}")
"""What resuming K is refused with while L holds s3."""

RESUME_ROWS = (
    Row("help", ("resume", "--help"), help_text("recorded suite is used", "--verify", absent=("--engine", "verify-from-env"))),
    Row("unknown-run", ("resume", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
    Row("done-card-run", ("resume", "{D}", "--repo-dir", "{root}"), refusal("NotResumableError", "no work in flight", "done")),
    Row("repo-dir-missing", ("resume", "{D}", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing")),
    Row(
        "done-milestone-run",
        ("resume", "{MD}", "--repo-dir", "{root}"),
        refusal("NotResumableError", "finished; start new work with am run --milestone"),
        probe=True,
    ),
    Row("canceled-run", ("resume", "{C}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
    Row(
        "verify-env-bad",
        ("resume", "--verify-from-env", "{D}", "--repo-dir", "{root}"),
        usage(absent=("SECRET",)),
        switches=((VERIFY_VARIABLE, '["SECRET", 1]'),),
    ),
    *(
        Row(label, ("resume", "{D}", "--repo-dir", "{root}", "--isolation", value), usage())
        for label, value in numbered("isolation", ISOLATIONS)
    ),
    *(
        Row(
            label,
            ("resume", "{D}", "--repo-dir", "{root}", *(f"--harness-timeout={value}" for value in values)),
            usage("--harness-timeout", *phases),
        )
        for label, (values, phases) in numbered("timeout-bad", RESUME_TIMEOUTS)
    ),
    Row(
        "timeout-resolve-task-run",
        ("resume", "{D}", "--repo-dir", "{root}", "--harness-timeout=resolve=600"),
        usage("--harness-timeout", *TASK_AGENT_PHASES),
    ),
)
"""`contract_resume`'s commands once D, C, K and MD exist, in order; none is run while a run is live."""

RESUME_EXPECTS = {**expects_of(RESUME_ROWS), "claimed-by-live": CLAIMED_BY_LIVE}
RESUME_CREATED = probed(RESUME_ROWS)


def _control_rows(command: str) -> tuple[Row, ...]:
    return (
        Row("help", (command, "--help"), help_text("--help")),
        Row("unknown-run", (command, "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
        Row("done-run", (command, "{D}", "--repo-dir", "{root}"), refusal("NotRunningError", "run {D} is done, not started", "am status")),
        Row(
            "dead-run",
            (command, "{K}", "--repo-dir", "{root}"),
            refusal("DeadRunError", "its lease is held by pid", "`am resume {K}` picks it up, or `am reset {K}` closes it"),
        ),
    )


PAUSE_ROWS = _control_rows("pause")
"""`contract_pause`'s commands once D and K exist."""

CANCEL_ROWS = _control_rows("cancel")
"""`contract_cancel`'s commands once D and K exist."""

CANCELED_ROWS = (
    Row("canceled-pause", ("pause", "{C}", "--repo-dir", "{root}"), refusal("NotRunningError", "is canceled, not started")),
    Row("canceled-resume", ("resume", "{C}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
)
"""`contract_cancel`'s commands on its canceled card run C."""

PAUSE_EXPECTS = expects_of(PAUSE_ROWS)
CANCEL_EXPECTS = {
    **expects_of(CANCEL_ROWS),
    **expects_of(CANCELED_ROWS),
    "setup-Q-cancel": answered(),
    "resumed-canceled-resume": refusal("NotResumableError"),
}

RESET_ROWS = (
    Row("help", ("reset", "--help"), help_text("--help")),
    Row("unknown-run", ("reset", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run"), probe=True),
    Row(
        "done-run", ("reset", "{D}", "--repo-dir", "{root}"), refusal("NotResettableError", "finished (done), so there is nothing to close")
    ),
)
"""`contract_reset`'s commands before L is held."""

RESET_AFTER = (
    Row("reset-dead", ("reset", "{K}", "--repo-dir", "{root}"), answered()),
    Row("reset-again", ("reset", "{K}", "--repo-dir", "{root}"), answered()),
    Row("reset-then-resume", ("resume", "{K}", "--repo-dir", "{root}"), refusal("NotResumableError", "was canceled")),
)
"""`contract_reset`'s commands on K once L has ended."""

RESET_EXPECTS = {
    **expects_of(RESET_ROWS),
    "live-run": refusal("RunIsLiveError", "`am cancel {L}` stops it"),
    "setup-L-cancel": answered(),
    **expects_of(RESET_AFTER),
}
RESET_CREATED = probed(RESET_ROWS)


def _setup(log: Log, made: tuple[dict, str], name: str) -> str:
    entry, run_id = made
    log.add(f"setup-{name}", entry)
    return log.name(name, run_id)


def _names(sandbox: Sandbox, cards: dict, log: Log) -> dict[str, str]:
    return {**cards, "root": str(sandbox.root), "missing": str(missing_dir(sandbox.base)), **log.names}


def _dead_lease_failures(value: dict) -> list[str]:
    entry = entry_of(value, "dead-run")
    message = error_message(entry)
    return clause(
        DEAD_LEASE.search(message) is not None or DEAD_LEASE_PLACEHOLDER in message,
        f"dead-run: {printed(entry)}, expected the dead holder's pid, host and heartbeat age",
    )


def contract_pause_failures(value: dict) -> list[str]:
    """Every check of `contract_pause` the recording fails; empty when it passed."""
    return contract_failures(value, PAUSE_EXPECTS) + _dead_lease_failures(value)


def contract_cancel_failures(value: dict) -> list[str]:
    """Every check of `contract_cancel` the recording fails; empty when it passed."""
    return contract_failures(value, CANCEL_EXPECTS) + _dead_lease_failures(value)


def contract_reset_failures(value: dict) -> list[str]:
    """Every check of `contract_reset` the recording fails; empty when it passed."""
    failures = contract_failures(value, RESET_EXPECTS, created=RESET_CREATED)
    for label, already in (("reset-dead", False), ("reset-again", True)):
        entry = entry_of(value, label)
        failures += clause(
            data_of(entry).get("already_canceled") is already, f"{label}: {printed(entry)}, expected already_canceled {already}"
        )
    return failures


def contract_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done), C (s2 canceled), K (s3 killed) and MD (a done milestone run); run each `am resume` row; then,
    while a new run L holds s3, resume K; release L; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    cards.update(add_cards(sandbox, MILESTONE_BOARD))
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    canceled, run_c = canceled_card_run(sandbox, pin, cards["s2"])
    log.add("setup-C-cancel", canceled[0])
    log.add("setup-C-finish", canceled[1])
    log.name("C", run_c)
    _setup(log, killed_card_run(sandbox, pin, cards["s3"]), "K")
    _setup(log, done_milestone_run(sandbox, pin, cards["MM"]), "MD")
    names = _names(sandbox, cards, log)
    for row in RESUME_ROWS:
        log.row(row, names)
    process, holds, live = held_card_run(sandbox, pin, cards["s3"])
    log.name("L", live)
    try:
        log.run("claimed-by-live", *resume_argv(sandbox, log.names["K"]), "--verify", VERIFY)
        holds.release(cards["s3"], HELD)
        log.add("setup-L-finish", finish_am(process, contract_card_args(sandbox, cards["s3"])))
    finally:
        stopped(process)
        holds.release_all()
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "C", "K", "MD", "L")])
    return checked(contract_body(log, cards, before, runs), CHECKS["contract_resume"])


def _controlled(sandbox: Sandbox, pin: Pin, rows: tuple[Row, ...]) -> tuple[Log, dict, tuple]:
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    _setup(log, killed_card_run(sandbox, pin, cards["s2"]), "K")
    names = _names(sandbox, cards, log)
    for row in rows:
        log.row(row, names)
    return log, cards, before


def contract_pause(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done) and K (s2 killed); run `am pause` on an unknown run, D and K; return the body."""
    log, cards, before = _controlled(sandbox, pin, PAUSE_ROWS)
    runs = recorded_runs(sandbox, pin, [log.names["D"], log.names["K"]])
    return checked(contract_body(log, cards, before, runs), contract_pause_failures)


def contract_cancel(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D and K as `contract_pause` does and run `am cancel` on an unknown run, D and K; make C (s3 canceled) and
    pause and resume it; then kill a held run Q of s4, resume it under a new hold, cancel it while held, release, and
    resume it again; return the body."""
    log, cards, before = _controlled(sandbox, pin, CANCEL_ROWS)
    canceled, run_c = canceled_card_run(sandbox, pin, cards["s3"])
    log.add("setup-C-cancel", canceled[0])
    log.add("setup-C-finish", canceled[1])
    log.name("C", run_c)
    names = _names(sandbox, cards, log)
    for row in CANCELED_ROWS:
        log.row(row, names)
    run_q = _setup(log, killed_card_run(sandbox, pin, cards["s4"]), "Q")
    process, holds = hold_while(sandbox, pin, cards["s4"], *resume_argv(sandbox, run_q))
    try:
        log.run("setup-Q-cancel", "cancel", run_q, "--repo-dir", str(sandbox.root))
        holds.release(cards["s4"], HELD)
        log.add("setup-Q-resume", finish_am(process, resume_argv(sandbox, run_q)))
    finally:
        stopped(process)
        holds.release_all()
    log.run("resumed-canceled-resume", *resume_argv(sandbox, run_q))
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "K", "C", "Q")])
    return checked(contract_body(log, cards, before, runs), contract_cancel_failures)


def contract_reset(sandbox: Sandbox, pin: Pin) -> dict:
    """Make D (s1 done) and K (s3 killed); run `am reset` on an unknown run and D; while L holds s2, reset L, then
    cancel and release it; reset K twice and resume it; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    _setup(log, done_card_run(sandbox, pin, cards["s1"]), "D")
    _setup(log, killed_card_run(sandbox, pin, cards["s3"]), "K")
    names = _names(sandbox, cards, log)
    for row in RESET_ROWS:
        log.row(row, names)
    process, holds, live = held_card_run(sandbox, pin, cards["s2"])
    log.name("L", live)
    try:
        log.run("live-run", "reset", live, "--repo-dir", str(sandbox.root))
        log.run("setup-L-cancel", "cancel", live, "--repo-dir", str(sandbox.root))
        holds.release(cards["s2"], HELD)
        log.add("setup-L-finish", finish_am(process, contract_card_args(sandbox, cards["s2"])))
    finally:
        stopped(process)
        holds.release_all()
    for row in RESET_AFTER:
        log.row(row, names)
    runs = recorded_runs(sandbox, pin, [log.names[name] for name in ("D", "K", "L")])
    return checked(contract_body(log, cards, before, runs), contract_reset_failures)


CASES = (
    MilestoneCase(
        "contract_resume",
        runs="D (s1 done), C (s2 canceled while held), K (s3 killed), MD (a done milestone run); am resume --help, of an "
        "unknown run, D, a missing repository, MD, C; the refused --verify-from-env, --isolation and --harness-timeout; "
        "am resume K --verify while a new run L holds s3",
        leaves="help says the recorded suite is used and offers --verify, never --engine or --verify-from-env; each refusal "
        "at exit 3 with its type, MD's creating nothing; each usage error exit 2; K refused as ClaimedError naming L",
        scenario=contract_resume,
        check=partial(contract_failures, expects=RESUME_EXPECTS, created=RESUME_CREATED),
    ),
    MilestoneCase(
        "contract_pause",
        runs="D (s1 done), K (s2 killed); am pause --help, of an unknown run, D and K",
        leaves="UnknownRunError; NotRunningError naming done; DeadRunError naming the dead holder, am resume and am reset",
        scenario=contract_pause,
        check=contract_pause_failures,
    ),
    MilestoneCase(
        "contract_cancel",
        runs="as contract_pause with am cancel; C (s3 canceled) paused and resumed; Q (s4) killed, resumed under a hold, "
        "canceled mid-phase, released, resumed again",
        leaves="as contract_pause; C refused as NotRunningError naming canceled and NotResumableError; Q's last resume "
        "refused as NotResumableError",
        scenario=contract_cancel,
        check=contract_cancel_failures,
    ),
    MilestoneCase(
        "contract_reset",
        runs="D (s1 done), K (s3 killed); am reset --help, of an unknown run and D; reset of a live run L (s2, held), then "
        "L canceled; reset K twice; resume K",
        leaves="UnknownRunError creating nothing; NotResettableError; RunIsLiveError pointing at am cancel; K reset, then "
        "already canceled; its resume refused as canceled",
        scenario=contract_reset,
        check=contract_reset_failures,
    ),
)
"""The control commands' cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
