"""The `feed_*` scenario family: a snapshot from `am runs --all-projects`, then `am watch --all --follow` from its cursor.

Re-expresses `tests/e2e/test_feed_contract.py` of the pinned `am`. That file writes events with a Python child that
imports `am`; here a write is one whole `am run --card` on a fresh subtask whose explore hits a usage limit with
waiting disabled, so it escalates at once and adds one run's events. Every gseq a case expects is read back from `am`,
never computed. Only `feed_snapshot_race` races two processes; it keeps the contract as named properties instead of
the positions where the race landed (see `RACE_PROPERTIES`).
"""

import json
from collections.abc import Callable
from dataclasses import dataclass

from tests.scenario.drive import (
    VERIFY,
    Follower,
    Pin,
    RecordingError,
    answered_ok,
    board_changes,
    board_state,
    data_of,
    finish_am,
    git_changes,
    git_state,
    printed,
    refused_as,
    run_am,
    run_section,
    start_am,
)
from tests.scenario.fake_claude import USAGE_LIMIT_ENV
from tests.scenario.sandbox import Sandbox, add_card

WRITE_LIMIT_LINE = "You've hit your session limit · resets 5pm (UTC)"
"""The line every write's explore prints: `am` waits for no limit by default, so the run escalates at explore."""

WRITE_HITS = 1000
"""Usage-limit hits the stand-in has to spend: more than any case writes."""

HELLO_KEYS = frozenset({"event", "schema", "am", "head", "cursor_reset", "store_id", "runs_dir"})
"""The keys of a follower's first line, exactly."""

REFUSED_ARGS = (
    ("from-now-without-follow", ("--from-now",)),
    ("from-now-with-since-seq", ("--follow", "--from-now", "--since-seq", "0")),
    ("from-now-with-since", ("--follow", "--from-now", "--since", "0")),
    ("since-seq-below-0", ("--follow", "--since-seq", "-1")),
)
"""The `am watch --all` options `am` refuses before streaming, by the id of `am`'s own table row."""

RACE_PROPERTIES = (
    "cursor_within_bounds",
    "listing_matches_cursor",
    "hello_agrees",
    "feed_is_the_rest",
    "partition",
    "since_seq_agrees",
)
"""What `feed_snapshot_race` keeps of each snapshot, every one true in a passing recording: the cursor lies between the
heads before and after the racing write; the listing holds exactly the runs whose `run_upsert` is at or below it; the
hello agrees with it; the follower reads exactly the final events above it; those and the events at or below it are
every event once; and `--since-seq` from it gives the follower's lines."""


@dataclass(frozen=True)
class FeedCase:
    """One case: its scenario name, what it does, and what the feed must show."""

    name: str
    does: str
    shows: str
    scenario: Callable[[Sandbox, Pin], dict]
    check: Callable[[dict], list[str]]


class Feed:
    """One case's sandbox and what it ran: the board, every write, read and follower, and each write's run."""

    def __init__(self, sandbox: Sandbox, pin: Pin, writes: int) -> None:
        self.sandbox, self.pin = sandbox, pin
        milestone = add_card(sandbox, "Milestone 1")
        story = add_card(sandbox, "Story", parent=milestone)
        self.cards = {"milestone": milestone, "story": story}
        self._subtasks = []
        for number in range(1, writes + 1):
            self.cards[f"write {number}"] = add_card(sandbox, f"Write {number}", parent=story)
            self._subtasks.append(self.cards[f"write {number}"])
        self._limit = sandbox.base / "usage-limit.json"
        self._limit.write_text(json.dumps({"explore": {"hits": WRITE_HITS, "line": WRITE_LIMIT_LINE}}), encoding="utf-8")
        self._next = 0
        self.commands: list[dict] = []
        self.streams: list[dict] = []
        self.runs: list[dict] = []
        self.before = board_state(sandbox), git_state(sandbox)

    def _write_args(self) -> list[str]:
        subtask = self._subtasks[self._next]
        self._next += 1
        root = str(self.sandbox.root)
        return ["run", "--card", subtask, "--repo-dir", root, "--base-branch", "main", "--branch-prefix", "m1", "--verify", VERIFY]

    def _ran(self, entry: dict) -> dict:
        run_id = data_of(entry).get("run_id")
        if not isinstance(run_id, str) or entry["exit_code"] != 1 or data_of(entry).get("status") != "escalated":
            raise RecordingError(f"a write did not escalate at its usage limit: {printed(entry)}")
        self.commands.append(entry)
        self.runs.append(run_section(self.sandbox, self.pin, run_id, logs=False))
        return entry

    def write(self) -> dict:
        """One write in the foreground; its command and its run are recorded."""
        return self._ran(run_am(self.sandbox, self.pin, *self._write_args(), switches={USAGE_LIMIT_ENV: str(self._limit)}))

    def start_write(self) -> tuple[object, list[str]]:
        """One write in the background; `finish_write` records it."""
        args = self._write_args()
        return start_am(self.sandbox, self.pin, *args, switches={USAGE_LIMIT_ENV: str(self._limit)}), args

    def finish_write(self, started: tuple[object, list[str]]) -> dict:
        """Wait for a background write and record it as `write` would."""
        process, args = started
        return self._ran(finish_am(process, args))

    def read(self, *args: str, keep: bool = True) -> dict:
        """`am <args>`, recorded unless `keep` is false; an answer that is not ok raises `RecordingError`."""
        entry = run_am(self.sandbox, self.pin, *args)
        if not answered_ok(entry):
            raise RecordingError(f"am {' '.join(args)} did not answer ok: {printed(entry)}")
        if keep:
            self.commands.append(entry)
        return entry

    def snapshot(self, keep: bool = True) -> dict:
        """`am runs --all-projects`'s data."""
        return data_of(self.read("runs", "--all-projects", keep=keep))

    def events(self, *args: str, keep: bool = True) -> list[dict]:
        """The events of the one-shot `am watch --all <args>`."""
        return data_of(self.read("watch", "--all", *args, keep=keep))["events"]

    def follow(self, *args: str) -> Follower:
        """Start `am watch --all --follow <args>` and read its hello; the caller stops it."""
        follower = Follower(self.sandbox, self.pin, *args)
        follower.next_line()
        return follower

    def keep(self, follower: Follower) -> None:
        """Record a follower's argv and every line it read."""
        self.streams.append({"argv": list(follower.argv), "lines": list(follower.lines)})

    def replace_database(self) -> None:
        """Remove `am.db` and its `-wal` and `-shm` siblings, so the next write opens a new database."""
        folder = self.sandbox.data_home / "agent-manager"
        for name in ("am.db", "am.db-wal", "am.db-shm"):
            (folder / name).unlink(missing_ok=True)

    def body(self, observed: dict | None = None) -> dict:
        """The recording body of everything the case ran, with the final listing and the board and git sides."""
        listing = run_am(self.sandbox, self.pin, "runs", "--all-projects")
        board_before, git_before = self.before
        board_after, git_after = board_state(self.sandbox), git_state(self.sandbox)
        return {
            "cards": self.cards,
            "commands": self.commands,
            "streams": self.streams,
            "runs": self.runs,
            "listing": listing,
            "board": {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)},
            "git": {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)},
            "observed": observed or {},
        }


def _entries(value: dict, *prefix: str) -> list[dict]:
    return [entry for entry in value["commands"] if entry["argv"][: len(prefix)] == list(prefix)]


def _snapshots(value: dict) -> list[dict]:
    return [data_of(entry) for entry in _entries(value, "runs", "--all-projects")]


def _one_shots(value: dict) -> list[tuple[list[str], list[dict]]]:
    return [(entry["argv"][2:], data_of(entry).get("events") or []) for entry in _entries(value, "watch", "--all")]


def _gseqs(events: list[dict]) -> list[int]:
    return [event["gseq"] for event in events]


def _hello_problems(stream: dict, where: str) -> list[str]:
    hello = stream["lines"][0] if stream["lines"] else {}
    if set(hello) != HELLO_KEYS or hello.get("event") != "watch" or hello.get("schema") != 2:
        return [f"{where}: hello {hello}, expected a schema 2 watch hello with {sorted(HELLO_KEYS)}"]
    return []


def _writes_escalated(value: dict) -> list[str]:
    bad = [printed(entry) for entry in _entries(value, "run") if data_of(entry).get("status") != "escalated"]
    return [f"writes: {bad}, expected each escalated at its usage limit"] if bad else []


def _base(value: dict) -> list[str]:
    failures = _writes_escalated(value)
    for index, stream in enumerate(value["streams"]):
        failures += _hello_problems(stream, f"streams[{index}]")
    return failures


def _hello(value: dict, index: int) -> dict:
    return value["streams"][index]["lines"][0] if value["streams"][index]["lines"] else {}


def _feed(value: dict, index: int) -> list[dict]:
    return value["streams"][index]["lines"][1:]


def feed_cursor_above_head_failures(value: dict) -> list[str]:
    """Every check of `feed_cursor_above_head` the recording fails; empty when it passed."""
    failures = _base(value)
    snapshot, hello, lines = _snapshots(value)[0], _hello(value, 0), _feed(value, 0)
    head = snapshot["as_of_seq"]
    if (hello.get("cursor_reset"), hello.get("head"), hello.get("store_id")) != (True, head, snapshot["store_id"]):
        failures.append(f"hello: {hello}, expected cursor_reset true at head {head} of store {snapshot['store_id']}")
    (_, since_head), (_, above_new_head) = _one_shots(value)
    if not lines or lines[0]["gseq"] != head + 1 or lines != since_head:
        failures.append(f"feed: gseqs {_gseqs(lines)}, expected exactly the events above {head}, {_gseqs(since_head)}")
    if above_new_head != []:
        failures.append(f"watch above the new head: {_gseqs(above_new_head)}, expected no event")
    return failures


def feed_cursor_at_head_failures(value: dict) -> list[str]:
    """Every check of `feed_cursor_at_head` the recording fails; empty when it passed."""
    failures = _base(value)
    snapshot, hello, lines = _snapshots(value)[0], _hello(value, 0), _feed(value, 0)
    head = snapshot["as_of_seq"]
    if (hello.get("cursor_reset"), hello.get("head")) != (False, head):
        failures.append(f"hello: {hello}, expected cursor_reset false at head {head}")
    ((_, written),) = _one_shots(value)
    if not lines or lines[0]["gseq"] != head + 1 or lines != written:
        failures.append(f"feed: gseqs {_gseqs(lines)}, expected exactly the write's events {_gseqs(written)}")
    return failures


def feed_replaced_larger_failures(value: dict) -> list[str]:
    """Every check of `feed_replaced_larger` the recording fails; empty when it passed."""
    failures = _base(value)
    first, second = _snapshots(value)
    if not second["as_of_seq"] > first["as_of_seq"]:
        failures.append(f"snapshots: head {first['as_of_seq']} then {second['as_of_seq']}, expected the new head above the old")
    if not second["store_id"] or second["store_id"] == first["store_id"]:
        failures.append(f"snapshots: store {first['store_id']} then {second['store_id']}, expected a new store id")
    status = data_of(_entries(value, "status")[0])
    if status.get("store_id") != second["store_id"]:
        failures.append(f"status: store {status.get('store_id')}, expected the new store {second['store_id']}")
    hello, lines = _hello(value, 0), _feed(value, 0)
    if (hello.get("cursor_reset"), hello.get("head"), hello.get("store_id")) != (False, second["as_of_seq"], second["store_id"]):
        failures.append(f"hello: {hello}, expected cursor_reset false at the new head of the new store")
    ((_, everything),) = _one_shots(value)
    newer = [event for event in everything if event["gseq"] > first["as_of_seq"]]
    if lines != newer:
        failures.append(f"feed: gseqs {_gseqs(lines)}, expected the new store's events above the old cursor {_gseqs(newer)}")
    return failures


def feed_replaced_smaller_failures(value: dict) -> list[str]:
    """Every check of `feed_replaced_smaller` the recording fails; empty when it passed."""
    failures = _base(value)
    (first,) = _snapshots(value)
    hello = _hello(value, 0)
    if hello.get("cursor_reset") is not True or not isinstance(hello.get("head"), int) or not hello["head"] < first["as_of_seq"]:
        failures.append(f"hello: {hello}, expected cursor_reset true at a head below the old cursor {first['as_of_seq']}")
    if not hello.get("store_id") or hello.get("store_id") == first["store_id"]:
        failures.append(f"hello: store {hello.get('store_id')}, expected a new store id, not {first['store_id']}")
    return failures


def feed_from_now_failures(value: dict) -> list[str]:
    """Every check of `feed_from_now` the recording fails; empty when it passed."""
    failures = _base(value)
    snapshot, hello, lines = _snapshots(value)[0], _hello(value, 0), _feed(value, 0)
    head = snapshot["as_of_seq"]
    if (hello.get("head"), hello.get("cursor_reset"), hello.get("store_id")) != (head, False, snapshot["store_id"]):
        failures.append(f"hello: {hello}, expected head {head}, cursor_reset false, store {snapshot['store_id']}")
    ((_, later),) = _one_shots(value)
    if lines != later or any(gseq <= head for gseq in _gseqs(lines)):
        failures.append(f"feed: gseqs {_gseqs(lines)}, expected exactly the later writes' events {_gseqs(later)}")
    return failures


def feed_refusals_failures(value: dict) -> list[str]:
    """Every check of `feed_refusals` the recording fails; empty when it passed."""
    failures = _base(value)
    refused = _entries(value, "watch", "--all")
    shown = [entry["argv"][2:] for entry in refused]
    if shown != [list(args) for _, args in REFUSED_ARGS]:
        failures.append(f"refusals: ran {shown}, expected {[list(args) for _, args in REFUSED_ARGS]}")
    for entry in refused:
        if not refused_as(entry, "CliError"):
            failures.append(f"am {' '.join(entry['argv'])}: {printed(entry)}, expected exit 3 refused with CliError")
    before, after = _snapshots(value)
    if before["as_of_seq"] != after["as_of_seq"]:
        failures.append(f"snapshots: head {before['as_of_seq']} then {after['as_of_seq']}, expected it unchanged")
    return failures


def feed_since_seq_resume_failures(value: dict) -> list[str]:
    """Every check of `feed_since_seq_resume` the recording fails; empty when it passed."""
    failures = _base(value)
    heads = [snapshot["as_of_seq"] for snapshot in _snapshots(value)]
    first, second = _feed(value, 0), _feed(value, 1)
    if [_hello(value, 0).get("cursor_reset"), _hello(value, 1).get("cursor_reset")] != [False, False]:
        failures.append("hellos: expected cursor_reset false on both")
    ((_, everything),) = _one_shots(value)
    if len(heads) != 7:
        return [*failures, f"snapshots: {len(heads)} heads, expected one after each of 7 writes"]
    if _gseqs(first) != [event["gseq"] for event in everything if heads[1] < event["gseq"] <= heads[5]]:
        failures.append(f"follower 1: gseqs {_gseqs(first)}, expected the events of writes 3 to 6")
    if _gseqs(second) != [event["gseq"] for event in everything if heads[5] < event["gseq"] <= heads[6]]:
        failures.append(f"follower 2: gseqs {_gseqs(second)}, expected the events of write 7")
    if first + second != everything:
        failures.append("feeds: follower 1 then follower 2 differ from --since-seq after write 2")
    return failures


def _race_properties(snapshot: dict, hello: dict, feed: list[dict], bounds: tuple[int, int], final: list[dict], since: list[dict]) -> dict:
    cursor = snapshot["as_of_seq"]
    upserted = {event["run_id"]: event["gseq"] for event in final if event["event"] == "run_upsert"}
    below = [event for event in final if event["gseq"] <= cursor]
    hello_agrees = hello.get("cursor_reset") is False and hello.get("store_id") == snapshot["store_id"]
    return {
        "cursor_within_bounds": bounds[0] <= cursor <= bounds[1],
        "listing_matches_cursor": {run["id"] for run in snapshot["runs"]} == {run for run, gseq in upserted.items() if gseq <= cursor},
        "hello_agrees": hello_agrees and hello.get("head", -1) >= cursor,
        "feed_is_the_rest": feed == [event for event in final if event["gseq"] > cursor],
        "partition": set(_gseqs(below)).isdisjoint(_gseqs(feed)) and sorted(_gseqs(below) + _gseqs(feed)) == _gseqs(final),
        "since_seq_agrees": since == feed,
    }


def feed_snapshot_race_failures(value: dict) -> list[str]:
    """Every check of `feed_snapshot_race` the recording fails; empty when it passed."""
    failures = _base(value)
    properties = value["observed"].get("properties", {})
    for name in ("snapshot 1", "snapshot 2"):
        held = properties.get(name, {})
        if set(held) != set(RACE_PROPERTIES) or not all(held.values()):
            failures.append(f"observed.properties[{name!r}] is {held}, expected every one of {RACE_PROPERTIES} true")
    if len(value["streams"]) != 1 or _feed(value, 0) != []:
        failures.append("streams: expected only the follower started after the write, with no event line")
    return failures


def feed_cursor_above_head(sandbox: Sandbox, pin: Pin) -> dict:
    """Follow from a cursor 5 above head, write once, and read the feed; return the recording body."""
    feed = Feed(sandbox, pin, writes=4)
    for _ in range(3):
        feed.write()
    head = feed.snapshot()["as_of_seq"]
    with feed.follow("--since-seq", str(head + 5)) as follower:
        feed.write()
        new_head = feed.snapshot(keep=False)["as_of_seq"]
        follower.until_gseq(new_head)
        feed.keep(follower)
    feed.events("--since-seq", str(head))
    feed.events("--since-seq", str(new_head + 5))
    return _checked(feed.body(), feed_cursor_above_head_failures)


def feed_cursor_at_head(sandbox: Sandbox, pin: Pin) -> dict:
    """Follow from head, write once, and read the feed; return the recording body."""
    feed = Feed(sandbox, pin, writes=4)
    for _ in range(3):
        feed.write()
    head = feed.snapshot()["as_of_seq"]
    with feed.follow("--since-seq", str(head)) as follower:
        feed.write()
        new_head = feed.snapshot(keep=False)["as_of_seq"]
        follower.until_gseq(new_head)
        feed.keep(follower)
    feed.events("--since-seq", str(head))
    return _checked(feed.body(), feed_cursor_at_head_failures)


def feed_replaced_larger(sandbox: Sandbox, pin: Pin) -> dict:
    """Write, snapshot, replace the database, write twice, and follow from the old cursor; return the recording body."""
    feed = Feed(sandbox, pin, writes=3)
    feed.write()
    old = feed.snapshot()["as_of_seq"]
    feed.replace_database()
    feed.write()
    feed.write()
    new_head = feed.snapshot()["as_of_seq"]
    feed.read("status", feed.runs[-1]["run"])
    with feed.follow("--since-seq", str(old)) as follower:
        follower.until_gseq(new_head)
        feed.keep(follower)
    feed.events()
    return _checked(feed.body(), feed_replaced_larger_failures)


def feed_replaced_smaller(sandbox: Sandbox, pin: Pin) -> dict:
    """Write twice, snapshot, replace the database, write once, and follow from the old cursor; return the recording body."""
    feed = Feed(sandbox, pin, writes=3)
    feed.write()
    feed.write()
    old = feed.snapshot()["as_of_seq"]
    feed.replace_database()
    feed.write()
    with feed.follow("--since-seq", str(old)) as follower:
        feed.keep(follower)
    return _checked(feed.body(), feed_replaced_smaller_failures)


def feed_from_now(sandbox: Sandbox, pin: Pin) -> dict:
    """Write three times, snapshot, follow from now, write twice, and read the feed; return the recording body."""
    feed = Feed(sandbox, pin, writes=5)
    for _ in range(3):
        feed.write()
    head = feed.snapshot()["as_of_seq"]
    with feed.follow("--from-now") as follower:
        feed.write()
        feed.write()
        new_head = feed.snapshot(keep=False)["as_of_seq"]
        follower.until_gseq(new_head)
        feed.keep(follower)
    feed.events("--since-seq", str(head))
    return _checked(feed.body(), feed_from_now_failures)


def feed_refusals(sandbox: Sandbox, pin: Pin) -> dict:
    """Write once, then run each refused `am watch --all` option set; return the recording body."""
    feed = Feed(sandbox, pin, writes=1)
    feed.write()
    feed.snapshot()
    for _, args in REFUSED_ARGS:
        feed.commands.append(run_am(sandbox, pin, "watch", "--all", *args))
    feed.snapshot()
    return _checked(feed.body(), feed_refusals_failures)


def feed_since_seq_resume(sandbox: Sandbox, pin: Pin) -> dict:
    """Follow from write 2's head through writes 3 to 6, stop, write once more and resume from the last gseq read;
    return the recording body."""
    feed = Feed(sandbox, pin, writes=7)
    heads = []
    for _ in range(4):
        feed.write()
        heads.append(feed.snapshot()["as_of_seq"])
    with feed.follow("--since-seq", str(heads[1])) as first:
        first.until_gseq(heads[3])
        for _ in range(2):
            feed.write()
            heads.append(feed.snapshot()["as_of_seq"])
        first.until_gseq(heads[5])
        feed.keep(first)
    last = first.lines[-1]["gseq"]
    feed.write()
    heads.append(feed.snapshot()["as_of_seq"])
    with feed.follow("--since-seq", str(last)) as second:
        second.until_gseq(heads[6])
        feed.keep(second)
    feed.events("--since-seq", str(heads[1]))
    return _checked(feed.body(), feed_since_seq_resume_failures)


def feed_snapshot_race(sandbox: Sandbox, pin: Pin) -> dict:
    """Snapshot and follow while a write runs, and again after it; return the recording body.

    Where the first snapshot lands depends on timing, so its read and its follower's lines are not recorded: the
    contract each snapshot must keep is recorded as `RACE_PROPERTIES` in `observed.properties`.
    """
    feed = Feed(sandbox, pin, writes=2)
    feed.write()
    before = feed.snapshot(keep=False)["as_of_seq"]
    started = feed.start_write()
    try:
        racing = feed.snapshot(keep=False)
        first = feed.follow("--since-seq", str(racing["as_of_seq"]))
    except BaseException:
        finish_am(*started)
        raise
    with first:
        feed.finish_write(started)
        settled = feed.snapshot()
        after = settled["as_of_seq"]
        with feed.follow("--since-seq", str(after)) as second:
            feed.keep(second)
            hellos = [first.lines[0], second.lines[0]]
            first_feed = first.until_gseq(after) if racing["as_of_seq"] < after else []
        final = feed.events()
        since = [feed.events("--since-seq", str(snapshot["as_of_seq"]), keep=False) for snapshot in (racing, settled)]
    properties = {
        name: _race_properties(snapshot, hello, lines, (before, after), final, since_feed)
        for name, snapshot, hello, lines, since_feed in (
            ("snapshot 1", racing, hellos[0], first_feed, since[0]),
            ("snapshot 2", settled, hellos[1], [], since[1]),
        )
    }
    return _checked(feed.body({"properties": properties}), feed_snapshot_race_failures)


def _checked(body: dict, check: Callable[[dict], list[str]]) -> dict:
    failures = check(body)
    if failures:
        raise RecordingError(failures[0])
    return body


CASES = (
    FeedCase(
        "feed_snapshot_race",
        does="seed write; snapshot and follow while a second write runs, and again after it",
        shows="for each snapshot, every one of RACE_PROPERTIES true",
        scenario=feed_snapshot_race,
        check=feed_snapshot_race_failures,
    ),
    FeedCase(
        "feed_cursor_above_head",
        does="three writes; follow --since-seq head + 5; one write",
        shows="cursor_reset true at head; the feed starts at head + 1; nothing above the new head + 5",
        scenario=feed_cursor_above_head,
        check=feed_cursor_above_head_failures,
    ),
    FeedCase(
        "feed_cursor_at_head",
        does="three writes; follow --since-seq head; one write",
        shows="cursor_reset false at head; the feed is exactly the write's events",
        scenario=feed_cursor_at_head,
        check=feed_cursor_at_head_failures,
    ),
    FeedCase(
        "feed_replaced_larger",
        does="one write; snapshot; delete am.db; two writes; follow from the old cursor",
        shows="a new store id in the snapshot, status and hello; cursor_reset false; the new events above the cursor",
        scenario=feed_replaced_larger,
        check=feed_replaced_larger_failures,
    ),
    FeedCase(
        "feed_replaced_smaller",
        does="two writes; snapshot; delete am.db; one write; follow from the old cursor",
        shows="cursor_reset true at the smaller new head; a new store id",
        scenario=feed_replaced_smaller,
        check=feed_replaced_smaller_failures,
    ),
    FeedCase(
        "feed_from_now",
        does="three writes; snapshot; follow --from-now; two writes",
        shows="hello at the snapshot's head; the feed is exactly the later writes' events",
        scenario=feed_from_now,
        check=feed_from_now_failures,
    ),
    FeedCase(
        "feed_refusals",
        does="one write; each option set of REFUSED_ARGS",
        shows="each exit 3 with one CliError envelope; head unchanged",
        scenario=feed_refusals,
        check=feed_refusals_failures,
    ),
    FeedCase(
        "feed_since_seq_resume",
        does="four writes; follow from write 2's head; two writes; stop; one write; follow from the last gseq read",
        shows="no gap and no repeat across the two followers, equal to --since-seq after write 2",
        scenario=feed_since_seq_resume,
        check=feed_since_seq_resume_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the feed must show."""
