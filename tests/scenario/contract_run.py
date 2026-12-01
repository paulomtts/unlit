"""The `contract_am` and `contract_run` scenarios: `am`'s own help and its unknown command, and `am run`'s help, usage
errors and refusals.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `am` and `am run`, and
`test_a_milestone_dry_run_on_an_unknown_repo_creates_nothing` of `tests/test_cli_read_only.py`. Each table is copied
from the `am` test its docstring names; each of its rows is one labelled command. A missing `--verify` is not a
refusal: the run escalates at explore's verification gate (exit 1, ok true), and resuming it is refused as
`NotResumableError` because nothing is in flight.
"""

from functools import partial

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    CONTRACT_PREFIX,
    HELD,
    MILESTONE_AGENT_PHASES,
    TASK_AGENT_PHASES,
    Log,
    Row,
    add_cards,
    answered,
    contract_body,
    contract_card_args,
    contract_failures,
    entry_of,
    expects_of,
    git_only_dir,
    held_card_run,
    help_text,
    missing_dir,
    numbered,
    plain_dir,
    probed,
    refusal,
    resume_argv,
    same_refusal,
    stopped,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import VERIFY, VERIFY_VARIABLE, Pin, board_state, data_of, finish_am, git_state, printed
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of
from tests.scenario.sandbox import Sandbox

KEPT_COMMANDS = (
    ("run", "Drive"),
    ("status", "Report"),
    ("runs", "List"),
    ("events", "List"),
    ("logs", "Print"),
    ("watch", "Print"),
    ("resume", "Continue"),
    ("pause", "Ask"),
    ("cancel", "Ask"),
    ("reset", "Close"),
    ("backup", "Copy"),
)
"""The eleven kept commands, each with the first word of its line in `am --help`."""

TABLE_CARD = "cbe34d00-9d8d-4f41-9c94-f99e665771b0"
"""The card id `am`'s usage tables name (`SOME_CARD`, `VERIFY_CARD_ID`); a usage error never reads it."""

UNKNOWN_CARD = "0f0f0f0f-0000-4000-8000-000000000404"
"""A card id shaped like `brd`'s that is on no board."""

ROOT_ARGS = (
    "--repo-dir",
    "{root}",
    "--base-branch",
    "main",
    "--branch-prefix",
    CONTRACT_PREFIX,
    "--verify",
    VERIFY,
    "--isolation",
    "none",
)
"""What every `am run` row that could start a run is given after its target."""

JOURNAL_CHECK_ARGVS = ((), ("--all",), ("some-run",), ("--all", "--pretty"))
"""`test_journal_check_with_any_arguments_is_no_such_command`'s table: each is run as `am journal-check <argv>`."""

RUN_TARGETS = (
    (("--card", TABLE_CARD, "--milestone", "2"), "both"),
    (("--card", TABLE_CARD, "--milestone", "2", "--dry-run"), "both"),
    ((), "required"),
    (("--dry-run",), "required"),
    (("--card", TABLE_CARD, "--dry-run"), "previews"),
    (("--milestone", "", "--dry-run"), "blank"),
    (("--milestone", "   ", "--dry-run"), "blank"),
    (("--milestone", "2", "--max-concurrent", "0"), "least"),
    (("--milestone", "2", "--max-concurrent=-1"), "least"),
    (("--milestone", "2", "--dry-run", "--max-concurrent", "0"), "least"),
    (("--card", TABLE_CARD, "--max-concurrent", "2"), "only"),
    (("--card", TABLE_CARD, "--max-concurrent", "4"), "only"),
)
"""`test_bad_run_targets_are_usage_errors_that_start_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root> --branch-prefix m2`."""

BOARD_TARGETS = (
    (("--board", "--card", TABLE_CARD, "--branch-prefix", "m2"), "both"),
    (("--board", "--milestone", "2", "--branch-prefix", "m2"), "both"),
    (("--board", "--milestone", "2", "--dry-run"), "both"),
    (("--branch-prefix", "m2"), "required"),
    (("--milestone", "2"), "required"),
    (("--milestone", "2", "--dry-run"), "required"),
    (("--card", TABLE_CARD), "required"),
    (("--board", "--branch-prefix", ""), "blank"),
    (("--board", "--branch-prefix", "   "), "blank"),
    (("--board", "--max-concurrent", "0"), "least"),
    (("--board", "--dry-run", "--max-concurrent", "0"), "least"),
    (("--card", TABLE_CARD, "--branch-prefix", "m2", "--max-concurrent", "2"), "only"),
)
"""`test_bad_board_targets_are_usage_errors_that_start_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root>`."""

STORY_TARGETS = (
    (("--story", "S", "--board", "--branch-prefix", "m3"), "both"),
    (("--story", "S", "--card", TABLE_CARD, "--branch-prefix", "m3"), "both"),
    (("--story", "S", "--milestone", "M", "--branch-prefix", "m3"), "both"),
    (("--branch-prefix", "m3"), "required"),
    (("--story", "", "--branch-prefix", "m3"), "blank"),
    (("--story", "   ", "--branch-prefix", "m3"), "blank"),
    (("--story", "S"), "required"),
    (("--story", "S", "--branch-prefix", "m3", "--max-concurrent", "1"), "only"),
    (("--story", "S", "--branch-prefix", "m3", "--max-concurrent", "4"), "only"),
    (("--story", "S", "--branch-prefix", "m3", "--dry-run", "--detach"), "detached"),
)
"""`test_story_usage_errors_exit_2_and_dispatch_nothing`'s table, `(targets, word)`: each is run as
`am run <targets> --repo-dir <root>`."""

ENGINE_COMMANDS = (("run", "--card", "cbe34d00"), ("resume", "any-run"))
ENGINE_VALUES = ("yaml", "pygents")
"""`test_the_removed_engine_flag_is_a_usage_error_that_starts_nothing`'s two tables: each command is run as
`am <command> --repo-dir <root> --engine <value>`, run's two values first."""

DETACH_TARGETS = (("--milestone", "{M}", "--branch-prefix", CONTRACT_PREFIX, "--dry-run"), ("--board", "--dry-run"))
"""`test_detach_with_dry_run_is_a_usage_error_that_detaches_nothing`'s table, with the contract milestone: each is
run as `am run <targets> --detach --repo-dir <root>`."""

FROM_ENV = (
    "run",
    "--verify-from-env",
    "--card",
    "{s1}",
    "--repo-dir",
    "{root}",
    "--base-branch",
    "main",
    "--branch-prefix",
    CONTRACT_PREFIX,
)
"""`am run --verify-from-env` as `am`'s `_from_env_run` builds it, on s1 under `CONTRACT_PREFIX`."""

BAD_VERIFY_VALUES = ("not json SECRET", '"SECRET"', '{"SECRET": 1}', '["SECRET", 1]')
"""`test_verify_from_env_with_a_bad_value_is_a_usage_error_that_never_echoes_it`'s values of `AM_VERIFY_JSON`."""

BAD_TIMEOUTS = (
    ("",),
    ("abc",),
    ("spec=abc",),
    ("spec=600=1",),
    ("nan",),
    ("inf",),
    ("-inf",),
    ("spec=nan",),
    ("59",),
    ("59.9",),
    ("86401",),
    ("0",),
    ("-5",),
    ("spec=59",),
    ("=600",),
    ("spec=",),
    ("600", "600"),
    ("600", "900"),
    ("spec=600", "spec=900"),
)
"""`test_run_refuses_a_bad_harness_timeout_with_exit_2_and_calls_nothing`'s table: each is run as `am run --card
<TABLE_CARD> --repo-dir <root> --branch-prefix m3` with one `--harness-timeout=<value>` per value."""

UNKNOWN_PHASE_TARGETS = (("--card", TABLE_CARD), ("--story", "S"))
"""`test_run_refuses_an_unknown_phase_and_lists_the_agent_phases`'s targets, each run with
`--harness-timeout=resolve=600`."""

DRY_RUN_TIMEOUTS = ("abc", "59", "bogus=600")
"""`test_run_dry_run_still_refuses_a_malformed_harness_timeout`'s values, on `am run --milestone M --dry-run`."""


def _m3(*targets: str) -> tuple[str, ...]:
    return ("run", *targets, "--repo-dir", "{root}", "--branch-prefix", "m3")


AM_ROWS = (
    Row("help", ("--help",), help_text(*(f"{name} {word}" for name, word in KEPT_COMMANDS), absent=("journal-check",))),
    *(
        Row(label, ("journal-check", *argv), usage("No such command 'journal-check'"))
        for label, argv in numbered("journal-check", JOURNAL_CHECK_ARGVS)
    ),
)
"""`contract_am`'s commands, in order."""

RUN_ROWS = (
    Row("help", ("run", "--help"), help_text("--board", "--detach", "--story", "--verify", absent=("--engine", "verify-from-env"))),
    Row("no-prefix", ("run", "--card", "{s1}", "--repo-dir", "{root}", "--base-branch", "main"), usage("--branch-prefix")),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}", "--branch-prefix", "m2"), usage(word))
        for label, (targets, word) in numbered("run-target", RUN_TARGETS)
    ),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}"), usage(word))
        for label, (targets, word) in numbered("board-target", BOARD_TARGETS)
    ),
    *(
        Row(label, ("run", *targets, "--repo-dir", "{root}"), usage(word, absent=("No such option",)))
        for label, (targets, word) in numbered("story-usage", STORY_TARGETS)
    ),
    *(
        Row(label, (*command, "--repo-dir", "{root}", "--engine", value), usage("--engine"))
        for label, (command, value) in numbered("engine-flag", [(command, value) for command in ENGINE_COMMANDS for value in ENGINE_VALUES])
    ),
    *(
        Row(label, ("run", *targets, "--detach", "--repo-dir", "{root}"), usage("detached"))
        for label, targets in numbered("detach-dry-run", DETACH_TARGETS)
    ),
    Row("verify-env-unset", FROM_ENV, usage("unset")),
    *(
        Row(label, FROM_ENV, usage(absent=("SECRET",)), switches=((VERIFY_VARIABLE, raw),))
        for label, raw in numbered("verify-env-bad", BAD_VERIFY_VALUES)
    ),
    Row("verify-env-and-verify", (*FROM_ENV, "--verify", "x"), usage("exclusive"), switches=((VERIFY_VARIABLE, '["a"]'),)),
    Row(
        "isolation-unknown",
        (
            "run",
            "--milestone",
            "{M}",
            "--repo-dir",
            "{root}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--isolation",
            "bogus",
        ),
        usage(),
    ),
    *(
        Row(label, _m3("--card", TABLE_CARD, *(f"--harness-timeout={value}" for value in values)), usage("--harness-timeout"))
        for label, values in numbered("timeout-bad", BAD_TIMEOUTS)
    ),
    *(
        Row(label, (*_m3(*targets), "--harness-timeout=resolve=600"), usage("--harness-timeout", *TASK_AGENT_PHASES))
        for label, targets in numbered("timeout-unknown-phase", UNKNOWN_PHASE_TARGETS)
    ),
    Row("timeout-milestone-resolve", (*_m3("--milestone", "M"), "--harness-timeout=bogus=600"), usage(*MILESTONE_AGENT_PHASES)),
    *(
        Row(label, (*_m3("--milestone", "M", "--dry-run"), f"--harness-timeout={value}"), usage("--harness-timeout"))
        for label, value in numbered("timeout-dry-run", DRY_RUN_TIMEOUTS)
    ),
    Row("timeout-after-target", (*_m3("--card", TABLE_CARD, "--milestone", "M"), "--harness-timeout=abc"), usage("both")),
    Row("non-uuid-card", ("run", "--card", "nope", *ROOT_ARGS), refusal("BoardError", "nope")),
    Row("unknown-card", ("run", "--card", "{unknown}", *ROOT_ARGS), refusal("BoardError", "{unknown}")),
    Row("parentless", ("run", "--card", "{loose}", *ROOT_ARGS), refusal("ParentlessCardError", "{loose}")),
    Row("parentless-detach", ("run", "--card", "{loose}", *ROOT_ARGS, "--detach"), refusal("ParentlessCardError", "{loose}")),
    Row(
        "repo-dir-missing",
        (
            "run",
            "--card",
            "{s1}",
            "--repo-dir",
            "{missing}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("RepoDirError", "missing"),
    ),
    Row(
        "unknown-milestone",
        ("run", "--milestone", "Milestone 404", "--dry-run", *ROOT_ARGS),
        refusal("MilestoneNotFoundError", "Milestone 404"),
    ),
    Row(
        "dry-run-missing-repo",
        (
            "run",
            "--milestone",
            "{M}",
            "--dry-run",
            "--repo-dir",
            "{missing}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("RepoDirError", "missing"),
        probe=True,
    ),
    Row(
        "dry-run-no-board",
        (
            "run",
            "--milestone",
            "{M}",
            "--dry-run",
            "--repo-dir",
            "{git_only}",
            "--base-branch",
            "main",
            "--branch-prefix",
            CONTRACT_PREFIX,
            "--verify",
            VERIFY,
            "--isolation",
            "none",
        ),
        refusal("BoardError"),
    ),
    Row("dry-run-creates-nothing", ("run", "--milestone", "{M}", "--dry-run", *ROOT_ARGS), answered(), probe=True),
)
"""`contract_run`'s commands before its held run, in order; none of them starts a run."""

CLAIMED = refusal("ClaimedError", "card {s2} is being driven by run {L}")
"""What a card run of s2 is refused with while run L holds s2."""

AM_EXPECTS = expects_of(AM_ROWS)
"""What each `contract_am` command must show, by label."""

RUN_EXPECTS = {
    **expects_of(RUN_ROWS),
    "claimed": CLAIMED,
    "claimed-detach": CLAIMED,
    "no-verify": answered(1),
    "no-verify-resume": refusal("NotResumableError", "no work in flight", "escalated"),
}
"""What each `contract_run` command must show, by label."""

RUN_CREATED = probed(RUN_ROWS)
"""The `contract_run` commands that must create nothing under the data folder."""


def _alike(value: dict, plain: str, detached: str) -> list[str]:
    entry = entry_of(value, detached)
    return clause(same_refusal(entry_of(value, plain), entry), f"{detached}: {printed(entry)}, expected the same refusal as {plain}")


def contract_run_failures(value: dict) -> list[str]:
    """Every check of `contract_run` the recording fails; empty when it passed."""
    failures = contract_failures(value, RUN_EXPECTS, created=RUN_CREATED)
    failures += _alike(value, "parentless", "parentless-detach")
    failures += _alike(value, "claimed", "claimed-detach")
    data = data_of(entry_of(value, "no-verify"))
    failures += clause(
        data.get("status") == "escalated" and data.get("failed_phase") == "explore" and "blocked=verification" in str(data.get("detail")),
        f"no-verify: data {data}, expected escalated at explore with blocked=verification in its detail",
    )
    return failures


def _places(sandbox: Sandbox, cards: dict) -> dict[str, str]:
    base = sandbox.base
    plain_dir(base)
    return {
        **cards,
        "root": str(sandbox.root),
        "missing": str(missing_dir(base)),
        "git_only": str(git_only_dir(sandbox, base)),
    }


def contract_am(sandbox: Sandbox, pin: Pin) -> dict:
    """Run `am --help` and `am journal-check` with each argv of `am`'s table; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    names = {**cards, "root": str(sandbox.root)}
    for row in AM_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, []), CHECKS["contract_am"])


def contract_run(sandbox: Sandbox, pin: Pin) -> dict:
    """Run every `am run` row; then, while a card run holds s2, a card run of s2 plain and detached; release it; then
    a card run of s3 with no `--verify` and a resume of it; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    log = Log(sandbox, pin)
    log.name("unknown", UNKNOWN_CARD)
    names = {**_places(sandbox, cards), **log.names}
    before = board_state(sandbox), git_state(sandbox)
    for row in RUN_ROWS:
        log.row(row, names)
    process, holds, held = held_card_run(sandbox, pin, cards["s2"])
    log.name("L", held)
    try:
        log.run("claimed", *contract_card_args(sandbox, cards["s2"]))
        log.run("claimed-detach", *contract_card_args(sandbox, cards["s2"]), "--detach")
        holds.release(cards["s2"], HELD)
        log.add("setup-claimed-finish", finish_am(process, contract_card_args(sandbox, cards["s2"])))
    finally:
        stopped(process)
        holds.release_all()
    escalated = log.run(
        "no-verify",
        "run",
        "--card",
        cards["s3"],
        "--repo-dir",
        str(sandbox.root),
        "--base-branch",
        "main",
        "--branch-prefix",
        CONTRACT_PREFIX,
        "--isolation",
        "none",
    )
    log.name("N", run_id_of(escalated))
    log.run("no-verify-resume", *resume_argv(sandbox, log.names["N"]))
    body = contract_body(log, cards, before, recorded_runs(sandbox, pin, [log.names["L"], log.names["N"]]))
    return checked(body, contract_run_failures)


CASES = (
    MilestoneCase(
        "contract_am",
        runs="am --help; am journal-check with each argv of am's table",
        leaves="the help lists the eleven kept commands and no journal-check; each journal-check exits 2 with No such command",
        scenario=contract_am,
        check=partial(contract_failures, expects=AM_EXPECTS),
    ),
    MilestoneCase(
        "contract_run",
        runs="am run --help; every usage table of am's run tests; the refusals by card, milestone and repository; a card "
        "run of s2 plain and detached while s2 is held; a card run of s3 with no --verify, then am resume of it",
        leaves="help offers --board, --detach, --story, --verify, never --engine or --verify-from-env; each usage error exit 2 "
        "with its word; each refusal exit 3 with its type; the dry runs create nothing; the claimed pair refused alike; "
        "no --verify escalates at explore's verification gate and its resume is refused as NotResumableError",
        scenario=contract_run,
        check=contract_run_failures,
    ),
)
"""The family's first two cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
