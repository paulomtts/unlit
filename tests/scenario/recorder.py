"""Recording scenarios against the pinned `am`, run as a command inside a sandbox.

`am` is only ever run as `uv run --project <UNLIT_PIN_AM> am ...`, with the sandbox's private data folders. Each
scenario runs twice, in two fresh sandboxes, and each pass is masked; the recording is written only when both passes
pass their checks and their masked texts are identical, and otherwise nothing is written for it. Started by the record
command, never by `pytest`:

    UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder [SCENARIO ...]
"""

import difflib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tests.scenario import recording
from tests.scenario.masking import MaskError, mask
from tests.scenario.recording import PIN_COMMIT
from tests.scenario.sandbox import Sandbox, SandboxError, add_card, brd, build_sandbox, git

PIN_VARIABLE = "UNLIT_PIN_AM"
"""The variable naming the checkout of `am` to record against."""

RECORD_COMMAND = f"{PIN_VARIABLE}=<a clean checkout of am at {PIN_COMMIT}> uv run python -m tests.scenario.recorder [SCENARIO ...]"
"""The one command that records scenarios."""

AM_TIMEOUT = 600
"""Seconds one `am` command may take before recording fails."""

DIFF_LINES = 20
"""The most lines of the diff between two passes that differ a failure shows."""

VERIFY = "git rev-parse --verify HEAD"
"""The verification command a recorded run is given: real and green in a sandbox repository."""

UV_SETTINGS = (("UV_FROZEN", "1"), ("UV_PYTHON_DOWNLOADS", "never"))
"""Set for `am`: `uv` neither rewrites the pin's lock file nor downloads a Python."""

AM_VARIABLE_PREFIX = "AM_"
"""Every variable `am` reads starts with this; none reaches the recorded `am`."""

UNKNOWN_ATTEMPT = "UnknownAttemptError"
"""The error `am logs` refuses a phase with when it has no attempt."""


class RecordingError(RuntimeError):
    """A scenario cannot be recorded: the pin is missing or moved, `am` misbehaved, or a pass check failed."""


@dataclass(frozen=True)
class Pin:
    """The checkout of `am` recordings are made against, and the full sha of its `HEAD`."""

    folder: Path
    commit: str


def _refusal(reason: str) -> RecordingError:
    return RecordingError(f"{PIN_VARIABLE} {reason}; record with: {RECORD_COMMAND}")


def pin_checkout(environ: Mapping[str, str]) -> Pin:
    """The checkout `environ[UNLIT_PIN_AM]` names, checked to be a clean git checkout of `am` at `PIN_COMMIT`.

    Git runs with `environ` as its environment. Every failed check raises `RecordingError` naming the variable and the
    record command.
    """
    value = environ.get(PIN_VARIABLE, "")
    if not value:
        raise _refusal("is not set")
    folder = Path(value)
    if not folder.is_dir():
        raise _refusal(f"names {folder}, which does not exist")
    if not (folder / "pyproject.toml").is_file():
        raise _refusal(f"names {folder}, which holds no pyproject.toml")
    try:
        top = git(environ, folder, "rev-parse", "--show-toplevel").strip()
        if Path(top).resolve() != folder.resolve():
            raise _refusal(f"names {folder}, which is not a git checkout")
        dirty = git(environ, folder, "--no-optional-locks", "status", "--porcelain").splitlines()
        if dirty:
            raise _refusal(f"names {folder}, which has uncommitted changes: {', '.join(line[3:] for line in dirty)}")
        commit = git(environ, folder, "rev-parse", "HEAD").strip()
    except SandboxError as error:
        raise _refusal(f"names {folder}, which is not a git checkout ({error})") from error
    if not commit.startswith(PIN_COMMIT):
        raise _refusal(f"names {folder}, whose HEAD is {commit}, not am {PIN_COMMIT}")
    return Pin(folder, commit)


def am_environment(sandbox: Sandbox) -> dict[str, str]:
    """The sandbox's environment without `VIRTUAL_ENV` and every `AM_` variable, with `UV_SETTINGS` set."""
    env = {
        name: value
        for name, value in sandbox.env.items()
        if name != "VIRTUAL_ENV" and not name.startswith(AM_VARIABLE_PREFIX)
    }
    env.update(UV_SETTINGS)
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


def run_am(sandbox: Sandbox, pin: Pin, *args: str, timeout: float = AM_TIMEOUT) -> dict:
    """Run `uv run --project <pin> am <args>` in the sandbox's repository and return its command entry.

    The exit code is recorded, not judged. A missing `uv` or a timeout raises `RecordingError`.
    """
    env = am_environment(sandbox)
    uv = shutil.which("uv", path=env.get("PATH", ""))
    if uv is None:
        raise RecordingError("the uv command must be on PATH to record against am")
    try:
        completed = subprocess.run(
            [uv, "run", "--project", str(pin.folder), "am", *args],
            cwd=sandbox.root,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    except subprocess.TimeoutExpired as error:
        raise RecordingError(f"am {' '.join(args)} did not finish within {timeout} seconds") from error
    return command_entry(args, completed.returncode, completed.stdout, completed.stderr)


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


def _printed(entry: dict) -> str:
    shown = entry["stdout"] if entry["envelope"] is None else json.dumps(entry["envelope"])
    return f"exit {entry['exit_code']}, stdout {shown!r}, stderr {entry['stderr']!r}"


def ok_data(entry: dict) -> Any:
    """The `data` of a command entry whose envelope is ok; any other entry raises `RecordingError` naming the command."""
    envelope = entry["envelope"]
    if not isinstance(envelope, dict) or envelope.get("ok") is not True:
        raise RecordingError(f"am {' '.join(entry['argv'])} did not answer ok: {_printed(entry)}")
    return envelope["data"]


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


def _answered_ok(entry: dict) -> bool:
    envelope = entry["envelope"]
    return entry["exit_code"] == 0 and isinstance(envelope, dict) and envelope.get("ok") is True


def _refused_as_unknown_attempt(entry: dict) -> bool:
    envelope = entry["envelope"]
    return (
        entry["exit_code"] == 3
        and isinstance(envelope, dict)
        and envelope.get("ok") is False
        and envelope.get("error", {}).get("type") == UNKNOWN_ATTEMPT
    )


def one_card_run_failures(recording_value: dict) -> list[str]:
    """Every pass check of `one_card_run` the recording fails, each naming the check and the value seen; empty when it passed."""
    failures: list[str] = []
    run = recording_value["commands"][0]
    run_data = (run["envelope"] or {}).get("data") or {}
    run_id, branch, subtask = run_data.get("run_id"), run_data.get("branch"), recording_value["cards"]["subtask"]
    if not _answered_ok(run):
        failures.append(f"run: {_printed(run)}, expected exit 0 with ok true")
    if run_data.get("status") != "done":
        failures.append(f"run: data.status is {run_data.get('status')!r}, expected 'done'")
    if run_data.get("failed_phase") is not None:
        failures.append(f"run: data.failed_phase is {run_data['failed_phase']!r}, expected null")
    reads = recording_value["reads"]
    for name in ("status", "runs", "events"):
        if not _answered_ok(reads[name]):
            failures.append(f"{name}: {_printed(reads[name])}, expected exit 0 with ok true")
    final = recording_value["final_status"]
    if final["run"] != "done":
        failures.append(f"final_status.run is {final['run']!r}, expected 'done'")
    stories = final["stories"]
    if len(stories) != 1 or [len(story["subtasks"]) for story in stories] != [1]:
        failures.append(f"final_status: {[len(story['subtasks']) for story in stories]} subtasks per story, expected [1]")
    for story in stories:
        if story["status"] != "done":
            failures.append(f"story {story['card_id']}: status {story['status']!r}, expected 'done'")
        for node in story["subtasks"]:
            if node["status"] != "done":
                failures.append(f"subtask {node['card_id']}: status {node['status']!r}, expected 'done'")
            for phase in node["phases"]:
                if phase["status"] != "done":
                    failures.append(f"phase {phase['name']}: status {phase['status']!r}, expected 'done'")
                for attempt in phase["attempts"]:
                    if attempt["status"] != "ok" or attempt["exit_code"] != 0:
                        failures.append(
                            f"phase {phase['name']} attempt {attempt['n']}: status {attempt['status']!r} with exit code "
                            f"{attempt['exit_code']!r}, expected 'ok' with 0"
                        )
    events = recording_value["events"]
    seqs = [event["seq"] for event in events]
    if seqs != list(range(1, len(events) + 1)):
        failures.append(f"events: seq runs {seqs}, expected 1, 2, 3, ...")
    gseqs = [event["gseq"] for event in events]
    if any(later <= earlier for earlier, later in zip(gseqs, gseqs[1:], strict=False)):
        failures.append(f"events: gseq {gseqs} does not strictly increase")
    unknown = sorted({event["event"] for event in events} - recording.EVENT_KINDS)
    if unknown:
        failures.append(f"events: unknown kinds {unknown}")
    board = recording_value["board"]
    statuses = {card["title"]: card["status"] for card in board["after"]}
    if len(board["after"]) != 3 or set(statuses.values()) != {"done"}:
        failures.append(f"board.after: statuses {statuses}, expected three cards, all 'done'")
    added = next((change["comments_added"] for change in board["changes"] if change["id"] == subtask), [])
    key = f"am-key: {run_id}/{subtask}/done"
    if len(added) != 1 or added[0]["author"] != "am" or key not in added[0]["body"]:
        failures.append(f"board: the subtask gained comments {added}, expected one by am holding {key!r}")
    git_section = recording_value["git"]
    if git_section["changes"]["created"] != [branch]:
        failures.append(f"git.changes.created is {git_section['changes']['created']}, expected [{branch!r}]")
    main_before, main_after = git_section["before"]["branches"].get("main"), git_section["after"]["branches"].get("main")
    if main_before != main_after:
        failures.append(f"git: main moved from {main_before} to {main_after}, expected it unchanged")
    if "main" not in git_section["after"]["contains"].get(branch, []):
        failures.append(f"git.after.contains[{branch!r}] is {git_section['after']['contains'].get(branch)}, expected it to hold main")
    for entry in reads["logs"]:
        agent_read = "--attempt" in entry["argv"]
        if not _answered_ok(entry) and (agent_read or not _refused_as_unknown_attempt(entry)):
            allowed = "ok" if agent_read else f"ok or {UNKNOWN_ATTEMPT}"
            failures.append(f"am {' '.join(entry['argv'])}: {_printed(entry)}, expected {allowed}")
    return failures


def one_card_run(sandbox: Sandbox, pin: Pin) -> dict:
    """Run one subtask under a story under a milestone to completion with `am run --card`, and return its recording body."""
    root = str(sandbox.root)
    milestone = add_card(sandbox, "Milestone 1")
    story = add_card(sandbox, "Story", parent=milestone)
    subtask = add_card(sandbox, "Subtask", parent=story)
    board_before, git_before = board_state(sandbox), git_state(sandbox)
    run = run_am(
        sandbox, pin, "run", "--card", subtask, "--repo-dir", root, "--base-branch", "main", "--branch-prefix", "m1", "--verify", VERIFY
    )
    run_data = (run["envelope"] or {}).get("data")
    run_id = run_data.get("run_id") if isinstance(run_data, dict) else None
    if not isinstance(run_id, str):
        raise RecordingError(f"am run printed no data.run_id: {_printed(run)}")
    board_after, git_after = board_state(sandbox), git_state(sandbox)
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    runs = run_am(sandbox, pin, "runs", "--repo-dir", root)
    events = run_am(sandbox, pin, "events", run_id)
    status_data, events_data = ok_data(status), ok_data(events)
    logs = [run_am(sandbox, pin, "logs", run_id, subtask, "--repo-dir", root)]
    for options in phase_log_arguments(status_data, subtask):
        logs.append(run_am(sandbox, pin, "logs", run_id, subtask, "--repo-dir", root, *options))
    body = {
        "cards": {"milestone": milestone, "story": story, "subtask": subtask},
        "commands": [run],
        "events": events_of(events_data),
        "final_status": final_status_of(status_data),
        "board": {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)},
        "git": {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)},
        "reads": {"status": status, "runs": runs, "events": events, "logs": logs},
    }
    failures = one_card_run_failures(body)
    if failures:
        raise RecordingError(failures[0])
    return body


SCENARIOS: dict[str, Callable[[Sandbox, Pin], dict]] = {"one_card_run": one_card_run}
"""Every scenario, by name, in the order the record command runs them; each returns its recording without `format`,
`scenario` and `am`."""


def passes_differ(first: str, second: str) -> str | None:
    """`None` when the texts of two passes are equal; else `the two passes differ:` and at most `DIFF_LINES` lines of their diff.

    The diff is unified, its sides labelled `pass 1` and `pass 2`.
    """
    if first == second:
        return None
    diff = difflib.unified_diff(first.splitlines(), second.splitlines(), "pass 1", "pass 2", lineterm="")
    return "the two passes differ:\n" + "\n".join(list(diff)[:DIFF_LINES])


def _masked_pass(name: str, pin: Pin, environ: Mapping[str, str]) -> dict:
    with tempfile.TemporaryDirectory(prefix=f"unlit-{name}-") as folder:
        body = SCENARIOS[name](build_sandbox(Path(folder) / "sandbox"), pin)
        masked = mask(body, Path(folder))
    after = pin_checkout(environ)
    if after != pin:
        raise RecordingError(f"the pin moved from {pin.commit} to {after.commit} while {name} ran")
    value = {**masked, "format": recording.FORMAT, "scenario": name, "am": {"commit": pin.commit}}
    found = recording.problems(value, name)
    if found:
        raise RecordingError("the recording is malformed: " + "; ".join(found))
    return value


def record(name: str, pin: Pin, environ: Mapping[str, str]) -> Path:
    """Run the scenario `name` twice, each time in a fresh sandbox, mask both, and write the recording; return its path.

    After each pass the pin is checked again. Both temporary folders are removed whether the passes succeeded or not.
    A pass that fails, a malformed value, or two masked passes whose texts differ raise `RecordingError`, `SandboxError`
    or `MaskError`, and write nothing; a failing first pass stops before the second.
    """
    first = recording.dump(_masked_pass(name, pin, environ))
    second = recording.dump(_masked_pass(name, pin, environ))
    differ = passes_differ(first, second)
    if differ is not None:
        raise RecordingError(differ)
    recording.RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)
    path = recording.RECORDINGS_DIR / f"{name}.json"
    path.write_text(first, encoding="utf-8")
    return path


def main(argv: Sequence[str], environ: Mapping[str, str]) -> int:
    """Record the scenarios named in `argv` (every one when empty); return 0, 1 when one failed, 2 for an unknown name."""
    names = list(argv) or list(SCENARIOS)
    for name in names:
        if name not in SCENARIOS:
            sys.stderr.write(f"unknown scenario: {name}; known: {', '.join(SCENARIOS)}\n")
            return 2
    try:
        pin = pin_checkout(environ)
    except RecordingError as error:
        sys.stderr.write(f"{error}\n")
        return 1
    failed = False
    for name in names:
        try:
            path = record(name, pin, environ)
        except (RecordingError, SandboxError, MaskError) as error:
            sys.stderr.write(f"{name}: {error}\n")
            failed = True
        else:
            sys.stdout.write(f"recorded {name} -> {path}\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:], os.environ))
