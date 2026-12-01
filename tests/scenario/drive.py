"""Driving the pinned `am` as a command inside a sandbox, and reading what a run left behind.

Every scenario family uses these; the milestone families also use Holds (targeted holds of the stand-in), kill_am and
launches_by_card. `am` is only ever run as `uv run --project <pin> am ...`, in the sandbox's repository unless a
command names another folder, with the sandbox's data folders; the only variables a scenario may add are the
stand-in's switches and `AM_VERIFY_JSON`; the terminal is pinned (`TERMINAL_PINS`) so help text renders alike.
"""

import json
import os
import queue
import shutil
import signal
import subprocess
import threading
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.scenario import recording
from tests.scenario.fake_claude import HOLD_AT_ENV, HOLD_DIR_ENV, HOLD_SUFFIX, RELEASE_SUFFIX, short_id
from tests.scenario.sandbox import STAND_IN_SWITCH_PREFIX, Sandbox, brd, git

AM_TIMEOUT = 600
"""Seconds one `am` command may take before recording fails."""

VERIFY = "git rev-parse --verify HEAD"
"""The verification command a recorded run is given: real and green in a sandbox repository."""

UV_SETTINGS = (("UV_FROZEN", "1"), ("UV_PYTHON_DOWNLOADS", "never"))
"""Set for `am`: `uv` neither rewrites the pin's lock file nor downloads a Python."""

AM_VARIABLE_PREFIX = "AM_"
"""Every variable `am` reads starts with this; none reaches the recorded `am`."""

VERIFY_VARIABLE = "AM_VERIFY_JSON"
"""The one `AM_` variable a scenario may set for `am`: the JSON list of verification commands `--verify-from-env`
reads."""

TERMINAL_VARIABLES = (
    "FORCE_COLOR",
    "PY_COLORS",
    "CLICOLOR_FORCE",
    "GITHUB_ACTIONS",
    "TERMINAL_WIDTH",
    "LINES",
    "COLUMNS",
    "_TYPER_FORCE_DISABLE_TERMINAL",
    "TERM",
)
"""Inherited variables that change how Typer and Rich render help and usage text; none reaches `am` as inherited."""

TERMINAL_PINS = (("COLUMNS", "100"), ("NO_COLOR", "1"), ("TERM", "dumb"), ("PYTHONIOENCODING", "utf-8"))
"""Set for `am`: help and usage text rendered 100 columns wide, with no colour, the same on every machine."""

UNKNOWN_ATTEMPT = "UnknownAttemptError"
"""The error `am logs` refuses a phase with when it has no attempt."""

LINE_TIMEOUT = 60.0
"""Seconds a follower waits for its next line; it only bounds a broken child."""

STOP_TIMEOUT = 10.0
"""Seconds a stopped child gets after `SIGTERM` before its process group is killed."""

WAIT_TIMEOUT = 240.0
"""Seconds `wait_until` waits for its condition; it only bounds a broken run."""

WAIT_POLL = 0.2
"""Seconds between two probes of `wait_until`: a polling cadence, never an ordering."""

FAKE_LOG_NAME = "fake-claude.log"
"""The stand-in's launch log in a run's folder, one JSON line per launch."""

STRAY_NAMES = ("result.json", "prompt.txt", "stdout.log")
"""Run files that must never be found inside a worktree."""

MILESTONE_PREFIX = "m3"
"""The branch prefix every milestone run is given, as `am`'s conftest gives it."""

HOLDS_FOLDER = "holds"
"""The folder, in the sandbox's base folder, where targeted holds announce themselves and wait."""


class RecordingError(RuntimeError):
    """A scenario cannot be recorded: the pin is missing or moved, `am` misbehaved, or a pass check failed."""


@dataclass(frozen=True)
class Pin:
    """The checkout of `am` recordings are made against, and the full sha of its `HEAD`."""

    folder: Path
    commit: str


def am_environment(sandbox: Sandbox, switches: Mapping[str, str] | None = None) -> dict[str, str]:
    """The sandbox's environment without `VIRTUAL_ENV`, every `AM_` variable and every name of `TERMINAL_VARIABLES`,
    with `UV_SETTINGS`, `TERMINAL_PINS` and `switches` set.

    Every name in `switches` must start with `FAKE_CLAUDE_` or be `VERIFY_VARIABLE`; any other raises `RecordingError`
    naming it.
    """
    env = {
        name: value
        for name, value in sandbox.env.items()
        if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX) and name not in TERMINAL_VARIABLES
    }
    env.update(UV_SETTINGS)
    env.update(TERMINAL_PINS)
    for name, value in (switches or {}).items():
        if not name.startswith(STAND_IN_SWITCH_PREFIX) and name != VERIFY_VARIABLE:
            raise RecordingError(f"{name} is not a switch of the stand-in; only {STAND_IN_SWITCH_PREFIX}* may be set for am")
        env[name] = value
    return env


def command_entry(argv: Sequence[str], exit_code: int, stdout: str, stderr: str) -> dict:
    """One command as a recording holds it: its envelope when stdout is one JSON object, else its raw stdout."""
    try:
        parsed = json.loads(stdout)
    except json.JSONDecodeError:
        parsed = None
    if isinstance(parsed, dict):
        return {"argv": list(argv), "exit_code": exit_code, "envelope": parsed, "stdout": None, "stderr": stderr}
    return {"argv": list(argv), "exit_code": exit_code, "envelope": None, "stdout": stdout, "stderr": stderr}


def _am_argv(pin: Pin, env: Mapping[str, str], args: Sequence[str]) -> list[str]:
    uv = shutil.which("uv", path=env.get("PATH", ""))
    if uv is None:
        raise RecordingError("the uv command must be on PATH to record against am")
    return [uv, "run", "--project", str(pin.folder), "am", *args]


def _completed(
    sandbox: Sandbox, pin: Pin, args: Sequence[str], switches: Mapping[str, str] | None, cwd: Path | None, timeout: float
) -> subprocess.CompletedProcess[str]:
    env = am_environment(sandbox, switches)
    try:
        return subprocess.run(
            _am_argv(pin, env, args),
            cwd=sandbox.root if cwd is None else cwd,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise RecordingError(f"am {' '.join(args)} did not finish within {timeout} seconds") from error


def run_am(
    sandbox: Sandbox,
    pin: Pin,
    *args: str,
    switches: Mapping[str, str] | None = None,
    cwd: Path | None = None,
    timeout: float = AM_TIMEOUT,
) -> dict:
    """Run `uv run --project <pin> am <args>` in `cwd` (the sandbox's repository when None) and return its command entry.

    `switches` are the variables a scenario adds for this one command (see `am_environment`). The exit code is
    recorded, not judged. A missing `uv` or a timeout raises `RecordingError`.
    """
    completed = _completed(sandbox, pin, args, switches, cwd, timeout)
    return command_entry(args, completed.returncode, completed.stdout, completed.stderr)


def run_am_with_stdout(
    sandbox: Sandbox,
    pin: Pin,
    *args: str,
    switches: Mapping[str, str] | None = None,
    cwd: Path | None = None,
    timeout: float = AM_TIMEOUT,
) -> tuple[dict, str]:
    """`run_am`'s command entry and the raw stdout it was made from, for a check of how `am` laid the text out."""
    completed = _completed(sandbox, pin, args, switches, cwd, timeout)
    return command_entry(args, completed.returncode, completed.stdout, completed.stderr), completed.stdout


def start_am(sandbox: Sandbox, pin: Pin, *args: str, switches: Mapping[str, str] | None = None) -> subprocess.Popen:
    """Start `am <args>` as `run_am` would, in the background and in a session of its own; the caller stops it."""
    env = am_environment(sandbox, switches)
    return subprocess.Popen(
        _am_argv(pin, env, args),
        cwd=sandbox.root,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        start_new_session=True,
    )


def stop_group(pid: int) -> None:
    """Send `SIGKILL` to the process group led by `pid`, a child the recorder started; a group already gone is fine."""
    try:
        os.killpg(pid, signal.SIGKILL)
    except ProcessLookupError:
        pass


def finish_am(process: subprocess.Popen, args: Sequence[str], timeout: float = AM_TIMEOUT) -> dict:
    """Wait for a child `start_am` started and return its command entry; past `timeout` its group is killed and
    `RecordingError` raised."""
    try:
        stdout, stderr = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired as error:
        stop_group(process.pid)
        process.communicate()
        raise RecordingError(f"am {' '.join(args)} did not finish within {timeout} seconds") from error
    return command_entry(args, process.returncode, stdout, stderr)


def kill_am(process: subprocess.Popen, args: Sequence[str]) -> dict:
    """`SIGKILL` the process group `start_am` started (`uv` and `am`, never the stand-in `am` starts in a session of
    its own), reap it, and return its command entry: exit code -9 and what it printed so far, a killed `am` printing no
    envelope."""
    stop_group(process.pid)
    stdout, stderr = process.communicate()
    return command_entry(args, process.returncode, stdout, stderr)


class Follower:
    """`am watch <target> --follow <args>` running in the background, read one JSON line at a time.

    `target` is `("--all",)` to follow every run, or `(run_id,)` to follow one. A context manager: leaving it stops
    the child. Every line read is kept in `lines`, in order.
    """

    def __init__(
        self,
        sandbox: Sandbox,
        pin: Pin,
        *args: str,
        target: Sequence[str] = ("--all",),
        line_timeout: float = LINE_TIMEOUT,
    ) -> None:
        self.argv = ["watch", *target, "--follow", *args]
        self.lines: list[dict] = []
        self._line_timeout = line_timeout
        self._process = start_am(sandbox, pin, *self.argv)
        self._queue: queue.Queue[str | None] = queue.Queue()
        self._reader = threading.Thread(target=self._pump, daemon=True)
        self._reader.start()

    @property
    def pid(self) -> int:
        """The pid of the child, which leads its own process group."""
        return self._process.pid

    @property
    def exited(self) -> bool:
        """Whether the child has ended."""
        return self._process.poll() is not None

    def _pump(self) -> None:
        for line in self._process.stdout:
            self._queue.put(line)
        self._queue.put(None)

    def _fail(self, why: str) -> RecordingError:
        self.stop()
        return RecordingError(f"am {' '.join(self.argv)} {why}; read so far: {self.lines}")

    def _keep(self, line: str) -> dict:
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            parsed = None
        if not isinstance(parsed, dict):
            raise self._fail(f"printed a line that is not a JSON object: {line!r}")
        self.lines.append(parsed)
        return parsed

    def next_line(self) -> dict:
        """The next stdout line as a JSON object; end of output, another value or no line in time raise
        `RecordingError` and stop the child."""
        try:
            line = self._queue.get(timeout=self._line_timeout)
        except queue.Empty:
            raise self._fail(f"printed no line within {self._line_timeout} seconds") from None
        if line is None:
            raise self._fail("ended its output")
        return self._keep(line)

    def until_gseq(self, last: int) -> list[dict]:
        """The lines up to and including the one whose `gseq` is `last`; a line past it raises `RecordingError`."""
        read: list[dict] = []
        while not read or read[-1].get("gseq") != last:
            line = self.next_line()
            if not isinstance(line.get("gseq"), int) or line["gseq"] > last:
                raise self._fail(f"printed {line} past gseq {last}")
            read.append(line)
        return read

    def interrupt(self, timeout: float = STOP_TIMEOUT) -> dict:
        """End the child as Ctrl-C does and return `{"exit_code", "stderr"}`.

        `SIGINT` goes to the child's process group (`uv` and `am`); a child already gone is fine. Every line still
        printed is read into `lines`, then the child is reaped. A line that is not a JSON object raises
        `RecordingError`; a child still running `timeout` seconds after the signal has its group killed and raises
        `RecordingError` naming `SIGINT`.
        """
        try:
            os.killpg(self._process.pid, signal.SIGINT)
        except ProcessLookupError:
            pass
        try:
            self._process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            stop_group(self._process.pid)
            self._process.wait()
            self.stop()
            raise RecordingError(f"am {' '.join(self.argv)} did not exit within {timeout} seconds of SIGINT") from None
        self._reader.join(timeout=STOP_TIMEOUT)
        while not self._queue.empty():
            line = self._queue.get_nowait()
            if line is not None:
                self._keep(line)
        stderr = self._process.stderr.read()
        self.stop()
        return {"exit_code": self._process.returncode, "stderr": stderr}

    def stop(self) -> None:
        """Stop the child: `SIGTERM` to its process group, `SIGKILL` after `STOP_TIMEOUT`; reap it and join the reader.
        A child that has already ended gets no signal; only what is still open is closed."""
        if self._process.poll() is None:
            try:
                os.killpg(self._process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
            try:
                self._process.wait(timeout=STOP_TIMEOUT)
            except subprocess.TimeoutExpired:
                stop_group(self._process.pid)
                self._process.wait()
        self._reader.join(timeout=STOP_TIMEOUT)
        self._process.stdout.close()
        self._process.stderr.close()

    def __enter__(self) -> "Follower":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.stop()


def wait_until(probe: Callable[[], Any], what: str, timeout: float = WAIT_TIMEOUT, poll: float = WAIT_POLL) -> Any:
    """Call `probe` until it returns something other than `None`, and return that; past `timeout` raise
    `RecordingError("timed out waiting for <what>")`."""
    deadline = time.monotonic() + timeout
    while True:
        found = probe()
        if found is not None:
            return found
        if time.monotonic() >= deadline:
            raise RecordingError(f"timed out waiting for {what}")
        time.sleep(poll)


class Holds:
    """Targeted holds of the stand-in for one scenario: each `(card id, phase)` pair holds that card in that phase.

    `switches` are the stand-in's variables that arm them. A held launch writes `<short>.<phase>.held` holding its pid
    and waits for `<short>.<phase>.release`, both in `folder`.
    """

    def __init__(self, sandbox: Sandbox, pairs: Sequence[tuple[str, str]]) -> None:
        self.folder = sandbox.base / HOLDS_FOLDER
        self.folder.mkdir(parents=True, exist_ok=True)
        self.pairs = [(card, phase) for card, phase in pairs]
        self.switches = {
            HOLD_DIR_ENV: str(self.folder),
            HOLD_AT_ENV: ",".join(f"{short_id(card)}:{phase}" for card, phase in self.pairs),
        }

    def _path(self, card: str, phase: str, suffix: str) -> Path:
        return self.folder / f"{short_id(card)}.{phase}{suffix}"

    def held(self, card: str, phase: str) -> int | None:
        """The pid of the launch holding `card` in `phase`; None while none does."""
        path = self._path(card, phase, HOLD_SUFFIX)
        return int(path.read_text(encoding="utf-8")) if path.is_file() else None

    def wait_held(self, card: str, phase: str, timeout: float = WAIT_TIMEOUT) -> int:
        """Wait until `card` is held in `phase` and return the holding pid; past `timeout` raise `RecordingError`."""
        return wait_until(lambda: self.held(card, phase), f"{short_id(card)}:{phase} held", timeout=timeout)

    def release(self, card: str, phase: str) -> None:
        """Let the launch holding `card` in `phase` go on, or let a later one pass straight through."""
        self._path(card, phase, RELEASE_SUFFIX).write_text("", encoding="utf-8")

    def release_all(self) -> None:
        """Release every pair, held or not, so no stand-in waits out its bound."""
        for card, phase in self.pairs:
            self.release(card, phase)


def milestone_args(
    sandbox: Sandbox, milestone: str, *options: str, verify: Sequence[str] = (VERIFY,), prefix: str = MILESTONE_PREFIX
) -> tuple[str, ...]:
    """`am run --milestone` as `am`'s conftest runs it (`run_milestone_cli`): `--branch-prefix prefix`, one `--verify`
    per command of `verify`, in order, followed by `options`.

    An empty `verify`, or a bare string, raises `RecordingError`; so does an empty `prefix`.
    """
    if isinstance(verify, str):
        raise RecordingError("milestone_args takes a sequence of verify commands, not one string")
    if not verify:
        raise RecordingError("milestone_args needs at least one verify command")
    if not prefix:
        raise RecordingError("milestone_args needs a branch prefix")
    checks = [part for command in verify for part in ("--verify", command)]
    return (
        "run", "--milestone", milestone, "--repo-dir", str(sandbox.root), "--base-branch", "main",
        "--branch-prefix", prefix, *checks, *options,
    )


def board_state(sandbox: Sandbox) -> list[dict]:
    """Every card of the sandbox's board in `brd list`'s order: id, title, status, parent, blockers and comments."""
    return [
        {
            "id": card["id"],
            "title": card["title"],
            "status": card["status"],
            "parent_id": card["parent_id"],
            "blocked_by": card["blocked_by"],
            "comments": [{"author": comment["author"], "body": comment["body"]} for comment in card["comments"]],
        }
        for card in brd(sandbox, "list")
    ]


def board_changes(before: list[dict], after: list[dict]) -> list[dict]:
    """Each card of `after` whose status or comments differ from `before`, in `after`'s order; a new card's old status is None."""
    earlier = {card["id"]: card for card in before}
    changes = []
    for card in after:
        old = earlier.get(card["id"])
        old_status = None if old is None else old["status"]
        old_comments = [] if old is None else old["comments"]
        if old is None or old_status != card["status"] or old_comments != card["comments"]:
            changes.append(
                {
                    "id": card["id"],
                    "title": card["title"],
                    "status": [old_status, card["status"]],
                    "comments_added": card["comments"][len(old_comments) :],
                }
            )
    return changes


def _commits(text: str) -> list[dict]:
    commits = []
    for record in text.split("\x1e"):
        record = record.lstrip("\n")
        if not record:
            continue
        sha, parents, subject, body = record.split("\x1f")
        commits.append({"sha": sha, "parents": parents.split(), "subject": subject, "body": body.rstrip("\n")})
    return commits


def _worktrees(text: str) -> list[dict]:
    worktrees = []
    for block in text.strip().split("\n\n"):
        fields = dict(line.partition(" ")[::2] for line in block.splitlines())
        branch = fields.get("branch")
        worktrees.append(
            {
                "path": fields.get("worktree"),
                "head": fields.get("HEAD"),
                "branch": branch.removeprefix("refs/heads/") if branch else None,
            }
        )
    return worktrees


def git_state(sandbox: Sandbox) -> dict:
    """The sandbox repository's local branches and tips, their logs, which branch holds which, its worktrees and status."""
    env, root = sandbox.env, sandbox.root
    listed = git(env, root, "for-each-ref", "--format=%(refname:lstrip=2) %(objectname)", "refs/heads").splitlines()
    branches = dict(sorted(tuple(line.split(" ")) for line in listed))
    log = {
        name: _commits(git(env, root, "log", "--format=%H%x1f%P%x1f%s%x1f%b%x1e", f"refs/heads/{name}", "--"))
        for name in branches
    }
    contains = {
        name: sorted(
            set(git(env, root, "for-each-ref", f"--merged=refs/heads/{name}", "--format=%(refname:lstrip=2)", "refs/heads").split())
            - {name}
        )
        for name in branches
    }
    return {
        "branches": branches,
        "log": log,
        "contains": contains,
        "worktrees": _worktrees(git(env, root, "worktree", "list", "--porcelain")),
        "status": git(env, root, "status", "--porcelain"),
    }


def git_changes(before: dict, after: dict) -> dict:
    """The branches created, deleted and moved between two `git_state`s, each named by its short name, sorted."""
    old, new = before["branches"], after["branches"]
    return {
        "created": sorted(set(new) - set(old)),
        "deleted": sorted(set(old) - set(new)),
        "moved": {name: [old[name], new[name]] for name in sorted(set(old) & set(new)) if old[name] != new[name]},
    }


def printed(entry: dict) -> str:
    """A command entry's exit code, output and stderr on one line, for a failure message."""
    shown = entry["stdout"] if entry["envelope"] is None else json.dumps(entry["envelope"])
    return f"exit {entry['exit_code']}, stdout {shown!r}, stderr {entry['stderr']!r}"


def answered_ok(entry: dict) -> bool:
    """Whether a command entry exited 0 with an ok envelope."""
    envelope = entry["envelope"]
    return entry["exit_code"] == 0 and isinstance(envelope, dict) and envelope.get("ok") is True


def refused_as(entry: dict, error_type: str, exit_code: int = 3) -> bool:
    """Whether a command entry exited `exit_code` with a failed envelope whose error is `error_type`."""
    envelope = entry["envelope"]
    return (
        entry["exit_code"] == exit_code
        and isinstance(envelope, dict)
        and envelope.get("ok") is False
        and isinstance(envelope.get("error"), dict)
        and envelope["error"].get("type") == error_type
    )


def ok_data(entry: dict) -> Any:
    """The `data` of a command entry whose envelope is ok; any other entry raises `RecordingError` naming the command."""
    envelope = entry["envelope"]
    if not isinstance(envelope, dict) or envelope.get("ok") is not True:
        raise RecordingError(f"am {' '.join(entry['argv'])} did not answer ok: {printed(entry)}")
    return envelope["data"]


def data_of(entry: dict) -> dict:
    """The `data` object of a command entry's envelope, or `{}` when it has none."""
    data = (entry["envelope"] or {}).get("data")
    return data if isinstance(data, dict) else {}


def control_handled(sandbox: Sandbox, pin: Pin, run_id: str, command: str) -> bool | None:
    """True once `am status <run_id>`'s control requests are exactly one `command`, its `handled_at` set; None before.
    A probe for `wait_until`: never recorded."""
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))
    requests = (data_of(status).get("control") or {}).get("requests") or []
    commands = [request.get("command") for request in requests]
    return True if commands == [command] and requests[0].get("handled_at") is not None else None


def lease_released(sandbox: Sandbox, pin: Pin, run_id: str) -> bool | None:
    """True once `am runs` lists `run_id` with no lease; None while it holds one or is not listed. A probe for
    `wait_until`: never recorded."""
    listing = run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))
    rows = [row for row in data_of(listing).get("runs") or [] if row.get("id") == run_id]
    return True if rows and rows[0].get("lease") is None else None


def phase_log_arguments(status_data: dict, subtask: str) -> list[list[str]]:
    """The `logs` options for each phase of `subtask` in `status`'s order: one per agent attempt, one per deterministic phase."""
    arguments: list[list[str]] = []
    for story in status_data["stories"]:
        for node in story["subtasks"]:
            if node["card_id"] != subtask:
                continue
            for phase in node["phases"]:
                if phase["kind"] == "agent":
                    arguments += [["--phase", phase["name"], "--attempt", str(attempt["n"])] for attempt in phase["attempts"]]
                else:
                    arguments.append(["--phase", phase["name"]])
    return arguments


def events_of(events_data: dict) -> list[dict]:
    """The run's events in order, each cut to `recording.EVENT_KEYS`."""
    return [{key: event[key] for key in recording.EVENT_KEYS} for event in events_data["events"]]


def final_status_of(status_data: dict) -> dict:
    """The run's status and each story's, subtask's, phase's and attempt's status, in `status`'s order."""
    return {
        "run": status_data["run"]["status"],
        "stories": [
            {
                "card_id": story["card_id"],
                "status": story["status"],
                "subtasks": [
                    {
                        "card_id": node["card_id"],
                        "status": node["status"],
                        "phases": [
                            {
                                "name": phase["name"],
                                "kind": phase["kind"],
                                "status": phase["status"],
                                "attempts": [
                                    {"n": attempt["n"], "status": attempt["status"], "exit_code": attempt["exit_code"]}
                                    for attempt in phase["attempts"]
                                ],
                            }
                            for phase in node["phases"]
                        ],
                    }
                    for node in story["subtasks"]
                ],
            }
            for story in status_data["stories"]
        ],
    }


def run_section(sandbox: Sandbox, pin: Pin, run_id: str, logs: bool = True) -> dict:
    """One item of a format-2 recording's `runs`: the run's events and final status from `am status` and `am events`,
    and, when `logs`, `am logs` for each subtask of the run and each of its phases."""
    root = str(sandbox.root)
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    events = run_am(sandbox, pin, "events", run_id)
    status_data, events_data = ok_data(status), ok_data(events)
    reads_logs: list[dict] = []
    if logs:
        for story in status_data["stories"]:
            for node in story["subtasks"]:
                subtask = node["card_id"]
                reads_logs.append(run_am(sandbox, pin, "logs", run_id, subtask, "--repo-dir", root))
                for options in phase_log_arguments(status_data, subtask):
                    reads_logs.append(run_am(sandbox, pin, "logs", run_id, subtask, "--repo-dir", root, *options))
    return {
        "run": run_id,
        "events": events_of(events_data),
        "final_status": final_status_of(status_data),
        "reads": {"status": status, "events": events, "logs": reads_logs},
    }


def run_dir(sandbox: Sandbox, run_id: str) -> Path:
    """The folder `am` keeps a run's files in, under the sandbox's data folder."""
    return sandbox.data_home / "agent-manager" / "runs" / run_id


def fake_log(sandbox: Sandbox, run_id: str) -> list[dict]:
    """The stand-in's launch log for the run, one `{"phase", "cwd", "result_path"}` per launch; `[]` when it has none."""
    path = run_dir(sandbox, run_id) / FAKE_LOG_NAME
    if not path.is_file():
        return []
    entries = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    return [{"phase": entry["phase"], "cwd": entry["cwd"], "result_path": entry["result_path"]} for entry in entries]


def launches_by_card(sandbox: Sandbox, run_id: str, cards: Mapping[str, str]) -> dict[str, list[dict]]:
    """The stand-in's log of the run grouped by card, keyed by the card's name in `cards` (by raw id for another card),
    keys sorted, each a list in log order of `{"phase", "attempt", "cwd"}`; `attempt` is the `n` of `<phase>.<n>`.

    Order within a card is fixed by `am`; order between cards is not, so nothing here keeps it.
    """
    names = {card: name for name, card in cards.items()}
    grouped: dict[str, list[dict]] = {}
    for entry in fake_log(sandbox, run_id):
        attempt = Path(entry["result_path"]).parent
        card = attempt.parent.name
        grouped.setdefault(names.get(card, card), []).append(
            {"phase": entry["phase"], "attempt": int(attempt.name.rpartition(".")[2]), "cwd": entry["cwd"]}
        )
    return dict(sorted(grouped.items()))


def worktree_facts(env: Mapping[str, str], path: Path, base: str = "main") -> dict:
    """A worktree's `git status --porcelain`, its tracked files sorted, the commits of `base..HEAD` oldest first with
    the files each touched, and the run files of `STRAY_NAMES` found anywhere in it."""
    revisions = git(env, path, "rev-list", "--reverse", f"{base}..HEAD").split()
    commits = []
    for revision in revisions:
        subject = git(env, path, "show", "-s", "--format=%s", revision).rstrip("\n")
        body = git(env, path, "show", "-s", "--format=%b", revision).rstrip("\n")
        files = sorted(git(env, path, "show", "--name-only", "--format=", revision).split())
        commits.append({"subject": subject, "body": body, "files": files})
    stray = sorted(str(found.relative_to(path)) for name in STRAY_NAMES for found in path.rglob(name))
    return {
        "status": git(env, path, "status", "--porcelain"),
        "files": sorted(git(env, path, "ls-files").splitlines()),
        "commits": commits,
        "stray": stray,
    }
