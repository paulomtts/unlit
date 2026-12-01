"""The read commands' contract: `contract_status`, `contract_runs`, `contract_events`, `contract_logs`,
`contract_watch` and `contract_backup`.

Re-expresses the command-contract subset of the pinned `am`'s `tests/test_cli.py` about `status`, `runs`, `events`,
`logs`, `watch` and `backup`, most of `tests/test_cli_read_only.py`, and `tests/test_cli_backup.py`. Each table is
copied from the `am` test its docstring names. A second repository's run shares the one store (`second_repo`), so a
run of one repository can be asked for from the other. Every refusal here is an envelope at exit 3; the only usage
errors are `events --repo-dir` and `watch --since-seq abc`. Probed commands must create nothing under the data folder.
"""

from datetime import UTC, datetime
from functools import partial
from pathlib import Path

from tests.scenario.contract_setup import (
    CONTRACT_BOARD,
    DATA_FOLDER,
    SECOND_BOARD,
    Log,
    Row,
    add_cards,
    answered,
    contract_body,
    contract_failures,
    data_tree,
    done_card_run,
    entry_of,
    expects_of,
    help_text,
    missing_dir,
    names_of,
    numbered,
    plain_dir,
    prettied,
    probed,
    refusal,
    repo_file,
    run_listed,
    run_shown,
    second_repo,
    usage,
)
from tests.scenario.detached_run import clause
from tests.scenario.drive import Pin, board_state, data_of, git_state, printed
from tests.scenario.masking import BACKUP_STAMP
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs
from tests.scenario.sandbox import Sandbox
from tests.scenario.store_contention import DbLock, store_path

STORE_ENTRY = f"{DATA_FOLDER}/am.db"
"""`am`'s store as `data_tree` names it."""

MACHINE_WIDE = "is not in the projection (`agent-manager runs --all-projects` lists the ones that are)"
"""The end of the `UnknownRunError` message of a read that names no repository."""

EVENTS_UNKNOWN = f"run 'no-such-run' {MACHINE_WIDE}"
"""`am`'s `EVENTS_UNKNOWN_MESSAGE`: `events` and `watch` of a run no repository recorded."""

WATCH_PROJECT_WITH_RUN = "--project cannot be combined with RUN"
WATCH_PROJECT_WITH_ALL = "--project cannot be combined with --all or --all-projects"
WATCH_EXACTLY_ONE = (
    "give exactly one of RUN_ID, --all (or --all-projects) or --project: `am watch RUN_ID` reads one run, `am watch --all` "
    "every run of every project, `am watch --project PATH` one repository's runs"
)
WATCH_SINCE_SEQ_EXCLUSIVE = (
    "--from-now and --since-seq are exclusive: --from-now starts at head, --since-seq resumes after a cursor you already "
    "hold; give one of them"
)
"""`am`'s watch refusal messages, as its tests name them."""


def _places(sandbox: Sandbox) -> dict[str, str]:
    base, root = sandbox.base, sandbox.root
    return {
        "base": str(base),
        "root": str(root),
        "plain": str(plain_dir(base)),
        "missing": str(missing_dir(base)),
        "repo_file": str(repo_file(base)),
        "dotted": f"{root}/../{root.name}",
        "second_root": str(base / "second"),
    }


def _lists(value: dict, label: str, *names: str) -> list[str]:
    entry, known = entry_of(value, label), names_of(value)
    expected = [known.get(name) for name in names]
    return clause(run_listed(entry) == expected, f"{label}: {printed(entry)}, expected the runs {expected}")


def _shows(value: dict, label: str, name: str) -> list[str]:
    entry = entry_of(value, label)
    expected = names_of(value).get(name)
    return clause(run_shown(entry) == expected, f"{label}: {printed(entry)}, expected run {expected}")


def _setup_run(log: Log, sandbox: Sandbox, card: str, name: str) -> str:
    entry, run_id = done_card_run(sandbox, log.pin, card)
    log.add(f"setup-{name}", entry)
    return log.name(name, run_id)


OTHER_REPO_ARGVS = (("status", "{B}"), ("logs", "{B}", "{t1}"), ("resume", "{B}"), ("reset", "{B}"), ("cancel", "{B}"), ("pause", "{B}"))
"""`test_a_run_of_another_repo_is_an_unknown_run_and_nothing_is_written`'s table, with B the second repository's run:
each is run as `am <argv> --repo-dir <root>`."""

NO_RUNS_LATEST = Row("no-runs-latest", ("status", "--repo-dir", "{second_root}"), refusal("UnknownRunError", "most recent"))
"""`am status` of a repository with no run, before the second repository's run exists."""

STATUS_ROWS = (
    Row("help", ("status", "--help"), help_text("--help")),
    Row("unknown-run", ("status", "no-such-run", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run", "{root_resolved}")),
    Row("missing-repo-status", ("status", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing"), probe=True),
    Row("missing-repo-runs", ("runs", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing"), probe=True),
    Row("missing-repo-run", ("status", "{R}", "--repo-dir", "{missing}"), refusal("RepoDirError"), probe=True),
    Row("file-repo-status", ("status", "--repo-dir", "{repo_file}"), refusal("RepoDirError")),
    Row("file-repo-runs", ("runs", "--repo-dir", "{repo_file}"), refusal("RepoDirError")),
    Row(
        "unknown-repo-run",
        ("status", "nope", "--repo-dir", "{plain}"),
        refusal("UnknownRunError", "is not in the projection for"),
        probe=True,
    ),
    Row("unknown-repo-latest", ("status", "--repo-dir", "{plain}"), refusal("UnknownRunError", "no run has been recorded for"), probe=True),
    *(
        Row(
            f"other-repo-{argv[0]}",
            (*argv, "--repo-dir", "{root}"),
            refusal("UnknownRunError", "run '{B}' is not in the projection"),
            probe=True,
        )
        for argv in OTHER_REPO_ARGVS
    ),
    Row("scoped-runs", ("runs", "--repo-dir", "{root}"), answered()),
    Row("scoped-status", ("status", "--repo-dir", "{root}"), answered()),
    Row("dotted-runs", ("runs", "--repo-dir", "{dotted}"), answered()),
    Row("machine-wide", ("status", "{B}"), answered(), cwd="{root}"),
    Row("machine-wide-plain", ("status", "{R}"), answered(), cwd="{plain}"),
    Row("machine-wide-unknown", ("status", "no-such-run"), refusal("UnknownRunError", MACHINE_WIDE), cwd="{plain}"),
    Row("machine-wide-pretty", ("status", "no-such-run", "--pretty"), refusal("UnknownRunError", MACHINE_WIDE), cwd="{plain}", pretty=True),
    Row("cwd-latest", ("status",), answered(), cwd="{root}"),
    Row("relative-repo", ("status", "{R}", "--repo-dir", "."), answered(), cwd="{root}"),
    Row(
        "relative-repo-other",
        ("status", "{B}", "--repo-dir", "."),
        refusal("UnknownRunError", "run '{B}' is not in the projection for"),
        cwd="{root}",
    ),
)
"""`contract_status`'s commands once both runs exist, in order."""

LOCKED_ROWS = (
    Row("under-lock", ("status", "{R}", "--repo-dir", "{root}"), answered()),
    Row("under-lock-runs", ("runs", "--repo-dir", "{root}"), answered()),
)
"""`contract_status`'s reads while another process holds `am.db`'s write lock."""

STATUS_EXPECTS = expects_of((NO_RUNS_LATEST, *STATUS_ROWS, *LOCKED_ROWS))
STATUS_CREATED = probed(STATUS_ROWS)
STATUS_PRETTY = prettied(STATUS_ROWS)


def contract_status_failures(value: dict) -> list[str]:
    """Every check of `contract_status` the recording fails; empty when it passed."""
    failures = contract_failures(value, STATUS_EXPECTS, created=STATUS_CREATED, pretty=STATUS_PRETTY)
    for label in ("scoped-runs", "dotted-runs", "under-lock-runs"):
        failures += _lists(value, label, "R")
    for label, name in (
        ("scoped-status", "R"),
        ("machine-wide", "B"),
        ("machine-wide-plain", "R"),
        ("cwd-latest", "R"),
        ("relative-repo", "R"),
        ("under-lock", "R"),
    ):
        failures += _shows(value, label, name)
    machine = entry_of(value, "machine-wide")
    second = names_of(value).get("second_resolved")
    failures += clause(
        (data_of(machine).get("run") or {}).get("repo_dir") == second, f"machine-wide: {printed(machine)}, expected repo_dir {second}"
    )
    pretty, plain = entry_of(value, "machine-wide-pretty"), entry_of(value, "machine-wide-unknown")
    failures += clause(
        pretty["envelope"] == plain["envelope"], f"machine-wide-pretty: {printed(pretty)}, expected the envelope of machine-wide-unknown"
    )
    store = value["observed"].get("store_created")
    failures += clause(store is True, f"store_created: {store!r}, expected am.db made by the first run and absent before it")
    return failures


def contract_status(sandbox: Sandbox, pin: Pin) -> dict:
    """Run R (s1) here and B (t1) in a second repository; ask `am status` and `am runs` for each from the wrong
    repository, a missing one, a file, an empty folder and no repository at all, and under another process's write
    lock; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    second = second_repo(sandbox, sandbox.base)
    cards.update(add_cards(second, SECOND_BOARD))
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("root_resolved", str(sandbox.root.resolve()))
    log.name("second_resolved", str(second.root.resolve()))
    before = board_state(sandbox), git_state(sandbox)
    log.row(NO_RUNS_LATEST, {**cards, **places})
    store_before = STORE_ENTRY in data_tree(sandbox)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    store_after = STORE_ENTRY in data_tree(sandbox)
    run_b = _setup_run(log, second, cards["t1"], "B")
    names = {**cards, **places, **log.names}
    for row in STATUS_ROWS:
        log.row(row, names)
    lock = DbLock(store_path(sandbox), sandbox.env)
    try:
        lock.take()
        for row in LOCKED_ROWS:
            log.row(row, names)
        lock.release()
    finally:
        lock.close()
    runs = recorded_runs(sandbox, pin, [run_r]) + recorded_runs(second, pin, [run_b])
    body = contract_body(log, cards, before, runs, store_created=not store_before and store_after)
    return checked(body, contract_status_failures)


ALL_PROJECTS_NO_DB = Row("all-projects-no-db", ("runs", "--all-projects"), answered(), probe=True)
"""`am runs --all-projects` before any store exists."""

RUNS_ROWS = (
    Row("help", ("runs", "--help"), help_text("--help")),
    Row("empty-unknown", ("runs", "--repo-dir", "{plain}"), answered(), probe=True),
    Row("limit-zero", ("runs", "--repo-dir", "{root}", "--limit", "0"), refusal("CliError", "--limit must be at least 1, got 0")),
    Row("before-without-limit", ("runs", "--repo-dir", "{root}", "--before", "{R}"), refusal("CliError", "--before requires --limit")),
    Row(
        "before-neither",
        ("runs", "--repo-dir", "{root}", "--limit", "1", "--before", "not-a-run"),
        refusal("UnknownRunError", "is neither a run id nor an ISO 8601 timestamp"),
    ),
    Row(
        "before-no-project",
        ("runs", "--repo-dir", "{plain}", "--limit", "1", "--before", "{R}"),
        refusal("UnknownRunError", "run '{R}' is not in the projection for"),
    ),
    Row("all-projects", ("runs", "--all-projects", "--repo-dir", "{root}"), answered(), probe=True),
    Row("all-projects-missing", ("runs", "--all-projects", "--repo-dir", "{missing}"), answered()),
    Row(
        "before-other",
        ("runs", "--limit", "1", "--before", "{B}", "--repo-dir", "{root}"),
        refusal("UnknownRunError", "run '{B}' is not in the projection for"),
    ),
    Row("before-other-all", ("runs", "--limit", "1", "--before", "{B}", "--repo-dir", "{root}", "--all-projects"), answered()),
)
"""`contract_runs`'s commands once both runs exist, in order."""

RUNS_EXPECTS = expects_of((ALL_PROJECTS_NO_DB, *RUNS_ROWS))
RUNS_CREATED = probed((ALL_PROJECTS_NO_DB, *RUNS_ROWS))


def contract_runs_failures(value: dict) -> list[str]:
    """Every check of `contract_runs` the recording fails; empty when it passed."""
    failures = contract_failures(value, RUNS_EXPECTS, created=RUNS_CREATED)
    failures += _lists(value, "all-projects-no-db")
    failures += _lists(value, "empty-unknown")
    failures += _lists(value, "all-projects-missing", "B", "R")
    failures += _lists(value, "before-other-all", "R")
    entry, known = entry_of(value, "all-projects"), names_of(value)
    pairs = [(row.get("id"), (row.get("project") or {}).get("repo_dir")) for row in data_of(entry).get("runs") or []]
    expected = [(known.get("B"), known.get("second_resolved")), (known.get("R"), known.get("root_resolved"))]
    failures += clause(pairs == expected, f"all-projects: {printed(entry)}, expected B then R with their repositories {expected}")
    return failures


def contract_runs(sandbox: Sandbox, pin: Pin) -> dict:
    """`am runs --all-projects` before any store; run R here and B in a second repository; then `am runs` with each
    refused or scoped option; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    second = second_repo(sandbox, sandbox.base)
    cards.update(add_cards(second, SECOND_BOARD))
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("root_resolved", str(sandbox.root.resolve()))
    log.name("second_resolved", str(second.root.resolve()))
    before = board_state(sandbox), git_state(sandbox)
    log.row(ALL_PROJECTS_NO_DB, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    run_b = _setup_run(log, second, cards["t1"], "B")
    names = {**cards, **places, **log.names}
    for row in RUNS_ROWS:
        log.row(row, names)
    runs = recorded_runs(sandbox, pin, [run_r]) + recorded_runs(second, pin, [run_b])
    return checked(contract_body(log, cards, before, runs), contract_runs_failures)


LIMITS = ("0", "-1")
"""`test_events_rejects_limit_below_one_before_opening_the_db`'s values."""

AFTER_SEQS = ("-1", "-100")
"""`test_events_rejects_negative_after_seq_before_opening_the_db`'s values."""

UNKNOWN_BEFORE_SEQ = (("--before-seq", "5"), ("--before-seq", "5", "--limit", "1"))
"""The `--before-seq` rows of `test_events_tail_and_before_seq_of_an_unknown_run_refuse` (its `--tail 2` row is
`tail-unknown`)."""

TAILS = ("0", "-1")
BEFORE_SEQS = ("0", "-5")
"""`test_events_rejects_tail_and_before_seq_below_one_before_opening_the_db`'s values, by flag."""

PAGING = (
    (("--tail", "5", "--after-seq", "3"), "--tail cannot be combined with --after-seq"),
    (("--tail", "5", "--after-seq", "0"), "--tail cannot be combined with --after-seq"),
    (("--tail", "5", "--before-seq", "9"), "--tail cannot be combined with --before-seq"),
    (("--tail", "5", "--limit", "2"), "--tail cannot be combined with --limit"),
    (("--before-seq", "9", "--after-seq", "3"), "--before-seq cannot be combined with --after-seq"),
    (("--before-seq", "9", "--after-seq", "0"), "--before-seq cannot be combined with --after-seq"),
    (("--tail", "5", "--before-seq", "9", "--after-seq", "3", "--limit", "2"), "--tail cannot be combined with --after-seq"),
)
"""`test_events_rejects_conflicting_paging_flags_before_opening_the_db`'s table, `(flags, message)`."""

VALUE_FIRST = (
    (("--tail", "0", "--limit", "2"), "--tail must be at least 1, got 0"),
    (("--before-seq", "0", "--after-seq", "3"), "--before-seq must be at least 1, got 0"),
    (("--tail", "5", "--limit", "0"), "--limit must be at least 1, got 0"),
    (("--tail", "0", "--after-seq", "-1"), "--after-seq must be 0 or more, got -1"),
)
"""`test_events_value_checks_come_before_combination_checks`'s table, `(flags, message)`."""

FORMS = (
    (("{R}", "--escalations"), "--escalations cannot be combined with RUN"),
    ((), "RUN is required unless --escalations is given"),
    (("--after-seq", "3"), "RUN is required unless --escalations is given"),
    (("--project", "."), "--project requires --escalations"),
    (("{R}", "--project", "."), "--project requires --escalations"),
    (("--escalations", "--tail", "1"), "--escalations cannot be combined with --tail"),
    (("--escalations", "--before-seq", "5"), "--escalations cannot be combined with --before-seq"),
    (("--escalations", "--tail", "1", "--before-seq", "5"), "--escalations cannot be combined with --tail"),
    (("--escalations", "--limit", "0"), "--limit must be at least 1, got 0"),
    (("--escalations", "--after-seq", "-1"), "--after-seq must be 0 or more, got -1"),
    (("--escalations", "--limit", "0", "--tail", "1"), "--limit must be at least 1, got 0"),
    (("{R}", "--escalations", "--tail", "0"), "--tail must be at least 1, got 0"),
    (("{R}", "--escalations", "--tail", "5", "--after-seq", "3"), "--escalations cannot be combined with RUN"),
    (("{R}", "--project", ".", "--tail", "5", "--limit", "2"), "--project requires --escalations"),
)
"""`test_events_refuses_a_bad_form_before_opening_the_db`'s table, `(argv, message)`, with R for `EVENTS_RUN_A`."""

ESCALATIONS_EMPTY = tuple(
    Row(label, argv, answered(), cwd="{plain}", probe=True)
    for label, argv in numbered("escalations-empty", (("events", "--escalations"), ("events", "--escalations", "--project", "{plain}")))
)
"""`am events --escalations`, machine-wide and of an unknown repository, before any run."""

EVENTS_ROWS = (
    Row("help", ("events", "--help"), help_text("--help")),
    Row("here", ("events", "{R}"), answered(), cwd="{root}"),
    Row("there", ("events", "{R}"), answered(), cwd="{plain}"),
    Row("repo-dir", ("events", "{R}", "--repo-dir", "{root}"), usage()),
    Row("unknown-run", ("events", "no-such-run"), refusal("UnknownRunError", EVENTS_UNKNOWN), probe=True),
    *(
        Row(label, ("events", "{R}", "--limit", limit), refusal("CliError", f"--limit must be at least 1, got {limit}"))
        for label, limit in numbered("limit-zero", LIMITS)
    ),
    *(
        Row(label, ("events", "{R}", "--after-seq", seq), refusal("CliError", f"--after-seq must be 0 or more, got {seq}"))
        for label, seq in numbered("after-seq-negative", AFTER_SEQS)
    ),
    Row("tail-unknown", ("events", "no-such-run", "--tail", "2"), refusal("UnknownRunError", EVENTS_UNKNOWN)),
    *(
        Row(label, ("events", "no-such-run", *flags), refusal("UnknownRunError", EVENTS_UNKNOWN))
        for label, flags in numbered("before-seq-unknown", UNKNOWN_BEFORE_SEQ)
    ),
    *(
        Row(label, ("events", "{R}", "--tail", tail), refusal("CliError", f"--tail must be at least 1, got {tail}"))
        for label, tail in numbered("tail-zero", TAILS)
    ),
    *(
        Row(label, ("events", "{R}", "--before-seq", seq), refusal("CliError", f"--before-seq must be at least 1, got {seq}"))
        for label, seq in numbered("before-seq-zero", BEFORE_SEQS)
    ),
    *(Row(label, ("events", "{R}", *flags), refusal("CliError", message)) for label, (flags, message) in numbered("paging", PAGING)),
    *(
        Row(label, ("events", "{R}", *flags), refusal("CliError", message))
        for label, (flags, message) in numbered("value-before-combination", VALUE_FIRST)
    ),
    *(Row(label, ("events", *argv), refusal("CliError", message)) for label, (argv, message) in numbered("form", FORMS)),
)
"""`contract_events`'s commands once R exists, in order."""

EVENTS_EXPECTS = expects_of((*ESCALATIONS_EMPTY, *EVENTS_ROWS))
EVENTS_CREATED = probed((*ESCALATIONS_EMPTY, *EVENTS_ROWS))


def contract_events_failures(value: dict) -> list[str]:
    """Every check of `contract_events` the recording fails; empty when it passed."""
    failures = contract_failures(value, EVENTS_EXPECTS, created=EVENTS_CREATED)
    here, there = entry_of(value, "here"), entry_of(value, "there")
    failures += clause(there["envelope"] == here["envelope"], f"there: {printed(there)}, expected the envelope of here")
    for row in ESCALATIONS_EMPTY:
        entry = entry_of(value, row.label)
        failures += clause(data_of(entry).get("events") == [], f"{row.label}: {printed(entry)}, expected no events")
    return failures


def contract_events(sandbox: Sandbox, pin: Pin) -> dict:
    """`am events --escalations` before any run; run R; then `am events` from two folders and with each refused
    option; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    for row in ESCALATIONS_EMPTY:
        log.row(row, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in EVENTS_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), contract_events_failures)


UNKNOWN_REPO_EXTRAS = ((), ("--phase", "verify"), ("--follow",))
"""`test_logs_on_an_unknown_repo_refuses_and_creates_nothing`'s table: each is run as `am logs nope card --repo-dir
<plain> <extra>`."""

LOGS_ROWS = (
    Row("help", ("logs", "--help"), help_text("--help")),
    Row("unknown-run", ("logs", "no-such-run", "{s1}", "--repo-dir", "{root}"), refusal("UnknownRunError", "no-such-run")),
    *(
        Row(
            label,
            ("logs", "nope", "card", "--repo-dir", "{plain}", *extra),
            refusal("UnknownRunError", "run 'nope' is not in the projection"),
            probe=True,
        )
        for label, extra in numbered("unknown-repo", UNKNOWN_REPO_EXTRAS)
    ),
    Row("unknown-card", ("logs", "{R}", "{s2}", "--repo-dir", "{root}"), refusal("UnknownCardError", "{s2}", "{R}")),
    Row(
        "unknown-phase",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--phase", "reveiw"),
        refusal("UnknownPhaseError", "reveiw", "implement"),
    ),
    Row(
        "unknown-attempt",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--phase", "explore", "--attempt", "9"),
        refusal("UnknownAttemptError", "9"),
    ),
    Row("repo-dir-missing", ("logs", "{R}", "{s1}", "--repo-dir", "{missing}"), refusal("RepoDirError", "missing")),
    Row(
        "step-no-attempt",
        ("logs", "{R}", "{s1}", "--phase", "docs_commit", "--repo-dir", "{root}"),
        refusal("UnknownAttemptError", "has no recorded attempt yet"),
    ),
    *(
        Row(
            label,
            ("logs", "{R}", "{s1}", "--phase", "verify", "--repo-dir", "{root}", "--attempt", attempt),
            refusal("UnknownAttemptError", "recorded attempts: 1"),
        )
        for label, attempt in numbered("step-names-attempts", ("7", "0"))
    ),
    Row(
        "since-offset-no-follow",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--since-offset", "0"),
        refusal("CliError", "--since-offset needs --follow"),
    ),
    Row(
        "since-offset-negative",
        ("logs", "{R}", "{s1}", "--repo-dir", "{root}", "--follow", "--since-offset", "-1"),
        refusal("CliError", "--since-offset must be 0 or more, got -1"),
    ),
)
"""`contract_logs`'s commands once R exists, in order."""

LOGS_EXPECTS = expects_of(LOGS_ROWS)
LOGS_CREATED = probed(LOGS_ROWS)


def contract_logs(sandbox: Sandbox, pin: Pin) -> dict:
    """Run R (s1); then `am logs` of an unknown run, repository, card, phase and attempt, and each refused option;
    return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in LOGS_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), CHECKS["contract_logs"])


PATH_LIKE = ("../escape", "a/b", ".", "..", "")
"""`test_watch_path_like_run_ids_are_unknown_runs`'s run ids."""

SELECTORS = (
    (("no-such-run", "--project", "."), WATCH_PROJECT_WITH_RUN),
    (("no-such-run", "--project", ".", "--all"), WATCH_PROJECT_WITH_RUN),
    (("no-such-run", "--project", ".", "--since", "-1"), WATCH_PROJECT_WITH_RUN),
    (("--project", ".", "--all"), WATCH_PROJECT_WITH_ALL),
    (("--project", ".", "--all-projects"), WATCH_PROJECT_WITH_ALL),
    (("--project", ".", "--all", "--since", "-1"), WATCH_PROJECT_WITH_ALL),
    (("run-a", "--all-projects"), WATCH_EXACTLY_ONE),
    (("run-a", "--all"), WATCH_EXACTLY_ONE),
    ((), WATCH_EXACTLY_ONE),
    (("--since", "-1"), WATCH_EXACTLY_ONE),
    (("--since", "3"), WATCH_EXACTLY_ONE),
)
"""`test_watch_selector_refusals`'s table, `(argv, message)`, one-shot."""

FOLLOW_REFUSED = (
    (("../escape",), "UnknownRunError"),
    (("{R}", "--since", "-1"), "CliError"),
    (("--all", "{R}"), "CliError"),
    ((), "CliError"),
    (("{R}", "--project", "{root}"), "CliError"),
    (("--project", "{root}", "--all-projects"), "CliError"),
)
"""`test_watch_follow_refusal_prints_envelope_and_no_stream`'s further argvs, `(argv, error type)`, each run with
`--follow`."""

FROM_NOW_SINCE = (
    ("{R}", "--from-now", "--since", "0"),
    ("{R}", "--from-now", "--since", "2"),
    ("--all", "--from-now", "--since", "0"),
    ("--project", "{root}", "--from-now", "--since", "0"),
)
"""`test_watch_from_now_refused_with_since`'s argvs, each run with `--follow`."""

SINCE_SEQ_SELECTORS = (("{R}",), ("--all",), ("--project", "{root}"))
"""The selectors of `test_watch_from_now_refused_with_since_seq` and `test_watch_since_seq_negative_refused`."""

FROM_NOW_KEPT = (
    (("no-such-run", "--from-now"), "UnknownRunError"),
    (("../escape", "--from-now"), "UnknownRunError"),
    (("{R}", "--all", "--from-now"), "CliError"),
    (("{R}", "--project", "{root}", "--from-now"), "CliError"),
)
"""`test_watch_from_now_keeps_existing_refusals_and_since_zero`'s refused argvs, `(argv, error type)`, each run with
`--follow`."""

ALL_BEFORE = Row("all-before", ("watch", "--all"), answered(), probe=True)
"""`am watch --all` before any store exists."""

WATCH_ROWS = (
    Row("help", ("watch", "--help"), help_text("--help")),
    Row("unknown-run", ("watch", "no-such-run"), refusal("UnknownRunError", EVENTS_UNKNOWN), probe=True),
    *(
        Row(label, ("watch", run_id), refusal("UnknownRunError", f"run {run_id!r} is not in the projection"))
        for label, run_id in numbered("path-like", PATH_LIKE)
    ),
    Row("since-negative", ("watch", "{R}", "--since", "-1"), refusal("CliError", "--since must be 0 or more, got -1")),
    *(Row(label, ("watch", *argv), refusal("CliError", message)) for label, (argv, message) in numbered("selector", SELECTORS)),
    Row("follow-unknown", ("watch", "no-such-run", "--follow"), refusal("UnknownRunError", EVENTS_UNKNOWN)),
    *(Row(label, ("watch", *argv, "--follow"), refusal(kind)) for label, (argv, kind) in numbered("follow-refused", FOLLOW_REFUSED)),
    *(
        Row(label, ("watch", *argv, "--follow"), refusal("CliError", "--from-now", "--since", "exclusive"))
        for label, argv in numbered("from-now-since", FROM_NOW_SINCE)
    ),
    *(
        Row(label, ("watch", *selector, "--from-now", "--since-seq", seq, "--follow"), refusal("CliError", WATCH_SINCE_SEQ_EXCLUSIVE))
        for label, (selector, seq) in numbered(
            "from-now-since-seq", [(selector, seq) for selector in SINCE_SEQ_SELECTORS for seq in ("0", "2")]
        )
    ),
    *(Row(label, ("watch", *argv, "--follow"), refusal(kind)) for label, (argv, kind) in numbered("from-now-kept", FROM_NOW_KEPT)),
    Row("since-zero", ("watch", "{R}", "--since", "0"), answered()),
    *(
        Row(label, ("watch", *selector, "--since-seq", "-1"), refusal("CliError", "--since-seq must be 0 or more, got -1"))
        for label, selector in numbered("since-seq-negative", SINCE_SEQ_SELECTORS)
    ),
    Row("since-seq-not-int", ("watch", "--all", "--since-seq", "abc"), usage()),
)
"""`contract_watch`'s commands once R exists, in order; a refused `--follow` prints one envelope and no stream."""

WATCH_EXPECTS = expects_of((ALL_BEFORE, *WATCH_ROWS))
WATCH_CREATED = probed((ALL_BEFORE, *WATCH_ROWS))


def contract_watch(sandbox: Sandbox, pin: Pin) -> dict:
    """`am watch --all` before any store; run R (s1); then `am watch` with every refused selector and option, one-shot
    and following; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    before = board_state(sandbox), git_state(sandbox)
    log.row(ALL_BEFORE, {**cards, **places})
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    names = {**cards, **places, **log.names}
    for row in WATCH_ROWS:
        log.row(row, names)
    return checked(contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r])), CHECKS["contract_watch"])


BACKUP_FIRST = (
    Row("help", ("backup", "--help"), help_text("--help")),
    Row("no-database", ("backup", "--out", "{base}/b0.db"), refusal("BackupRefusedError", "no_database"), probe=True),
)
"""`contract_backup`'s commands before any store exists."""

BACKUP_ROWS = (
    Row("explicit", ("backup", "--out", "{b1}"), answered()),
    Row("exists", ("backup", "--out", "{b1}"), refusal("BackupRefusedError", "target_exists")),
    Row("no-target-dir", ("backup", "--out", "{missing}/b.db"), refusal("BackupRefusedError", "no_target_dir")),
)
"""`contract_backup`'s commands once R exists, before the default target."""

BACKUP_PRETTY_ROW = Row("pretty", ("backup", "--out", "{b2}", "--pretty"), answered(), pretty=True)
"""The last command: a backup whose envelope is printed indented."""

BACKUP_EXPECTS = {**expects_of((*BACKUP_FIRST, *BACKUP_ROWS)), "default": answered(), **expects_of((BACKUP_PRETTY_ROW,))}
BACKUP_CREATED = probed(BACKUP_FIRST)
BACKUP_PRETTY = prettied((BACKUP_PRETTY_ROW,))


def stamp_near(path: object, started: datetime, ended: datetime) -> bool:
    """Whether `path` ends in `am-<stamp>.db` whose UTC stamp lies from `started`, to the second, to `ended`."""
    found = BACKUP_STAMP.search(str(path)) if isinstance(path, str) else None
    if found is None:
        return False
    stamp = datetime.strptime(found.group(0), "am-%Y%m%dT%H%M%SZ.db").replace(tzinfo=UTC)
    return started.replace(microsecond=0) <= stamp <= ended


def contract_backup_failures(value: dict) -> list[str]:
    """Every check of `contract_backup` the recording fails; empty when it passed."""
    failures = contract_failures(value, BACKUP_EXPECTS, created=BACKUP_CREATED, pretty=BACKUP_PRETTY)
    known, observed = names_of(value), value["observed"]
    explicit, default, pretty = (entry_of(value, label) for label in ("explicit", "default", "pretty"))
    failures += clause(
        data_of(explicit).get("path") == known.get("b1") and observed.get("size_matches") is True,
        f"explicit: {printed(explicit)} with size_matches {observed.get('size_matches')!r}, expected the path given and its size",
    )
    path = str(data_of(default).get("path"))
    failures += clause(
        path.startswith(f"{known.get('backups')}/am-") and path.endswith(".db") and observed.get("default_stamp_near") is True,
        f"default: {printed(default)} with default_stamp_near {observed.get('default_stamp_near')!r}, expected "
        f"{known.get('backups')}/am-<stamp>.db stamped while it ran",
    )
    failures += clause(data_of(pretty).get("path") == known.get("b2"), f"pretty: {printed(pretty)}, expected the path given")
    return failures


def contract_backup(sandbox: Sandbox, pin: Pin) -> dict:
    """`am backup` before any store; run R (s1); then a backup to a new file, the same file again, a missing folder,
    the default target and `--pretty`; return the body."""
    cards = add_cards(sandbox, CONTRACT_BOARD)
    places = _places(sandbox)
    log = Log(sandbox, pin)
    log.name("b1", str(sandbox.base / "b1.db"))
    log.name("b2", str(sandbox.base / "b2.db"))
    log.name("backups", str(sandbox.data_home / DATA_FOLDER / "backups"))
    before = board_state(sandbox), git_state(sandbox)
    names = {**cards, **places, **log.names}
    for row in BACKUP_FIRST:
        log.row(row, names)
    run_r = _setup_run(log, sandbox, cards["s1"], "R")
    explicit = log.row(BACKUP_ROWS[0], names)
    copy = Path(log.names["b1"])
    size_matches = copy.is_file() and data_of(explicit).get("size_bytes") == copy.stat().st_size
    for row in BACKUP_ROWS[1:]:
        log.row(row, names)
    started = datetime.now(UTC)
    default = log.run("default", "backup")
    ended = datetime.now(UTC)
    log.row(BACKUP_PRETTY_ROW, names)
    observed = {"size_matches": size_matches, "default_stamp_near": stamp_near(data_of(default).get("path"), started, ended)}
    body = contract_body(log, cards, before, recorded_runs(sandbox, pin, [run_r]), **observed)
    return checked(body, contract_backup_failures)


CASES = (
    MilestoneCase(
        "contract_status",
        runs="am status --repo-dir <second> before any run; card runs R here and B in a second repository; am status, runs, "
        "logs, resume, reset, cancel and pause from the wrong, a missing, a file, an empty and no repository; two reads "
        "under another process's write lock",
        leaves="each refusal at exit 3 with its type, creating nothing; each repository sees only its own run; status by id "
        "alone finds either; the readers answer under the lock; am.db made by the first run",
        scenario=contract_status,
        check=contract_status_failures,
    ),
    MilestoneCase(
        "contract_runs",
        runs="am runs --all-projects before any store; R here and B in a second repository; am runs with each refused, "
        "scoped and all-projects option",
        leaves="empty lists creating nothing; --limit and --before refused as their tests name; --all-projects lists B then R "
        "with their repositories, ignoring a missing --repo-dir",
        scenario=contract_runs,
        check=contract_runs_failures,
    ),
    MilestoneCase(
        "contract_events",
        runs="am events --escalations twice before any run; R; am events from two folders, with --repo-dir, and with every "
        "refused value, pairing and form of am's tables",
        leaves="the same envelope from both folders; --repo-dir a usage error; each refusal an envelope at exit 3 with am's "
        "own message; the escalations empty, creating nothing",
        scenario=contract_events,
        check=contract_events_failures,
    ),
    MilestoneCase(
        "contract_logs",
        runs="R; am logs of an unknown run, repository (plain, --phase, --follow), card, phase and attempt, a missing "
        "repository, a step with no attempt, the attempts a step has, and the refused --since-offset",
        leaves="each refusal at exit 3 with its type and the words its test names; the unknown repository creates nothing",
        scenario=contract_logs,
        check=partial(contract_failures, expects=LOGS_EXPECTS, created=LOGS_CREATED),
    ),
    MilestoneCase(
        "contract_watch",
        runs="am watch --all before any store; R; am watch with every refused run id, selector and option of am's tables, "
        "one-shot and following; --since 0",
        leaves="every refusal one envelope at exit 3, a follow included; --since-seq abc a usage error; watch --all and an "
        "unknown run create nothing",
        scenario=contract_watch,
        check=partial(contract_failures, expects=WATCH_EXPECTS, created=WATCH_CREATED),
    ),
    MilestoneCase(
        "contract_backup",
        runs="am backup --out before any store; R; am backup to a new file, the same file, a missing folder, the default "
        "target, and --pretty",
        leaves="no_database creating nothing; the path given and its size; target_exists; no_target_dir; the stamped default "
        "under backups; the pretty envelope indented",
        scenario=contract_backup,
        check=contract_backup_failures,
    ),
)
"""The read commands' cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name."""
