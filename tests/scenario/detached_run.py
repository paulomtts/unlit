"""The `detached_*` scenario family: a detached milestone run and a detached board outlive their parent and leave
their report.

Re-expresses `tests/e2e/test_detached_run.py` of the pinned `am`, on its milestone board (`story_run.build_board`).
a1's implement is held while each case looks at the live child; every other launch passes straight through, so the
stories run one after another and both cases are recorded plainly. It also holds what the detached, live, signal and
timeout families share: the clause helper, the process and file readers, and the board file's stem.
"""

import hashlib
import json
import os
import re
import stat
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    git_state,
    lease_released,
    milestone_args,
    printed,
    run_am,
    run_dir,
    stop_group,
    wait_until,
)
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import REPORT_NAME, build_board

HELD = "implement"
"""The phase a1 is held in while a case looks at the live run."""

RUN_LOG_NAME = "run.log"
"""The file a detached run logs to, in its run folder (pin `detach.RUN_LOG_NAME`)."""

BOARD_LOG_SUFFIX = ".log"
"""What follows a detached board's stem in its log's name (pin `detach.BOARD_LOG_SUFFIX`)."""

BOARD_REPORT_SUFFIX = ".report.json"
"""What follows a detached board's stem in its report's name (pin `detach.BOARD_REPORT_SUFFIX`)."""

BOARD_STEM = re.compile(r"\d{8}T\d{6}Z-(?P<digest>[0-9a-f]{64})")
"""A detached board's raw file stem: the clock stamp, then the sha256 of the resolved root."""

MASKED_STEM = re.compile(r"<board:\d+>")
"""A detached board's file stem once masked by `board-file`."""

PRIVATE_MODE = "0o600"
"""The mode of a detached run's log and report: readable by its owner only."""

MILESTONE_DETACH_KEYS = frozenset({"run_id", "pid", "log", "detached"})
"""The keys of a detached milestone run's envelope data, exactly."""

BOARD_DETACH_KEYS = frozenset({"board", "detached", "pid", "log", "report", "levels"})
"""The keys of a detached board's envelope data, exactly."""


def clause(ok: bool, failure: str) -> list[str]:
    """`[]` when `ok`, else `[failure]`: one clause of a check."""
    return [] if ok else [failure]


def held_failures(held: object, expected: dict) -> list[str]:
    """A `held:` failure when `held` does not hold exactly `expected`'s value for each of its keys."""
    shown = {key: held.get(key) if isinstance(held, dict) else None for key in expected}
    return [] if shown == expected else [f"held: {shown}, expected {expected}"]


def file_mode(path: Path) -> str:
    """The permission bits of `path` as `oct` writes them, `"0o600"` for a file only its owner reads."""
    return oct(stat.S_IMODE(path.stat().st_mode))


def pid_alive(pid: int) -> bool:
    """Whether a process `pid` exists (`os.kill(pid, 0)` succeeds or is refused for permission)."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def session_leader(pid: int) -> bool:
    """Whether `pid` leads a session of its own; false for a process that is gone."""
    try:
        return os.getsid(pid) == pid
    except ProcessLookupError:
        return False


def detached_pid(entry: dict) -> int:
    """The integer `data.pid` of a detach's command entry; an entry without one raises `RecordingError`."""
    pid = data_of(entry).get("pid")
    if type(pid) is not int:
        raise RecordingError(f"am {' '.join(entry['argv'])} printed no data.pid: {printed(entry)}")
    return pid


def only_run(entry: dict) -> str:
    """The id of the one run an `am runs` command entry lists; any other listing raises `RecordingError`."""
    rows = data_of(entry).get("runs") or []
    if len(rows) != 1 or not isinstance(rows[0].get("id"), str):
        raise RecordingError(f"am {' '.join(entry['argv'])} listed {rows}, expected one run")
    return rows[0]["id"]


def wait_file(path: Path, what: str) -> None:
    """Wait until `path` exists; past `drive.WAIT_TIMEOUT` raise `RecordingError` naming `what`."""
    wait_until(lambda: True if path.exists() else None, what)


def read_json(path: Path) -> dict:
    """The JSON object `path` holds."""
    return json.loads(path.read_text(encoding="utf-8"))


def runs_folder(sandbox: Sandbox) -> Path:
    """The folder `am` keeps every run's folder in, under the sandbox's data folder."""
    return sandbox.data_home / "agent-manager" / "runs"


def boards_folder(sandbox: Sandbox) -> Path:
    """The folder a detached board writes its log and report to, under the sandbox's data folder."""
    return sandbox.data_home / "agent-manager" / "boards"


def detached_board_args(sandbox: Sandbox) -> tuple[str, ...]:
    """`am run --board --detach` as `am`'s detached board tests run it: no branch prefix, no slot count."""
    return ("run", "--board", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--verify", VERIFY, "--detach")


def board_stem(path: object, folder: object, suffix: str) -> str | None:
    """The stem of `path` when it is `<folder>/<stem><suffix>` and the stem is a board file's, raw or masked by
    `board-file`; None otherwise."""
    if not isinstance(path, str) or not isinstance(folder, str):
        return None
    prefix = f"{folder}/"
    if not path.startswith(prefix) or not path.endswith(suffix):
        return None
    stem = path[len(prefix) : -len(suffix)]
    return stem if BOARD_STEM.fullmatch(stem) or MASKED_STEM.fullmatch(stem) else None


def digest_matches(sandbox: Sandbox, log: str) -> bool:
    """Whether the digest in a board log's stem is the sha256 of the sandbox repository's resolved path."""
    found = BOARD_STEM.fullmatch(Path(log).name.removesuffix(BOARD_LOG_SUFFIX))
    expected = hashlib.sha256(str(sandbox.root.resolve()).encode()).hexdigest()
    return found is not None and found.group("digest") == expected


def _listed(value: dict, run_id: object) -> list[str]:
    rows = data_of(value["commands"][1]).get("runs") or []
    lease = (rows[0].get("lease") or {}) if len(rows) == 1 else {}
    pid = data_of(value["commands"][0]).get("pid")
    ok = len(rows) == 1 and rows[0].get("id") == run_id and lease.get("pid") == pid and lease.get("live") is True
    return clause(ok, f"listed: {rows}, expected one row of run {run_id} with a live lease held by pid {pid}")


def _released(value: dict, run_id: object) -> list[str]:
    rows = [(row.get("id"), row.get("lease")) for row in data_of(value["listing"]).get("runs") or []]
    return clause(rows == [(run_id, None)], f"released: the final listing shows {rows}, expected run {run_id} with no lease")


def _modes(value: dict) -> list[str]:
    observed = value["observed"]
    modes = (observed.get("log_mode"), observed.get("report_mode"))
    return clause(modes == (PRIVATE_MODE, PRIVATE_MODE), f"modes: log and report {modes}, expected both {PRIVATE_MODE}")


def detached_milestone_failures(value: dict) -> list[str]:
    """Every check of `detached_milestone` the recording fails; empty when it passed."""
    detach = value["commands"][0]
    data, observed = data_of(detach), value["observed"]
    run_id = data.get("run_id")
    report = observed.get("report") or {}
    parked = report.get("data") or {}
    log = f"{observed.get('run_dir')}/{RUN_LOG_NAME}"
    failures = clause(
        answered_ok(detach) and set(data) == MILESTONE_DETACH_KEYS and data.get("detached") is True and data.get("log") == log,
        f"detach: {printed(detach)}, expected exactly run_id, pid, log {log!r} and detached true",
    )
    failures += _modes(value)
    failures += held_failures(observed.get("held"), {"pid_alive": True, "session_leader": True})
    failures += _listed(value, run_id)
    failures += clause(
        report.get("ok") is True and parked.get("done") is True and parked.get("run_id") == run_id,
        f"report: {report}, expected ok, done and run {run_id}",
    )
    failures += _released(value, run_id)
    status = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    failures += clause(status == "done", f"run status: {status!r}, expected 'done'")
    return failures


def detached_board_failures(value: dict) -> list[str]:
    """Every check of `detached_board` the recording fails; empty when it passed."""
    cards = value["cards"]
    detach = value["commands"][0]
    data, observed = data_of(detach), value["observed"]
    rows = data_of(value["commands"][1]).get("runs") or []
    run_id = rows[0].get("id") if len(rows) == 1 else None
    report = observed.get("report") or {}
    payload = report.get("data") or {}
    entries = payload.get("milestones") or []
    entry = entries[0] if len(entries) == 1 and isinstance(entries[0], dict) else {}
    levels = [{"level": 0, "milestones": [cards["milestone"]]}]
    failures = clause(
        answered_ok(detach) and set(data) == BOARD_DETACH_KEYS and data.get("board") is True and data.get("detached") is True
        and data.get("levels") == levels,
        f"detach: {printed(detach)}, expected exactly board, detached, pid, log, report and levels {levels}",
    )
    folder = observed.get("boards_dir")
    log_stem = board_stem(data.get("log"), folder, BOARD_LOG_SUFFIX)
    report_stem = board_stem(data.get("report"), folder, BOARD_REPORT_SUFFIX)
    failures += clause(
        log_stem is not None and log_stem == report_stem and observed.get("digest_matches") is True,
        f"files: log {data.get('log')!r} and report {data.get('report')!r} in {folder!r}, digest matches "
        f"{observed.get('digest_matches')!r}, expected one board stem in both and the project's digest",
    )
    failures += _modes(value)
    failures += held_failures(observed.get("held"), {"pid_alive": True, "session_leader": True, "report_before_release": False})
    failures += _listed(value, run_id)
    shown = (entry.get("milestone_id"), entry.get("status"), entry.get("run_id"))
    failures += clause(
        report.get("ok") is True and payload.get("board") is True and payload.get("ok") is True and len(entries) == 1
        and shown == (cards["milestone"], "done", run_id),
        f"report: {report}, expected ok, the board ok, and one done entry of the milestone run by {run_id}",
    )
    failures += _released(value, run_id)
    return failures


def _body(sandbox: Sandbox, pin: Pin, cards: dict, before: tuple, commands: list, run_id: str, observed: dict) -> dict:
    board, git_section = sides(before, sandbox)
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": observed,
    }


def detached_milestone(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone detached with a1's implement held, look at the live child, release it, and return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    before = board_state(sandbox), git_state(sandbox)
    detach = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--detach"), switches=holds.switches)
    run_id, pid = run_id_of(detach), detached_pid(detach)
    folder = run_dir(sandbox, run_id)
    try:
        holds.wait_held(cards["a1"], HELD)
        held = {"pid_alive": pid_alive(pid), "session_leader": session_leader(pid)}
        held_listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
        holds.release_all()
        wait_file(folder / REPORT_NAME, "the detached run's report.json")
        wait_until(lambda: lease_released(sandbox, pin, run_id), "the detached run to release its lease")
    except BaseException:
        stop_group(pid)
        raise
    finally:
        holds.release_all()
    observed = {
        "run_dir": str(folder),
        "held": held,
        "log_mode": file_mode(folder / RUN_LOG_NAME),
        "report_mode": file_mode(folder / REPORT_NAME),
        "report": read_json(folder / REPORT_NAME),
    }
    return checked(_body(sandbox, pin, cards, before, [detach, held_listing], run_id, observed), detached_milestone_failures)


def detached_board(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the board detached with a1's implement held, look at the live child, release it, and return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    before = board_state(sandbox), git_state(sandbox)
    detach = run_am(sandbox, pin, *detached_board_args(sandbox), switches=holds.switches)
    pid = detached_pid(detach)
    log, report = Path(str(data_of(detach).get("log"))), Path(str(data_of(detach).get("report")))
    try:
        holds.wait_held(cards["a1"], HELD)
        held = {"pid_alive": pid_alive(pid), "session_leader": session_leader(pid), "report_before_release": report.exists()}
        held_listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
        run_id = only_run(held_listing)
        holds.release_all()
        wait_file(report, "the board's report")
        wait_until(lambda: lease_released(sandbox, pin, run_id), "the board's run to release its lease")
    except BaseException:
        stop_group(pid)
        raise
    finally:
        holds.release_all()
    observed = {
        "boards_dir": str(boards_folder(sandbox)),
        "held": held,
        "log_mode": file_mode(log),
        "report_mode": file_mode(report),
        "report": read_json(report),
        "digest_matches": digest_matches(sandbox, str(log)),
    }
    return checked(_body(sandbox, pin, cards, before, [detach, held_listing], run_id, observed), detached_board_failures)


CASES = (
    MilestoneCase(
        "detached_milestone",
        runs="am run --milestone --detach with a1's implement held; am runs while held; release",
        leaves="detach envelope of run_id, pid, log, detached; the child alive and a session leader; listed with its live lease; "
        "log and report 0o600; report ok and done; the lease released; the run done",
        scenario=detached_milestone,
        check=detached_milestone_failures,
    ),
    MilestoneCase(
        "detached_board",
        runs="am run --board --detach (no prefix) with a1's implement held; am runs while held; release",
        leaves="detach envelope of board, detached, pid, log, report, levels; one board stem in log and report; no report before "
        "the release; listed with its live lease; report ok, the board ok, the milestone done by the listed run; the lease released",
        scenario=detached_board,
        check=detached_board_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the run must leave behind."""
