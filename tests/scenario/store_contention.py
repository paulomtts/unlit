"""The `store_*` scenario family: two `am` processes writing one store at once, and a foreign lock past `am`'s retry
budget.

Re-expresses `tests/e2e/test_store_contention.py` of the pinned `am`. `store_two_processes_in_order` runs two milestones
at once as `multi_two_prefixes` does, with `am`'s test's argv, and keeps what `am` promises about the shared journal as
four facts computed from the raw `am events` reads before the board form renumbers `gseq`. `store_busy_exit_3` holds
`am.db`'s write lock from a child process the recorder starts (`DbLock`) while a held card run returns, under `am`'s
default retry budget, which no flag or variable shortens: a pass takes a few minutes. Holding that lock is setup; it
reads no table of `am`'s.
"""

import queue
import subprocess
import sys
import threading
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.scenario.detached_board_pause_resume import build_two_milestone_board
from tests.scenario.detached_run import HELD, clause
from tests.scenario.drive import (
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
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
from tests.scenario.milestone_run import (
    MilestoneCase,
    board_statuses,
    checked,
    listed_run,
    properties_failures,
    recorded_runs,
    run_properties,
    sides,
)
from tests.scenario.multi_process import (
    FIRST_PREFIX,
    PREFIX,
    SECOND_PREFIX,
    card_args,
    error_message,
    formed_two,
    listed_ids,
    run_two_at_once,
    two_run_ids,
    two_runs_failures,
)
from tests.scenario.parallel_milestone import arrived
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import build_board

STORE_FOLDER = "agent-manager"
"""`am`'s folder in the sandbox's data folder."""

STORE_NAME = "am.db"
"""`am`'s one database file (pin `paths.db_path`)."""

STORE_FACTS = ("seqs_from_one", "gseqs_increase", "gseqs_disjoint", "gseqs_interleave")
"""The four facts about two runs' raw journal `store_two_processes_in_order` keeps, in order."""

INTEGRITY_OK = {"checked": True, "reason": None, "mismatches": []}
"""`am status`'s `integrity` for a run whose events agree with its loaded tree (pin `cli.integrity_view`)."""

BUSY_WORDS = "stayed busy or locked"
"""What a `StoreBusyError` message says (pin `store/db.py` l. 288-296)."""

BUSY_OPERATION = "record_"
"""How the write a busy run fails on is named: one of the run's `record_*` writes."""

LOCK_BUSY_TIMEOUT = 5.0
"""Seconds the lock child's own connection waits for the file's lock before it gives up."""

LOCK_LINE_TIMEOUT = 30.0
"""Seconds `DbLock` waits for each line its child prints; it only bounds a broken child."""

HELD_LINE = "held"
RELEASED_LINE = "released"

LOCK_SCRIPT = (
    "import sqlite3, sys\n"
    f"connection = sqlite3.connect(sys.argv[1], timeout={LOCK_BUSY_TIMEOUT}, isolation_level=None)\n"
    "connection.execute('BEGIN IMMEDIATE')\n"
    f"print({HELD_LINE!r}, flush=True)\n"
    "sys.stdin.readline()\n"
    "connection.execute('ROLLBACK')\n"
    f"print({RELEASED_LINE!r}, flush=True)\n"
)
"""The lock child: take the file's write lock, say `held`, wait for a line, roll back, say `released`. It reads no
table."""


def store_path(sandbox: Sandbox) -> Path:
    """`am`'s database in the sandbox's data folder."""
    return sandbox.data_home / STORE_FOLDER / STORE_NAME


class DbLock:
    """A child process holding the write lock of the SQLite file `path` (`BEGIN IMMEDIATE`) until `release`.

    Started at once, with `env`, as `sys.executable -c LOCK_SCRIPT path`. `take` waits for it to say it holds the lock,
    `release` lets it roll back and waits for it to say so and exit. A child that exits, says anything else, or says
    nothing within `line_timeout` makes either raise `RecordingError`, and is killed and reaped first. `close` kills
    and reaps a child still running; it is safe to call again and returns the child's stderr.
    """

    def __init__(self, path: Path, env: Mapping[str, str], line_timeout: float = LOCK_LINE_TIMEOUT) -> None:
        self.path = path
        self._line_timeout = line_timeout
        self._stderr: str | None = None
        self._process = subprocess.Popen(
            [sys.executable, "-c", LOCK_SCRIPT, str(path)],
            env=dict(env),
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        self._lines: queue.Queue[str | None] = queue.Queue()
        self._reader = threading.Thread(target=self._pump, daemon=True)
        self._reader.start()

    @property
    def exited(self) -> bool:
        """Whether the child has ended."""
        return self._process.poll() is not None

    def _pump(self) -> None:
        for line in self._process.stdout:
            self._lines.put(line.rstrip("\n"))
        self._lines.put(None)

    def _expect(self, word: str) -> None:
        try:
            line = self._lines.get(timeout=self._line_timeout)
        except queue.Empty:
            line = f"nothing within {self._line_timeout} seconds"
        if line != word:
            stderr = self.close()
            raise RecordingError(f"the lock on {self.path} answered {line!r}, expected {word!r}; stderr {stderr!r}")

    def take(self) -> None:
        """Return once the child holds the lock."""
        self._expect(HELD_LINE)

    def release(self) -> None:
        """Let the child roll back, and return once it has said so and exited."""
        try:
            self._process.stdin.write("\n")
            self._process.stdin.flush()
        except OSError:
            pass
        self._expect(RELEASED_LINE)
        self._process.wait(timeout=self._line_timeout)

    def close(self) -> str:
        """Kill the child if it still runs, reap it, close its pipes, and return what it wrote to stderr."""
        if self._stderr is None:
            if self._process.poll() is None:
                self._process.kill()
            self._process.wait()
            self._reader.join(timeout=self._line_timeout)
            self._stderr = self._process.stderr.read()
            for stream in (self._process.stdin, self._process.stdout, self._process.stderr):
                try:
                    stream.close()
                except OSError:
                    pass
        return self._stderr


def _ints(events: Sequence[Mapping], key: str) -> list[int]:
    return [event.get(key) for event in events if type(event.get(key)) is int]


def seqs_from_one(events: Sequence[Mapping]) -> bool:
    """Whether the run's `seq`s are exactly 1..n, n at least 1."""
    return bool(events) and [event.get("seq") for event in events] == list(range(1, len(events) + 1))


def gseqs_increase(events: Sequence[Mapping]) -> bool:
    """Whether the run has events and their `gseq`s are ints that strictly increase."""
    gseqs = _ints(events, "gseq")
    return bool(events) and len(gseqs) == len(events) and all(earlier < later for earlier, later in zip(gseqs, gseqs[1:], strict=False))


def gseqs_disjoint(first: Sequence[Mapping], second: Sequence[Mapping]) -> bool:
    """Whether the two runs share no `gseq`."""
    return not set(_ints(first, "gseq")) & set(_ints(second, "gseq"))


def gseqs_interleave(first: Sequence[Mapping], second: Sequence[Mapping]) -> bool:
    """Whether each run committed an event before and after the other: `min(first) < max(second)` and
    `min(second) < max(first)`, both runs having events."""
    one, two = _ints(first, "gseq"), _ints(second, "gseq")
    return bool(one) and bool(two) and min(one) < max(two) and min(two) < max(one)


def store_facts(first: Sequence[Mapping], second: Sequence[Mapping]) -> dict[str, bool]:
    """`STORE_FACTS` of two runs' raw `am events` lists, in that order; the per-run facts hold for both runs."""
    return {
        "seqs_from_one": seqs_from_one(first) and seqs_from_one(second),
        "gseqs_increase": gseqs_increase(first) and gseqs_increase(second),
        "gseqs_disjoint": gseqs_disjoint(first, second),
        "gseqs_interleave": gseqs_interleave(first, second),
    }


def _integrity(run: dict) -> object:
    return data_of(run["reads"]["status"]).get("integrity")


def store_two_processes_in_order_failures(value: dict) -> list[str]:
    """Every check of `store_two_processes_in_order` the recording fails; empty when it passed."""
    store = value["observed"].get("store") or {}
    integrities = [_integrity(run) for run in value["runs"]]
    failures = two_runs_failures(value)
    failures += clause(
        sorted(store) == sorted(STORE_FACTS) and all(store.get(name) is True for name in STORE_FACTS),
        f"store: {store}, expected every one of {list(STORE_FACTS)} true",
    )
    failures += clause(
        len(integrities) == 2 and all(found == INTEGRITY_OK for found in integrities),
        f"integrity: {integrities}, expected {INTEGRITY_OK} for both runs",
    )
    failures += properties_failures(value)
    return failures


def store_busy_exit_3_failures(value: dict) -> list[str]:
    """Every check of `store_busy_exit_3` the recording fails; empty when it passed."""
    cards = value["cards"]
    busy, under, still = value["commands"]
    run_id = under["argv"][1] if len(under["argv"]) > 1 else None
    message = error_message(busy)
    runs = value["runs"]
    final = runs[0]["final_status"]["run"] if runs else None
    a1 = board_statuses(value["board"]["after"], cards).get("a1")
    failures = clause(
        refused_as(busy, "StoreBusyError") and message.startswith(BUSY_OPERATION) and BUSY_WORDS in message,
        f"busy: {printed(busy)}, expected exit 3 refused as StoreBusyError on a record_ write that {BUSY_WORDS}",
    )
    failures += clause(
        answered_ok(under) and answered_ok(still) and data_of(under).get("events") == data_of(still).get("events"),
        f"nothing under the lock: {printed(under)} then {printed(still)}, expected both ok and equal",
    )
    failures += clause(listed_ids(value) == [run_id], f"one run: listed {listed_ids(value)}, expected only {run_id}")
    found = _integrity(runs[0]) if runs else None
    failures += clause(found == INTEGRITY_OK, f"integrity: {found}, expected {INTEGRITY_OK}")
    failures += clause(final != "done" and a1 != "done", f"not done: the run {final!r}, a1 {a1!r} on the board, expected neither done")
    return failures


def store_two_processes_in_order(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two milestones at once with `am`'s test's argv (`m10a`, `m10b`, one slot, no `--isolation`) and an
    implement rendezvous of 2; return the body in the lane and board form, the journal facts computed before it."""
    cards = build_two_milestone_board(sandbox)
    argvs = [
        milestone_args(sandbox, cards["first"], "--max-concurrent", "1", prefix=FIRST_PREFIX),
        milestone_args(sandbox, cards["second"], "--max-concurrent", "1", prefix=SECOND_PREFIX),
    ]
    before = board_state(sandbox), git_state(sandbox)
    commands = run_two_at_once(sandbox, pin, argvs)
    run_ids = two_run_ids(commands)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    first_events, second_events = (ok_data(run["reads"]["events"])["events"] for run in runs)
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
            "properties": run_properties(runs, {}),
            "store": store_facts(first_events, second_events),
        },
    }
    return checked(formed_two(body, cards, run_ids), store_two_processes_in_order_failures)


def store_busy_exit_3(sandbox: Sandbox, pin: Pin) -> dict:
    """Run a1 alone with its implement held; once held, take `am.db`'s write lock, read the run's events, release a1,
    let `am` give up, read the events again, release the lock; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    args = card_args(sandbox, cards["a1"], PREFIX)
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    lock = None
    try:
        holds.wait_held(cards["a1"], HELD)
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        lock = DbLock(store_path(sandbox), sandbox.env)
        lock.take()
        under = run_am(sandbox, pin, "events", run_id)
        holds.release(cards["a1"], HELD)
        busy = finish_am(process, args)
        still = run_am(sandbox, pin, "events", run_id)
        lock.release()
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
        if lock is not None:
            lock.close()
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [busy, under, still],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)]},
    }
    return checked(body, store_busy_exit_3_failures)


CASES = (
    MilestoneCase(
        "store_two_processes_in_order",
        runs="two am run --milestone at once, m10a and m10b, --max-concurrent 1, an implement rendezvous of 2",
        leaves="both done; each run's seq 1..n, gseq strictly increasing, the two runs' gseqs disjoint and interleaved; "
        "integrity checked with no mismatch; four markers; every card done; lane and board form",
        scenario=store_two_processes_in_order,
        check=store_two_processes_in_order_failures,
    ),
    MilestoneCase(
        "store_busy_exit_3",
        runs="am run --card a1 (m10) held in implement; a child holds am.db's write lock; a1 released; am events under the lock "
        "twice; the lock released",
        leaves="exit 3 refused as StoreBusyError on a record_ write; the events unchanged under the lock; one run, integrity "
        "checked with no mismatch; not done",
        scenario=store_busy_exit_3,
        check=store_busy_exit_3_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
