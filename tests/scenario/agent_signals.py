"""The `signals_*` scenario family: an agent's `pkill -f` cannot reach the `am` engine, unisolated or under `bwrap`,
foreground or detached.

Re-expresses `tests/e2e/test_agent_signals.py` of the pinned `am`, on its milestone board, story A (a1 then a2). The
verify command is a green `test -n am-a6-<uuid hex>`, new per pass, and a sleeper the scenario starts carries it in its
own command line; the stand-in's pkill marker makes every implement run `pkill -f` on that pattern (and on `''` under
`bwrap` only). a1's implement is held while the engine's `/proc/<pid>/cmdline` is read. The unisolated case runs
detached where `am`'s test runs it in the foreground: `uv`, the recorder's parent of a foreground `am`, keeps the verify
text in its own command line, so the agent's pattern would reach it, a process `am`'s test does not have. Recorded
plainly: one subtask at a time.
"""

import json
import shutil
import subprocess
import sys
import uuid
from collections.abc import Sequence
from pathlib import Path

from tests.scenario.detached_run import HELD, clause, detached_pid, pid_alive, read_json, session_leader, wait_file
from tests.scenario.drive import (
    FAKE_LOG_NAME,
    MILESTONE_PREFIX,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    lease_released,
    printed,
    run_am,
    run_dir,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import PKILL_MARKER
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import REPORT_NAME, build_board

FROM_ENV_FLAG = b"--verify-from-env"
"""The hidden flag the engine re-executes itself with (pin `argv_guard.FROM_ENV_FLAG`)."""

VERIFY_FLAG = b"--verify"
"""The flag whose value the engine strips from its own command line (pin `argv_guard.VERIFY_FLAG`)."""

ENGINE_FACTS = ("has_from_env_flag", "no_verify_flag", "no_verify_equals", "no_verify_text", "no_verify_tail")
"""What a neutral engine command line holds, each true (`am`'s `_assert_neutral`)."""

SIGTERM_EXIT = -15
"""The sleeper's return code once a `pkill -f`, which sends `SIGTERM`, killed it."""

UNISOLATED = "none"
"""The isolation under which the agent shares the engine's process namespace."""

BWRAP = "bwrap"
"""The isolation under which the agent runs in a PID namespace of its own."""


def verify_text() -> str:
    """A real, green command no other process on this host has in its argv: `test -n am-a6-<uuid4 hex>`."""
    return f"test -n am-a6-{uuid.uuid4().hex}"


def marker_patterns(isolation: str, verify: str) -> list[str]:
    """The pkill marker's patterns for `isolation`: `[verify]` unisolated, `[verify, ""]` under `bwrap` only."""
    return [verify] if isolation == UNISOLATED else [verify, ""]


def write_pkill_marker(sandbox: Sandbox, patterns: Sequence[str]) -> Path:
    """Write the stand-in's pkill marker, the JSON list `patterns`, to the sandbox repository's git folder; return it."""
    path = sandbox.root / ".git" / PKILL_MARKER
    path.write_text(json.dumps(list(patterns)), encoding="utf-8")
    return path


def require_bwrap(sandbox: Sandbox) -> None:
    """Raise `RecordingError` unless `bwrap` is on the sandbox's `PATH`: these cases never skip."""
    if shutil.which(BWRAP, path=sandbox.env.get("PATH", "")) is None:
        raise RecordingError("the bwrap CLI must be on PATH to record the agent-signal cases")


def start_sleeper(verify: str) -> subprocess.Popen:
    """A sleeper whose command line holds `verify`, in a session of its own, with no stdin or output."""
    return subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(600)", verify],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def engine_facts(pid: int, verify: str) -> dict[str, bool]:
    """`ENGINE_FACTS` of `/proc/<pid>/cmdline`: the hidden flag is a token; `--verify` is not; no token starts with
    `--verify=`; neither `verify` nor its last word is anywhere in it."""
    raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    tokens = raw.split(b"\0")
    return {
        "has_from_env_flag": FROM_ENV_FLAG in tokens,
        "no_verify_flag": VERIFY_FLAG not in tokens,
        "no_verify_equals": not any(token.startswith(VERIFY_FLAG + b"=") for token in tokens),
        "no_verify_text": verify.encode() not in raw,
        "no_verify_tail": verify.split()[-1].encode() not in raw,
    }


def leased_run(sandbox: Sandbox, pin: Pin) -> dict | None:
    """The one row `am runs` lists once it holds a lease; None before. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    return rows[0] if len(rows) == 1 and isinstance(rows[0].get("lease"), dict) else None


def implement_pkills(sandbox: Sandbox, run_id: str) -> list:
    """Each implement's `pkill` record in the stand-in's raw log of the run, in log order; None for an implement that
    ran no pkill; `[]` when the run has no log."""
    path = run_dir(sandbox, run_id) / FAKE_LOG_NAME
    if not path.is_file():
        return []
    entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [entry.get("pkill") for entry in entries if entry.get("phase") == "implement"]


def launcher_of(run: dict) -> str | None:
    """`config.launcher` of the first `run_upsert` in a run section's `am events` read."""
    events = data_of(run["reads"]["events"]).get("events") or []
    first = next((event for event in events if event.get("event") == "run_upsert"), {})
    return ((first.get("payload") or {}).get("config") or {}).get("launcher")


def verify_of(entry: dict) -> str | None:
    """The value after `--verify` in a command entry's argv; None when it has none."""
    argv = entry["argv"]
    return argv[argv.index("--verify") + 1] if "--verify" in argv[:-1] else None


def _isolated(verify: object) -> list[dict]:
    return [{"pattern": verify, "returncode": 1}, {"pattern": "", "returncode": 0}]


def _shared(value: dict, held: dict, launcher: str, pkills: list, exit_code: object) -> list[str]:
    observed = value["observed"]
    engine = observed.get("engine") or {}
    neutral = all(engine.get(fact) is True for fact in ENGINE_FACTS)
    failures = clause(neutral, f"neutral: engine {engine}, expected every one of {list(ENGINE_FACTS)} true")
    found_held = observed.get("held") or {}
    shown = {key: found_held.get(key) for key in held}
    failures += clause(shown == held, f"neutral: held {shown}, expected {held}")
    stand_in = observed.get("stand_in") or {}
    failures += clause(
        stand_in.get("alive_while_held") is True and stand_in.get("exit") == exit_code and "exit" in stand_in,
        f"stand-in: {stand_in}, expected alive while held and exit {exit_code!r}",
    )
    found = launcher_of(value["runs"][0]) if value["runs"] else None
    failures += clause(found == launcher, f"launcher: {found!r}, expected {launcher!r}")
    failures += clause(observed.get("pkills") == pkills, f"pkills: {observed.get('pkills')}, expected {pkills}")
    return failures


def _detached(value: dict) -> list[str]:
    detach = value["commands"][0]
    report = value["observed"].get("report") or {}
    failures = clause(answered_ok(detach) and data_of(detach).get("detached") is True, f"detach: {printed(detach)}, expected detached")
    failures += clause(
        report.get("ok") is True and (report.get("data") or {}).get("done") is True,
        f"report: {report}, expected ok and done",
    )
    return failures


DETACHED_HELD = {"pid_alive": True, "session_leader": True, "lease_is_envelope_pid": True}
"""What a detached case reads of the engine while a1 is held."""


def signals_unisolated_detached_failures(value: dict) -> list[str]:
    """Every check of `signals_unisolated_detached` the recording fails; empty when it passed."""
    verify = verify_of(value["commands"][0])
    run_id = data_of(value["commands"][0]).get("run_id")
    pkills = [[{"pattern": verify, "returncode": 0}], [{"pattern": verify, "returncode": 1}]]
    failures = _detached(value)
    failures += _shared(value, DETACHED_HELD, "direct", pkills, SIGTERM_EXIT)
    final = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    rows = [(row.get("id"), row.get("lease")) for row in data_of(value["listing"]).get("runs") or []]
    failures += clause(final == "done" and rows == [(run_id, None)], f"final: status {final!r} and listing {rows}, expected done, no lease")
    return failures


def signals_bwrap_foreground_failures(value: dict) -> list[str]:
    """Every check of `signals_bwrap_foreground` the recording fails; empty when it passed."""
    run = value["commands"][0]
    verify = verify_of(run)
    failures = clause(
        answered_ok(run) and data_of(run).get("done") is True,
        f"run: {printed(run)}, expected exit 0 (the engine neither SIGTERM'd nor SIGKILL'd) and done",
    )
    failures += _shared(value, {"pid_alive": True}, BWRAP, [_isolated(verify), _isolated(verify)], None)
    return failures


def signals_bwrap_detached_failures(value: dict) -> list[str]:
    """Every check of `signals_bwrap_detached` the recording fails; empty when it passed."""
    verify = verify_of(value["commands"][0])
    failures = _detached(value)
    failures += _shared(value, DETACHED_HELD, BWRAP, [_isolated(verify), _isolated(verify)], None)
    return failures


def _story_args(sandbox: Sandbox, story: str, verify: str, isolation: str, detached: bool) -> tuple[str, ...]:
    args = (
        "run", "--story", story, "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", MILESTONE_PREFIX,
        "--verify", verify, "--isolation", isolation,
    )
    return (*args, "--detach") if detached else args


def _signal_case(sandbox: Sandbox, pin: Pin, isolation: str, detached: bool) -> dict:
    require_bwrap(sandbox)
    cards = build_board(sandbox)
    verify = verify_text()
    write_pkill_marker(sandbox, marker_patterns(isolation, verify))
    holds = Holds(sandbox, [(cards["a1"], HELD)])
    args = _story_args(sandbox, cards["A"], verify, isolation, detached)
    before = board_state(sandbox), git_state(sandbox)
    sleeper = start_sleeper(verify)
    process, pid = None, None
    try:
        if detached:
            run = run_am(sandbox, pin, *args, switches=holds.switches)
            pid = detached_pid(run)
        else:
            process = start_am(sandbox, pin, *args, switches=holds.switches)
        holds.wait_held(cards["a1"], HELD)
        row = wait_until(lambda: leased_run(sandbox, pin), "the run's lease")
        run_id, engine = row["id"], row["lease"]["pid"]
        facts = engine_facts(engine, verify)
        held = {"pid_alive": pid_alive(engine)}
        if detached:
            held |= {"session_leader": session_leader(engine), "lease_is_envelope_pid": engine == pid}
        alive_while_held = sleeper.poll() is None
        holds.release_all()
        if process is not None:
            run = finish_am(process, args)
        else:
            if isolation == UNISOLATED:
                wait_until(lambda: True if sleeper.poll() is not None else None, "the sleeper to die to a1's pkill")
            wait_file(run_dir(sandbox, run_id) / REPORT_NAME, "the detached run's report.json")
            wait_until(lambda: lease_released(sandbox, pin, run_id), "the detached run to release its lease")
        stand_in = {"alive_while_held": alive_while_held, "exit": sleeper.poll()}
    except BaseException:
        if pid is not None:
            stop_group(pid)
        raise
    finally:
        holds.release_all()
        if process is not None and process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        stop_group(sleeper.pid)
        sleeper.wait()
    observed = {"engine": facts, "held": held, "stand_in": stand_in, "pkills": implement_pkills(sandbox, run_id)}
    if detached:
        observed["report"] = read_json(run_dir(sandbox, run_id) / REPORT_NAME)
    board, git_section = sides(before, sandbox)
    return {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": observed,
    }


def signals_unisolated_detached(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story A detached with `--isolation none`, the marker `[V]`; read the engine while a1 is held; release; the
    sleeper dies to a1's pkill and the engine does not; return the body."""
    return checked(_signal_case(sandbox, pin, UNISOLATED, detached=True), signals_unisolated_detached_failures)


def signals_bwrap_foreground(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story A in the foreground under `--isolation bwrap`, the marker `[V, ""]`; read the engine while a1 is held;
    release; neither the sleeper nor the engine is reached; return the body."""
    return checked(_signal_case(sandbox, pin, BWRAP, detached=False), signals_bwrap_foreground_failures)


def signals_bwrap_detached(sandbox: Sandbox, pin: Pin) -> dict:
    """Run story A detached under `--isolation bwrap`, the marker `[V, ""]`; read the engine while a1 is held; release;
    neither the sleeper nor the engine is reached; return the body."""
    return checked(_signal_case(sandbox, pin, BWRAP, detached=True), signals_bwrap_detached_failures)


CASES = (
    MilestoneCase(
        "signals_unisolated_detached",
        runs="a sleeper holding V; am run --story A --verify V --isolation none --detach, the marker [V]; engine read while a1 is "
        "held; release",
        leaves="the engine's command line neutral, alive and a session leader; the sleeper killed by SIGTERM; a1's pkill matched, "
        "a2's did not; launcher direct; report done; the lease released",
        scenario=signals_unisolated_detached,
        check=signals_unisolated_detached_failures,
    ),
    MilestoneCase(
        "signals_bwrap_foreground",
        runs="a sleeper holding V; am run --story A --verify V --isolation bwrap, the marker [V, '']; engine read while a1 is held; "
        "release",
        leaves="exit 0, done; the engine's command line neutral; the sleeper alive; each implement's V pkill matched nothing and "
        "its '' pkill matched inside the namespace; launcher bwrap",
        scenario=signals_bwrap_foreground,
        check=signals_bwrap_foreground_failures,
    ),
    MilestoneCase(
        "signals_bwrap_detached",
        runs="a sleeper holding V; am run --story A --verify V --isolation bwrap --detach, the marker [V, '']; engine read while a1 "
        "is held; release",
        leaves="the lease pid is the envelope's, a session leader, its command line neutral; the sleeper alive; the bwrap pkills "
        "as in the foreground; launcher bwrap; report done",
        scenario=signals_bwrap_detached,
        check=signals_bwrap_detached_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the run must leave behind."""
