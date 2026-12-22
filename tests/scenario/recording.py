"""The recording format: one JSON object per scenario, its one canonical text, and the check that a value is well formed.

`dump` is the only way a recording is written, so two recordings of one scenario differ line by line. `problems` names
every way a value departs from the format; an empty list means it is well formed. Format 1 holds one finished run;
format 2 holds any number of runs, the streams of `am watch --follow` and what the scenario observed outside `am`.
"""

import json
import re
from pathlib import Path

FORMAT = 2
"""The latest format's version; every recording holds its own under `format`."""

PIN_COMMIT = "74cc2a0"
"""The start of the commit of `am` every recording is made against."""

RECORDINGS_DIR = Path(__file__).parents[1] / "recordings"
"""The folder holding one `<scenario>.json` per recorded scenario."""

EVENT_KINDS = frozenset(
    {
        "run_upsert",
        "story_upsert",
        "subtask_upsert",
        "phase_upsert",
        "attempt_upsert",
        "control_requested",
        "control_handled",
        "lease_acquired",
        "lease_taken_over",
        "claim_conflict",
    }
)
"""The ten kinds of event `am` records."""

TOP_KEYS = frozenset({"format", "scenario", "am", "cards", "commands", "events", "final_status", "board", "git", "reads"})
"""The keys of a format-1 recording, exactly."""

TOP_KEYS_2 = frozenset({"format", "scenario", "am", "cards", "commands", "streams", "runs", "listing", "board", "git", "observed"})
"""The keys of a format-2 recording, exactly."""

FORMATS = {1: TOP_KEYS, 2: TOP_KEYS_2}
"""Each format's version and the keys of a recording in it."""

STAMP_KEYS = frozenset({"format", "scenario", "am"})
"""The keys the recorder adds to a scenario's body."""

COMMAND_KEYS = frozenset({"argv", "exit_code", "envelope", "stdout", "stderr"})
"""The keys of one command entry, exactly."""

EVENT_KEYS = ("seq", "gseq", "event", "story", "card", "phase", "attempt")
"""The fields of an `am` event a recording keeps, in this order."""

STORY_KEYS = frozenset({"card_id", "status", "subtasks"})
SUBTASK_KEYS = frozenset({"card_id", "status", "phases"})
PHASE_KEYS = frozenset({"name", "kind", "status", "attempts"})
ATTEMPT_KEYS = frozenset({"n", "status", "exit_code"})
CARD_KEYS = frozenset({"id", "title", "status", "parent_id", "blocked_by", "comments"})
COMMENT_KEYS = frozenset({"author", "body"})
CHANGE_KEYS = frozenset({"id", "title", "status", "comments_added"})
GIT_STATE_KEYS = frozenset({"branches", "log", "contains", "worktrees", "status"})
COMMIT_KEYS = frozenset({"sha", "parents", "subject", "body"})
WORKTREE_KEYS = frozenset({"path", "head", "branch"})
SIDES = frozenset({"before", "after", "changes"})
READ_KEYS = frozenset({"status", "runs", "events", "logs"})
STREAM_KEYS = frozenset({"argv", "lines"})
RUN_KEYS = frozenset({"run", "events", "final_status", "reads"})
RUN_READ_KEYS = frozenset({"status", "events", "logs"})

_SHA = re.compile(r"[0-9a-f]{40}")


def dump(value: object) -> str:
    """The canonical text of `value`: keys sorted, two-space indent, non-ASCII kept, one final newline."""
    return json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def load(path: Path) -> object:
    """Parse the recording at `path`; text that is not JSON raises `ValueError` naming `path`."""
    text = path.read_text(encoding="utf-8")
    try:
        return json.loads(text)
    except json.JSONDecodeError as error:
        raise ValueError(f"{path} is not valid JSON: {error}") from error


def format_of(body: dict) -> int:
    """The format a scenario's body is in: 1 when its keys are format 1's without `STAMP_KEYS`, else `FORMAT`."""
    return 1 if set(body) | STAMP_KEYS == TOP_KEYS else FORMAT


def problems(value: object, name: str) -> list[str]:
    """One line per way `value` departs from the format of a recording of the scenario `name`; empty when well formed.

    The value is checked against the format it names, or, when it names none of `FORMATS`, the one its keys fit.
    Each line starts with the path of the field it is about, then a colon.
    """
    if not isinstance(value, dict):
        return [f"recording: a {type(value).__name__}, not an object"]
    claimed = value.get("format")
    known = type(claimed) is int and claimed in FORMATS
    version = claimed if known else format_of({key: item for key, item in value.items() if key not in STAMP_KEYS})
    keys = FORMATS[version]
    found = [f"{key}: missing" for key in sorted(keys - set(value))]
    found += [f"{key}: not a key of the format" for key in sorted(set(value) - keys)]
    if "format" in value and not known:
        found.append(f"format: {claimed!r}, expected one of {sorted(FORMATS)}")
    if "scenario" in value and value["scenario"] != name:
        found.append(f"scenario: {value['scenario']!r}, expected {name!r}")
    checks = {
        "am": _am_problems,
        "cards": _cards_problems,
        "commands": _commands_problems,
        "events": _events_problems,
        "final_status": _final_status_problems,
        "board": _board_problems,
        "git": _git_problems,
        "reads": _reads_problems,
        "streams": _streams_problems,
        "runs": _runs_problems,
        "listing": lambda entry: _command_problems(entry, "listing"),
        "observed": _observed_problems,
    }
    for key, check in checks.items():
        if key in value and key in keys:
            found += check(value[key])
    return found


def _keyed(value: object, where: str, keys: frozenset[str]) -> list[str]:
    if not isinstance(value, dict):
        return [f"{where}: not an object"]
    if set(value) != keys:
        return [f"{where}: keys {sorted(value)}, expected {sorted(keys)}"]
    return []


def _tree(items: object, where: str, levels: list[tuple[frozenset[str], str | None]]) -> list[str]:
    if not isinstance(items, list):
        return [f"{where}: not a list"]
    keys, child = levels[0]
    found: list[str] = []
    for index, item in enumerate(items):
        here = f"{where}[{index}]"
        shape = _keyed(item, here, keys)
        found += shape
        if not shape and child is not None:
            found += _tree(item[child], f"{here}.{child}", levels[1:])
    return found


def _am_problems(am: object) -> list[str]:
    shape = _keyed(am, "am", frozenset({"commit"}))
    if shape:
        return shape
    commit = am["commit"]
    if not isinstance(commit, str) or not _SHA.fullmatch(commit) or not commit.startswith(PIN_COMMIT):
        return [f"am.commit: {commit!r} is not a 40-hex sha starting with {PIN_COMMIT}"]
    return []


def _cards_problems(cards: object) -> list[str]:
    if not isinstance(cards, dict) or not cards:
        return ["cards: not a non-empty object"]
    if not all(isinstance(key, str) and isinstance(card, str) for key, card in cards.items()):
        return ["cards: every name and id must be a string"]
    return []


def _command_problems(entry: object, where: str) -> list[str]:
    shape = _keyed(entry, where, COMMAND_KEYS)
    if shape:
        return shape
    found: list[str] = []
    argv, exit_code, envelope, stdout = entry["argv"], entry["exit_code"], entry["envelope"], entry["stdout"]
    if not isinstance(argv, list) or not argv or not all(isinstance(arg, str) for arg in argv):
        found.append(f"{where}.argv: not a non-empty list of strings")
    if type(exit_code) is not int:
        found.append(f"{where}.exit_code: {exit_code!r} is not an int")
    if not isinstance(entry["stderr"], str):
        found.append(f"{where}.stderr: not a string")
    if (envelope is None) == (stdout is None):
        found.append(f"{where}: exactly one of envelope and stdout must be null")
    if stdout is not None and not isinstance(stdout, str):
        found.append(f"{where}.stdout: not a string")
    if envelope is not None:
        found += _envelope_problems(envelope, exit_code, f"{where}.envelope")
    return found


def _envelope_problems(envelope: object, exit_code: object, where: str) -> list[str]:
    if not isinstance(envelope, dict):
        return [f"{where}: not an object"]
    ok = envelope.get("ok")
    if not isinstance(ok, bool):
        return [f"{where}.ok: {ok!r} is not a bool"]
    if ok:
        shape = _keyed(envelope, where, frozenset({"ok", "data"}))
        if shape:
            return shape
        if exit_code not in (0, 1):
            return [f"{where}: ok is true but exit_code is {exit_code!r}"]
        return []
    shape = _keyed(envelope, where, frozenset({"ok", "error"}))
    if shape:
        return shape
    found: list[str] = []
    error = envelope["error"]
    if not isinstance(error, dict):
        return [f"{where}.error: not an object"]
    for field in ("type", "message"):
        if not isinstance(error.get(field), str):
            found.append(f"{where}.error.{field}: missing or not a string")
    if exit_code == 0:
        found.append(f"{where}: ok is false but exit_code is 0")
    return found


def _commands_problems(commands: object) -> list[str]:
    if not isinstance(commands, list) or not commands:
        return ["commands: not a non-empty list"]
    found: list[str] = []
    for index, entry in enumerate(commands):
        found += _command_problems(entry, f"commands[{index}]")
    return found


def _events_problems(events: object, at: str = "events") -> list[str]:
    if not isinstance(events, list):
        return [f"{at}: not a list"]
    found: list[str] = []
    previous = None
    for index, event in enumerate(events):
        where = f"{at}[{index}]"
        shape = _keyed(event, where, frozenset(EVENT_KEYS))
        if shape:
            found += shape
            continue
        if event["seq"] != index + 1:
            found.append(f"{where}.seq: {event['seq']!r}, expected {index + 1}")
        gseq = event["gseq"]
        if type(gseq) is not int or (previous is not None and gseq <= previous):
            found.append(f"{where}.gseq: {gseq!r} does not increase on {previous!r}")
        if type(gseq) is int:
            previous = gseq
        if event["event"] not in EVENT_KINDS:
            found.append(f"{where}.event: unknown kind {event['event']!r}")
    return found


def _final_status_problems(final: object, at: str = "final_status") -> list[str]:
    shape = _keyed(final, at, frozenset({"run", "stories"}))
    if shape:
        return shape
    found = [] if isinstance(final["run"], str) else [f"{at}.run: not a string"]
    levels = [(STORY_KEYS, "subtasks"), (SUBTASK_KEYS, "phases"), (PHASE_KEYS, "attempts"), (ATTEMPT_KEYS, None)]
    return found + _tree(final["stories"], f"{at}.stories", levels)


def _board_problems(board: object) -> list[str]:
    shape = _keyed(board, "board", SIDES)
    if shape:
        return shape
    found: list[str] = []
    for side in ("before", "after"):
        found += _tree(board[side], f"board.{side}", [(CARD_KEYS, "comments"), (COMMENT_KEYS, None)])
    found += _tree(board["changes"], "board.changes", [(CHANGE_KEYS, "comments_added"), (COMMENT_KEYS, None)])
    if not found:
        for index, change in enumerate(board["changes"]):
            if not isinstance(change["status"], list) or len(change["status"]) != 2:
                found.append(f"board.changes[{index}].status: not a [before, after] pair")
    return found


def _git_state_problems(state: object, where: str) -> list[str]:
    shape = _keyed(state, where, GIT_STATE_KEYS)
    if shape:
        return shape
    found: list[str] = []
    for field in ("branches", "log", "contains"):
        if not isinstance(state[field], dict):
            found.append(f"{where}.{field}: not an object")
    if isinstance(state["log"], dict):
        for branch, commits in state["log"].items():
            found += _tree(commits, f"{where}.log.{branch}", [(COMMIT_KEYS, None)])
    found += _tree(state["worktrees"], f"{where}.worktrees", [(WORKTREE_KEYS, None)])
    if not isinstance(state["status"], str):
        found.append(f"{where}.status: not a string")
    return found


def _git_problems(section: object) -> list[str]:
    shape = _keyed(section, "git", SIDES)
    if shape:
        return shape
    found = _git_state_problems(section["before"], "git.before") + _git_state_problems(section["after"], "git.after")
    changes = section["changes"]
    shape = _keyed(changes, "git.changes", frozenset({"created", "deleted", "moved"}))
    if shape:
        return found + shape
    for field in ("created", "deleted"):
        if not isinstance(changes[field], list):
            found.append(f"git.changes.{field}: not a list")
    if not isinstance(changes["moved"], dict):
        found.append("git.changes.moved: not an object")
    return found


def _reads_problems(reads: object) -> list[str]:
    shape = _keyed(reads, "reads", READ_KEYS)
    if shape:
        return shape
    found: list[str] = []
    for field in ("status", "runs", "events"):
        found += _command_problems(reads[field], f"reads.{field}")
    logs = reads["logs"]
    if not isinstance(logs, list) or not logs:
        return found + ["reads.logs: not a non-empty list"]
    for index, entry in enumerate(logs):
        found += _command_problems(entry, f"reads.logs[{index}]")
    return found


def _streams_problems(streams: object) -> list[str]:
    if not isinstance(streams, list):
        return ["streams: not a list"]
    found: list[str] = []
    for index, stream in enumerate(streams):
        where = f"streams[{index}]"
        shape = _keyed(stream, where, STREAM_KEYS)
        if shape:
            found += shape
            continue
        argv = stream["argv"]
        if not isinstance(argv, list) or not argv or not all(isinstance(arg, str) for arg in argv):
            found.append(f"{where}.argv: not a non-empty list of strings")
        if not isinstance(stream["lines"], list):
            found.append(f"{where}.lines: not a list")
            continue
        for number, line in enumerate(stream["lines"]):
            if not isinstance(line, dict):
                found.append(f"{where}.lines[{number}]: not an object")
    return found


def _runs_problems(runs: object) -> list[str]:
    if not isinstance(runs, list):
        return ["runs: not a list"]
    found: list[str] = []
    for index, run in enumerate(runs):
        where = f"runs[{index}]"
        shape = _keyed(run, where, RUN_KEYS)
        if shape:
            found += shape
            continue
        if not isinstance(run["run"], str):
            found.append(f"{where}.run: not a string")
        found += _events_problems(run["events"], f"{where}.events")
        found += _final_status_problems(run["final_status"], f"{where}.final_status")
        reads = run["reads"]
        shape = _keyed(reads, f"{where}.reads", RUN_READ_KEYS)
        if shape:
            found += shape
            continue
        for field in ("status", "events"):
            found += _command_problems(reads[field], f"{where}.reads.{field}")
        if not isinstance(reads["logs"], list):
            found.append(f"{where}.reads.logs: not a list")
            continue
        for number, entry in enumerate(reads["logs"]):
            found += _command_problems(entry, f"{where}.reads.logs[{number}]")
    return found


def _observed_problems(observed: object) -> list[str]:
    return [] if isinstance(observed, dict) else ["observed: not an object"]
