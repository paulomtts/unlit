"""Builds each case's repository, board or plan folder, calls `am`'s public step functions, and prints what it saw.

Run with the pin's interpreter, never imported by a test:

    uv run --project <pin> python steps_driver.py <request.json>

The request is `{"work": <folder>, "cases": [{"id", "call", "given"}, ...]}`, where `call` is the case's group and
`given` is `{"do": [action, ...], "observe": {...}}`. Each case runs in its own folder `<work>/<id>/`. Stdout gets one
JSON document, `{"cases": [{"id", "call", "given", "returned", "raised", "observed"}, ...]}` in the request's order, with
`given` as requested, and the exit code is 0. In every string and key of an answer the case folder is written `<case>`,
this interpreter `<python>` and a board card's id `<card:NAME>`. A malformed request writes one line to stderr and exits
2 with nothing on stdout.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import types
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from agent_manager import board
from agent_manager.steps import docs_commit, integrate, plan_check, rollup, verify, worktree

PYTHON_TOKEN = "<python>"
"""Stands for this interpreter in what the driver is given and what it prints."""

CASE_TOKEN = "<case>"
"""Stands for a case's own folder in what the driver is given and what it prints."""

DATA_TOKEN = "<data>"
"""Stands for `XDG_DATA_HOME` in a `snapshot` action's path."""

CASE_KEYS = ("id", "call", "given")
"""The keys every case of a request holds."""

GROUP_MODULES: dict[str, tuple[types.ModuleType, ...]] = {
    "worktree": (worktree,),
    "stale_base": (worktree, docs_commit),
    "verify": (verify,),
    "plan_check": (plan_check,),
    "docs_commit": (docs_commit,),
    "integrate": (integrate,),
    "rollup": (rollup,),
}
"""The modules whose public functions each group may call."""

FUNCTIONS: dict[str, tuple[str, ...]] = {
    "worktree": ("ensure", "run_git", "fast_forward_base", "worktree_paths", "branch_exists"),
    "verify": ("run_suite", "run_command", "last_line", "plain_text", "command_diagnostic", "exit_label"),
    "plan_check": ("find_validated_plan", "has_validated_plan", "mark_validated", "matches_card", "pick_plan"),
    "docs_commit": ("commit_documents", "plan_hash", "with_trailer"),
    "integrate": ("merge_tip", "measure_merge", "merge_completed_gate"),
    "rollup": ("set_status", "stored_status", "rollup_status"),
}
"""The public functions of each module the driver calls, by the module's group name."""

GROUP_FUNCTIONS: dict[str, tuple[str, ...]] = {
    **{group: names for group, names in FUNCTIONS.items()},
    "stale_base": FUNCTIONS["worktree"] + FUNCTIONS["docs_commit"],
}
"""The functions each group's calls may name."""

RUNNER_PARAMETER: dict[str, str] = {
    **{name: "git_runner" for name in ("ensure", "commit_documents", "merge_tip", "measure_merge", "merge_completed_gate")},
    "fast_forward_base": "git_runner",
    "run_suite": "runner",
    "find_validated_plan": "read",
}
"""The parameter a call's `runner` is passed as, by function."""

SETUP_KINDS = (
    "repo",
    "bare",
    "git",
    "capture",
    "commit",
    "write",
    "write_bytes",
    "mkdir",
    "remove",
    "symlink",
    "chmod",
    "env",
    "path_prepend",
    "board",
    "card",
    "brd",
    "snapshot",
)
"""The action kinds that build or look at the case's state."""

CALL_KINDS = ("call", "threads", "holding")
"""The action kinds that call `am`."""

ACTION_OPTIONS: dict[str, frozenset[str]] = {
    "git": frozenset({"expect_failure", "capture", "raw"}),
    "call": frozenset({"args", "runner", "env"}),
    "threads": frozenset({"order"}),
}
"""The keys an action may hold beside its kind; some are kinds' names too (`env`, `capture`)."""


def kind_of(action: object) -> str | None:
    """The kind of `action`: its one key that names a kind and allows every other key as an option; None when there is none."""
    if not isinstance(action, dict):
        return None
    for kind in action:
        if kind in SETUP_KINDS + CALL_KINDS and set(action) - {kind} <= ACTION_OPTIONS.get(kind, frozenset()):
            return kind
    return None

THREAD_LIMIT = 120.0
"""Seconds the driver waits for a thread of a `threads` or `holding` action."""

BARRIER_WAIT = 30.0
"""Seconds a scripted git runner waits on a case barrier."""

LOCK_PROBE = 5.0
"""Seconds a `locks_free` probe waits for a lock."""

COMMAND_ERRORS: dict[str, Callable[[list[str]], OSError]] = {
    "FileNotFoundError": lambda argv: FileNotFoundError(2, "No such file or directory", argv[0]),
    "PermissionError": lambda argv: PermissionError(13, "Permission denied", argv[0]),
    "NotADirectoryError": lambda argv: NotADirectoryError(20, "Not a directory", argv[0]),
}
"""The errors a scripted command runner raises, by name."""

PLAIN = (str, int, float, bool, type(None))
"""The types an error attribute may hold to be written."""


class MalformedRequest(ValueError):
    """The request is not the documented shape, or names an unknown group, action or function."""


class SetupError(Exception):
    """A setup action failed: the case stops and is answered with this error."""


@dataclass
class Case:
    """One case's state while its actions run."""

    folder: Path
    group: str
    cards: dict[str, str] = field(default_factory=dict)
    captured: dict[str, str] = field(default_factory=dict)
    values: list[object] = field(default_factory=list)
    entries: list[dict] = field(default_factory=list)
    observed: dict = field(default_factory=dict)
    board_dir: Path | None = None
    barriers: dict[str, threading.Barrier] = field(default_factory=dict)
    overlap: dict[str, list[int]] = field(default_factory=dict)
    guard: threading.Lock = field(default_factory=threading.Lock)
    git_calls: dict[str, list[list[str]]] = field(default_factory=dict)
    command_calls: dict[str, list[dict]] = field(default_factory=dict)
    setup_failure: str | None = None

    def barrier(self, name: str, parties: int) -> threading.Barrier:
        """The case's barrier `name`, made for `parties` on first use."""
        with self.guard:
            if name not in self.barriers:
                self.barriers[name] = threading.Barrier(parties)
            return self.barriers[name]


@dataclass
class Outcome:
    """What one call gave: its raw value or error, and the git and command calls it made."""

    value: object = None
    error: BaseException | None = None
    git: list[list[str]] = field(default_factory=list)
    commands: list[dict] = field(default_factory=list)
    recorded_git: bool = False
    recorded_commands: bool = False


def expand(value: object, case: Case) -> object:
    """`value` with `<case>`, `<python>`, `<card:NAME>` and `<captured:NAME>` expanded in every string; keys kept."""
    if isinstance(value, str):
        text = value.replace(CASE_TOKEN, str(case.folder)).replace(PYTHON_TOKEN, sys.executable)
        for name, card_id in case.cards.items():
            text = text.replace(f"<card:{name}>", card_id)
        for name, captured in case.captured.items():
            text = text.replace(f"<captured:{name}>", captured)
        return text
    if isinstance(value, list):
        return [expand(item, case) for item in value]
    if isinstance(value, dict):
        return {key: expand(item, case) for key, item in value.items()}
    return value


def build(value: object, case: Case) -> object:
    """An expanded argument as a Python value: `$path`, `$tuple`, `$bytes`, `$hex`, `$iter`, `$object`, `$join`, `$returned` built."""
    if isinstance(value, list):
        return [build(item, case) for item in value]
    if not isinstance(value, dict):
        return value
    if len(value) == 1:
        ((key, item),) = value.items()
        if key == "$path":
            return Path(item)
        if key == "$tuple":
            return tuple(build(element, case) for element in item)
        if key == "$bytes":
            return item.encode()
        if key == "$hex":
            return bytes.fromhex(item)
        if key == "$iter":
            return iter([build(element, case) for element in item])
        if key == "$object":
            return types.SimpleNamespace(**{name: build(element, case) for name, element in item.items()})
        if key == "$join":
            return "".join(item)
        if key == "$returned":
            return case.values[item]
    return {key: build(item, case) for key, item in value.items()}


def substitute(text: str, case: Case) -> str:
    """`text` with the case folder, this interpreter and every card id written as their tokens."""
    for spelling in sorted({str(case.folder), str(case.folder.resolve())}, key=len, reverse=True):
        text = text.replace(spelling, CASE_TOKEN)
    text = text.replace(sys.executable, PYTHON_TOKEN)
    for name, card_id in case.cards.items():
        text = text.replace(card_id, f"<card:{name}>")
    return text


def output(value: object, case: Case) -> object:
    """`value` as plain JSON data, with `substitute` applied to every string and key."""
    if isinstance(value, str):
        return substitute(value, case)
    if isinstance(value, bool | int | float) or value is None:
        return value
    if isinstance(value, tuple):
        return {"$tuple": [output(item, case) for item in value]}
    if isinstance(value, bytes):
        return {"$hex": value.hex()}
    if isinstance(value, Path):
        return substitute(str(value), case)
    if isinstance(value, verify.CommandResult):
        return {"exit_code": value.exit_code, "stdout": output(value.stdout, case), "stderr": output(value.stderr, case)}
    if isinstance(value, list):
        return [output(item, case) for item in value]
    if isinstance(value, dict):
        return {substitute(str(key), case): output(item, case) for key, item in value.items()}
    return {"$repr": substitute(repr(value), case)}


def raised_of(error: BaseException, case: Case) -> dict:
    """The error as plain data: its type's name, its message, and its public plain-data attributes."""
    attributes = {}
    for name, item in vars(error).items():
        plain = isinstance(item, PLAIN) or (isinstance(item, list | tuple) and all(isinstance(element, PLAIN) for element in item))
        if not name.startswith("_") and plain:
            attributes[name] = output(list(item) if isinstance(item, tuple) else item, case)
    return {"type": type(error).__name__, "message": substitute(str(error), case), "attributes": attributes}


def run(argv: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    """Run `argv` in `cwd` with the driver's environment; its stdin is empty."""
    return subprocess.run(argv, cwd=cwd, capture_output=True, text=True, stdin=subprocess.DEVNULL, env=dict(os.environ))


def checked(argv: list[str], cwd: Path, what: str) -> str:
    """`argv`'s stdout; a non-zero exit, or a missing program, raises `SetupError` naming `what`."""
    try:
        completed = run(argv, cwd)
    except OSError as error:
        raise SetupError(f"{what}: {error}") from error
    if completed.returncode != 0:
        raise SetupError(f"{what}: exit {completed.returncode}: {completed.stderr.strip() or completed.stdout.strip()}")
    return completed.stdout


def git_out(cwd: str, *args: str) -> str | None:
    """`git -C cwd args...`'s stdout, or None when it fails."""
    completed = run(["git", "-C", cwd, *args], Path("/"))
    return completed.stdout if completed.returncode == 0 else None


def write_text(path: Path, text: str) -> None:
    """Write `text` byte-exact as UTF-8, parents made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        handle.write(text)


def remove(path: Path) -> None:
    """Delete a file, a symlink or a whole tree."""
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink()


def captured_text(stdout: str, raw: bool) -> str:
    """A capture's stored text: trailing newlines removed unless `raw`."""
    return stdout if raw else stdout.rstrip("\n")


def git_action(case: Case, spec: list[str], options: dict, what: str) -> None:
    """`git -C CWD args...`, expecting failure or capturing its stdout as `options` say."""
    cwd, *args = spec
    argv = ["git", "-C", cwd, *args]
    if options.get("expect_failure"):
        if run(argv, case.folder).returncode == 0:
            raise SetupError(f"{what}: {' '.join(args)} succeeded, expected a failure")
        return
    stdout = checked(argv, case.folder, what)
    if "capture" in options:
        case.captured[options["capture"]] = captured_text(stdout, bool(options.get("raw")))
        case.observed.setdefault("captured", {})[options["capture"]] = case.captured[options["capture"]]


def board_folder(case: Case, what: str) -> Path:
    """The case's board folder; no `board` action before raises `SetupError`."""
    if case.board_dir is None:
        raise SetupError(f"{what}: no board action came before")
    return case.board_dir


def brd(case: Case, args: list[str], what: str) -> dict:
    """`brd args...` in the board folder, its JSON envelope's data."""
    stdout = checked(["brd", *args], board_folder(case, what), what)
    try:
        return json.loads(stdout)["data"]
    except (ValueError, KeyError, TypeError) as error:
        raise SetupError(f"{what}: brd printed {stdout[:200]!r}") from error


def snapshot(root: Path) -> list[str]:
    """Every path under `root`, relative and sorted, folders with a trailing `/`."""
    if not root.is_dir():
        return []
    return sorted(f"{path.relative_to(root)}{'/' if path.is_dir() else ''}" for path in root.rglob("*"))


def setup(case: Case, action: dict, what: str) -> None:
    """Run one setup action; a failure raises `SetupError`."""
    kind = kind_of(action)
    spec = action[kind]
    if kind == "repo":
        path = Path(spec)
        path.mkdir(parents=True, exist_ok=True)
        checked(["git", "init", "-q", "-b", "main", str(path)], case.folder, what)
        write_text(path / "README.md", "base\n")
        checked(["git", "-C", str(path), "add", "README.md"], case.folder, what)
        checked(["git", "-C", str(path), "commit", "-q", "-m", "add README.md"], case.folder, what)
    elif kind == "bare":
        checked(["git", "init", "-q", "--bare", "-b", "main", spec], case.folder, what)
    elif kind == "git":
        git_action(case, spec, action, what)
    elif kind == "capture":
        git_action(case, spec["git"], {"capture": spec["name"], "raw": spec.get("raw", False)}, what)
    elif kind == "commit":
        write_text(Path(spec["cwd"]) / spec["file"], spec["text"])
        checked(["git", "-C", spec["cwd"], "add", "--", spec["file"]], case.folder, what)
        checked(["git", "-C", spec["cwd"], "commit", "-q", "-m", spec.get("message", f"add {spec['file']}")], case.folder, what)
    elif kind == "write":
        write_text(Path(spec["path"]), spec["text"])
    elif kind == "write_bytes":
        Path(spec["path"]).parent.mkdir(parents=True, exist_ok=True)
        Path(spec["path"]).write_bytes(bytes.fromhex(spec["hex"]))
    elif kind == "mkdir":
        Path(spec).mkdir(parents=True, exist_ok=True)
    elif kind == "remove":
        remove(Path(spec))
    elif kind == "symlink":
        Path(spec["link"]).parent.mkdir(parents=True, exist_ok=True)
        Path(spec["link"]).symlink_to(spec["target"])
    elif kind == "chmod":
        Path(spec["path"]).chmod(spec["mode"])
    elif kind == "env":
        for name, item in spec.items():
            if item is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = item
    elif kind == "path_prepend":
        os.environ["PATH"] = f"{spec}{os.pathsep}{os.environ.get('PATH', '')}"
    elif kind == "board":
        Path(spec).mkdir(parents=True, exist_ok=True)
        case.board_dir = Path(spec)
        brd(case, ["init", "--name", "seam-board"], what)
    elif kind == "card":
        args = ["add", "--title", spec["title"]]
        if "parent" in spec:
            args += ["--parent", case.cards[spec["parent"]]]
        case.cards[spec["name"]] = brd(case, args, what)["id"]
        for blocker in spec.get("blocked_by", []):
            brd(case, ["block", case.cards[spec["name"]], "--by", case.cards[blocker]], what)
    elif kind == "brd":
        brd(case, spec, what)
    elif kind == "snapshot":
        root = Path(spec["path"].replace(DATA_TOKEN, os.environ.get("XDG_DATA_HOME", "")))
        case.observed.setdefault("snapshots", {})[spec["name"]] = snapshot(root)


def matches(when: list[str], argv: list[str]) -> bool:
    """Whether every token of `when` is an element of `argv`."""
    return all(token in argv for token in when)


def git_runner(spec: dict, case: Case, outcome: Outcome, what: str) -> Callable[[list[str]], str]:
    """A git runner built from plain data, recording into `outcome` when asked."""
    inner = worktree.run_git if spec.get("inner", "git") == "git" else (lambda argv: "")
    outcome.recorded_git = bool(spec.get("record"))
    waited: list[bool] = []

    def decide(argv: list[str]) -> str:
        for answer in spec.get("answers", []):
            if not matches(answer.get("when", []), argv):
                continue
            if "stdout" in answer:
                return answer["stdout"]
            if "error" in answer:
                raise worktree.GitError(answer["error"]["message"], argv=argv, exit_code=answer["error"]["exit_code"])
            for index, action in enumerate(answer.get("before", [])):
                try:
                    setup(case, action, f"{what}: before {index}")
                except SetupError as error:
                    case.setup_failure = str(error)
                    raise
            break
        return inner(argv)

    def overlapping(argv: list[str]) -> str:
        overlap = spec["overlap"]
        with case.guard:
            counts = case.overlap.setdefault(overlap["name"], [0, 0])
            counts[0] += 1
            counts[1] = max(counts)
        try:
            time.sleep(overlap["seconds"])
            return decide(argv)
        finally:
            with case.guard:
                counts[0] -= 1

    def runner(argv: list[str]) -> str:
        argv = list(argv)
        if outcome.recorded_git:
            outcome.git.append(argv)
        overlap = spec.get("overlap")
        stdout = overlapping(argv) if overlap and matches(overlap["when"], argv) else decide(argv)
        barrier = spec.get("barrier")
        if barrier and matches(barrier["when"], argv) and not waited:
            waited.append(True)
            try:
                case.barrier(barrier["name"], barrier["parties"]).wait(BARRIER_WAIT)
            except threading.BrokenBarrierError as error:
                case.setup_failure = f"{what}: the barrier {barrier['name']} broke"
                raise SetupError(case.setup_failure) from error
        return stdout

    return runner


ABSENT_ENV = object()
"""Marks a command runner called with two arguments."""


def command_runner(spec: dict, case: Case, outcome: Outcome, what: str) -> Callable[..., verify.CommandResult]:
    """A command runner built from plain data: strict two-parameter or with an `env` overlay."""
    outcome.recorded_commands = bool(spec.get("record"))

    def answer(argv: list[str], cwd: str, env: object) -> verify.CommandResult:
        if outcome.recorded_commands:
            outcome.commands.append({"argv": list(argv), "cwd": str(cwd), "env": "absent" if env is ABSENT_ENV else env})
        for scripted in spec.get("answers", []):
            if not matches(scripted.get("when", []), list(argv)):
                continue
            if "raise" in scripted:
                raise COMMAND_ERRORS[scripted["raise"]](list(argv))
            return verify.CommandResult(exit_code=scripted["exit_code"], stdout=scripted["stdout"], stderr=scripted["stderr"])
        if spec.get("inner") == "run_command":
            return verify.run_command(argv, cwd) if env is ABSENT_ENV or env is None else verify.run_command(argv, cwd, env=env)
        case.setup_failure = f"{what}: the command runner has no answer for {list(argv)!r}"
        raise SetupError(case.setup_failure)

    if spec.get("params") == "env":

        def with_env(argv: list[str], cwd: str, env: object = ABSENT_ENV) -> verify.CommandResult:
            return answer(argv, cwd, env)

        return with_env

    def two(argv: list[str], cwd: str) -> verify.CommandResult:
        return answer(argv, cwd, ABSENT_ENV)

    return two


def read_runner(spec: dict) -> Callable[[str], str]:
    """A plan reader built from plain data: a path ending in an answer's suffix raises, others are read."""

    def read(path: str) -> str:
        for answer in spec.get("answers", []):
            if str(path).endswith(answer["when_suffix"]):
                raised = answer["raise"]
                raise COMMAND_ERRORS_BY_TYPE[raised["type"]](raised["errno"], raised["message"])
        return plan_check.read_file(path)

    return read


COMMAND_ERRORS_BY_TYPE: dict[str, type[OSError]] = {"PermissionError": PermissionError, "FileNotFoundError": FileNotFoundError}
"""The errors a scripted plan reader raises, by name."""


def function_of(case: Case, name: str) -> Callable:
    """The public function `name` of the case's group."""
    for module in GROUP_MODULES[case.group]:
        if hasattr(module, name) and name in FUNCTIONS.get(module.__name__.rsplit(".", 1)[-1], ()):
            return getattr(module, name)
    raise MalformedRequest(f"{name} is not a function of {case.group}")


def runner_of(name: str, spec: dict, case: Case, outcome: Outcome, what: str) -> object:
    """The runner a call's `runner` spec builds, by the kind its function takes."""
    parameter = RUNNER_PARAMETER[name]
    if parameter == "git_runner":
        return git_runner(spec, case, outcome, what)
    if parameter == "runner":
        return command_runner(spec, case, outcome, what)
    return read_runner(spec)


def one_call(case: Case, action: dict, what: str) -> Outcome:
    """Run one `call` action and return what it gave; a setup failure inside it raises `SetupError`."""
    outcome = Outcome()
    name = action["call"]
    function = function_of(case, name)
    args = build(action.get("args", {}), case)
    if "runner" in action:
        args[RUNNER_PARAMETER[name]] = runner_of(name, action["runner"], case, outcome, what)
    saved = {variable: os.environ.get(variable) for variable in action.get("env", {})}
    for variable, item in action.get("env", {}).items():
        if item is None:
            os.environ.pop(variable, None)
        else:
            os.environ[variable] = item
    try:
        outcome.value = function(**args)
    except SetupError:
        raise
    except Exception as error:
        outcome.error = error
    finally:
        for variable, item in saved.items():
            if item is None:
                os.environ.pop(variable, None)
            else:
                os.environ[variable] = item
    if case.setup_failure is not None:
        raise SetupError(case.setup_failure)
    return outcome


def entry_of(outcome: Outcome, case: Case) -> dict:
    """A call's entry in `returned`: `{"returned": value}` or `{"raised": error}`."""
    if outcome.error is not None:
        return {"raised": raised_of(outcome.error, case)}
    return {"returned": output(outcome.value, case)}


def append(case: Case, outcome: Outcome, entry: dict) -> None:
    """Add a call's entry, raw value and recorded calls under the next call index."""
    index = str(len(case.entries))
    case.entries.append(entry)
    case.values.append(outcome.value)
    if outcome.recorded_git:
        case.git_calls[index] = outcome.git
    if outcome.recorded_commands:
        case.command_calls[index] = outcome.commands


def run_calls(case: Case, calls: list[dict], what: str, start: threading.Barrier | None = None) -> list[Outcome]:
    """Run `calls` in order, after waiting on `start` when given."""
    if start is not None:
        start.wait(THREAD_LIMIT)
    return [one_call(case, action, f"{what}: call {index}") for index, action in enumerate(calls)]


def in_thread(work: Callable[[], list[Outcome]]) -> tuple[threading.Thread, dict]:
    """Start `work` in a thread; the dict gets its `outcomes` or its `error`."""
    result: dict = {}

    def target() -> None:
        try:
            result["outcomes"] = work()
        except BaseException as error:
            result["error"] = error

    thread = threading.Thread(target=target, daemon=True)
    thread.start()
    return thread, result


def collected(thread: threading.Thread, result: dict, what: str) -> list[Outcome]:
    """A finished thread's outcomes; a thread past `THREAD_LIMIT` or one that failed setup raises `SetupError`."""
    thread.join(THREAD_LIMIT)
    if thread.is_alive():
        raise SetupError(f"{what}: a thread did not finish within {THREAD_LIMIT} seconds")
    if "error" in result:
        error = result["error"]
        raise error if isinstance(error, SetupError) else SetupError(f"{what}: {error!r}")
    return result["outcomes"]


def threads(case: Case, spec: list[list[dict]], order: str | None, what: str) -> None:
    """Run each list of calls in its own thread, all started together; add their entries."""
    start = threading.Barrier(len(spec))
    started = [
        in_thread(lambda calls=calls, index=index: run_calls(case, calls, f"{what}: thread {index}", start))
        for index, calls in enumerate(spec)
    ]
    outcomes = [outcome for thread, result in started for outcome in collected(thread, result, what)]
    pairs = [(outcome, entry_of(outcome, case)) for outcome in outcomes]
    if order == "sorted":
        pairs.sort(key=lambda pair: json.dumps(pair[1], sort_keys=True))
    for outcome, entry in pairs:
        append(case, outcome, entry)


def held_lock(spec: dict) -> object:
    """The public lock a `holding` action takes."""
    if spec["lock"] == "git":
        return worktree.git_lock(spec["path"])
    return board.write_lock(Path(spec["path"]))


def holding(case: Case, spec: dict, what: str) -> None:
    """Hold a public lock while calls run in another thread (or this one); note whether they finished while it was held."""
    lock = held_lock(spec)
    lock.acquire(timeout=LOCK_PROBE)
    try:
        if spec.get("same_thread"):
            outcomes = run_calls(case, spec["do"], what)
            finished = True
        else:
            thread, result = in_thread(lambda: run_calls(case, spec["do"], what))
            thread.join(spec.get("wait", 10))
            finished = not thread.is_alive()
    finally:
        lock.release()
    if not spec.get("same_thread"):
        outcomes = collected(thread, result, what)
    case.observed.setdefault("finished", []).append(finished)
    for outcome in outcomes:
        append(case, outcome, entry_of(outcome, case))


def act(case: Case, action: dict, index: int) -> None:
    """Run one action of `do`."""
    what = str(index)
    kind = kind_of(action)
    if kind == "call":
        outcome = one_call(case, action, what)
        append(case, outcome, entry_of(outcome, case))
    elif kind == "threads":
        threads(case, action["threads"], action.get("order"), what)
    elif kind == "holding":
        holding(case, action["holding"], what)
    else:
        setup(case, action, what)


def subject_of(cwd: str, sha: str, subjects: dict[str, str]) -> str:
    """A commit's subject, read once per sha."""
    if sha not in subjects:
        subjects[sha] = (git_out(cwd, "log", "-1", "--format=%s", sha) or "").rstrip("\n")
    return subjects[sha]


def commit_of(cwd: str, sha: str, subjects: dict[str, str]) -> dict:
    """One commit as plain data, read with `git cat-file`."""
    raw = git_out(cwd, "cat-file", "commit", sha) or ""
    head, _, message = raw.partition("\n\n")
    headers = head.split("\n")
    parents = [line.split(" ", 1)[1] for line in headers if line.startswith("parent ")]
    author = next((line.split(" ", 1)[1] for line in headers if line.startswith("author ")), "")
    committer = next((line.split(" ", 1)[1] for line in headers if line.startswith("committer ")), "")
    if parents:
        changed = git_out(cwd, "diff", "--name-only", "-z", parents[0], sha) or ""
    else:
        changed = git_out(cwd, "diff-tree", "--root", "--no-commit-id", "--name-only", "-r", "-z", sha) or ""
    return {
        "sha": sha,
        "message": message.rstrip("\n"),
        "parents": [subject_of(cwd, parent, subjects) for parent in parents],
        "files": sorted(name for name in changed.split("\0") if name),
        "author": author,
        "committer": committer,
        "signed": any(line.startswith("gpgsig") for line in headers),
    }


def repo_of(path: str) -> dict:
    """A repository's branches, other refs and HEAD."""
    subjects: dict[str, str] = {}
    names = (git_out(path, "for-each-ref", "--format=%(refname:short)", "refs/heads/") or "").split()
    branches = {}
    for name in names:
        shas = (git_out(path, "rev-list", "--topo-order", f"refs/heads/{name}") or "").split()
        branches[name] = [commit_of(path, sha, subjects) for sha in shas]
    refs = []
    for line in (git_out(path, "for-each-ref", "--format=%(refname)%00%(objectname)") or "").splitlines():
        name, _, sha = line.partition("\0")
        if name.startswith("refs/heads/"):
            continue
        subject = (git_out(path, "log", "-1", "--format=%s", sha) or "").rstrip("\n")
        refs.append({"name": name, "subject": subject, "sha": sha, "named_by_sha": f"/{sha[:8]}-" in name})
    head = git_out(path, "symbolic-ref", "-q", "--short", "HEAD")
    return {"branches": branches, "refs": sorted(refs, key=lambda ref: ref["name"]), "head": head.strip() if head else "detached"}


def tree_of(path: str) -> dict:
    """A worktree's branch, HEAD, raw status and merge in progress; nulls where git cannot say."""
    branch = git_out(path, "symbolic-ref", "-q", "--short", "HEAD")
    sha = git_out(path, "rev-parse", "--verify", "-q", "HEAD")
    head = git_out(path, "log", "-1", "--format=%s") if sha else None
    merge = git_out(path, "rev-parse", "--verify", "-q", "MERGE_HEAD")
    return {
        "branch": branch.strip() if branch else None,
        "head": head.rstrip("\n") if head is not None else None,
        "sha": sha.strip() if sha else None,
        "status": git_out(path, "status", "--porcelain", "--untracked-files=all"),
        "merge_head": (git_out(path, "log", "-1", "--format=%s", merge.strip()) or "").rstrip("\n") if merge else None,
    }


def worktrees_of(path: str) -> list[dict]:
    """The repository's registered worktrees, sorted by path."""
    records = []
    for block in (git_out(path, "worktree", "list", "--porcelain") or "").split("\n\n"):
        lines = [line for line in block.split("\n") if line]
        if not lines or not lines[0].startswith("worktree "):
            continue
        where = lines[0].removeprefix("worktree ")
        branch = next((line.removeprefix("branch refs/heads/") for line in lines if line.startswith("branch ")), None)
        records.append(
            {
                "path": where,
                "branch": branch,
                "detached": "detached" in lines,
                "exists": Path(where).exists(),
                "prunable": any(line.startswith("prunable") for line in lines),
            }
        )
    return sorted(records, key=lambda record: record["path"])


def reflog_of(path: str, ref: str) -> list[dict]:
    """A ref's reflog, newest first."""
    lines = (git_out(path, "log", "-g", "--format=%H%x00%gs", ref) or "").splitlines()
    return [{"sha": sha, "message": message} for sha, _, message in (line.partition("\0") for line in lines)]


def file_of(path: str) -> object:
    """A file's text, `{"hex": ...}` when it is not UTF-8, or None when it is not a file."""
    target = Path(path)
    if not target.is_file():
        return None
    data = target.read_bytes()
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return {"hex": data.hex()}


def digest_of(path: str, case: Case) -> object:
    """A file's length and sha256 after the output substitutions, or None when it is absent."""
    text = file_of(path)
    if not isinstance(text, str):
        return None
    text = substitute(text, case)
    return {"length": len(text), "sha256": hashlib.sha256(text.encode()).hexdigest()}


def found(root: str, pattern: str) -> list[str]:
    """The relative paths under `root` matching the glob `pattern`, sorted."""
    return sorted(str(path.relative_to(root)) for path in Path(root).glob(pattern))


def lock_is_free(spec: dict) -> bool:
    """Whether a fresh thread takes and releases the public lock within `LOCK_PROBE` seconds."""
    answer: list[bool] = []

    def probe() -> None:
        lock = held_lock(spec)
        try:
            lock.acquire(timeout=LOCK_PROBE)
        except Exception:
            answer.append(False)
            return
        lock.release()
        answer.append(True)

    thread = threading.Thread(target=probe, daemon=True)
    thread.start()
    thread.join(LOCK_PROBE * 2)
    return bool(answer and answer[0])


def observe(case: Case, wanted: dict) -> None:
    """Fill `case.observed` with what `wanted` asks for, read after the last action."""
    seen = case.observed
    if "repos" in wanted:
        seen["repos"] = {path: repo_of(path) for path in wanted["repos"]}
    if "trees" in wanted:
        seen["trees"] = {path: tree_of(path) for path in wanted["trees"]}
    if "worktrees" in wanted:
        seen["worktrees"] = {path: worktrees_of(path) for path in wanted["worktrees"]}
    if "reflogs" in wanted:
        seen["reflogs"] = {f"{path} {ref}": reflog_of(path, ref) for path, ref in wanted["reflogs"]}
    if "files" in wanted:
        seen["files"] = {path: file_of(path) for path in wanted["files"]}
    if "digests" in wanted:
        seen["digests"] = {path: digest_of(path, case) for path in wanted["digests"]}
    if "exists" in wanted:
        seen["exists"] = {path: Path(path).exists() for path in wanted["exists"]}
    if "dirs" in wanted:
        seen["dirs"] = {path: sorted(os.listdir(path)) if Path(path).is_dir() else None for path in wanted["dirs"]}
    if "find" in wanted:
        seen["find"] = {f"{spec['root']} {spec['pattern']}": found(spec["root"], spec["pattern"]) for spec in wanted["find"]}
    if "environ" in wanted:
        seen["environ"] = {name: os.environ.get(name) for name in wanted["environ"]}
    if wanted.get("board"):
        seen["board"] = {name: brd(case, ["show", card_id], "observe board")["status"] for name, card_id in case.cards.items()}
    if "locks_free" in wanted:
        seen["locks_free"] = {f"{spec['lock']} {spec['path']}": lock_is_free(spec) for spec in wanted["locks_free"]}
    if case.git_calls:
        seen["git_calls"] = case.git_calls
        seen["all_git_calls"] = [argv for index in sorted(case.git_calls, key=int) for argv in case.git_calls[index]]
    if case.command_calls:
        seen["command_calls"] = case.command_calls
    if case.overlap:
        seen["overlap_peak"] = {name: counts[1] for name, counts in case.overlap.items()}


def run_case(request: dict, work: Path) -> dict:
    """Run one case in its own folder under `work`; what each call gave and what the case left, with `given` as requested."""
    case = Case(folder=work / request["id"], group=request["call"])
    case.folder.mkdir(parents=True)
    environment = dict(os.environ)
    given = request["given"]
    raised = None
    try:
        for index, action in enumerate(given["do"]):
            act(case, expand(action, case), index)
    except SetupError as error:
        raised = {"type": "SetupError", "message": substitute(str(error), case)}
    except Exception as error:
        raised = {"type": "SetupError", "message": substitute(f"{type(error).__name__}: {error}", case)}
    try:
        observe(case, expand(given.get("observe", {}), case))
    except Exception as error:
        raised = raised or {"type": "ObserveError", "message": substitute(f"{type(error).__name__}: {error}", case)}
    finally:
        os.environ.clear()
        os.environ.update(environment)
    returned = None if raised is not None else case.entries
    observed = output(case.observed, case)
    return {"id": request["id"], "call": request["call"], "given": given, "returned": returned, "raised": raised, "observed": observed}


def actions_problem(actions: object, group: str, where: str, calls_only: bool = False) -> str | None:
    """What is malformed about a list of actions, or None."""
    if not isinstance(actions, list):
        return f"{where} is not a list"
    for index, action in enumerate(actions):
        here = f"{where}[{index}]"
        kind = kind_of(action)
        if kind is None:
            return f"{here} is not an action of a known kind with only its own options"
        if calls_only and kind != "call":
            return f"{here} is a {kind}, where only calls may stand"
        if kind == "call" and action["call"] not in GROUP_FUNCTIONS[group]:
            return f"{here} calls {action['call']!r}, not a function of {group}"
        if kind == "threads":
            if not isinstance(action["threads"], list) or not action["threads"]:
                return f"{here} holds no thread"
            for number, calls in enumerate(action["threads"]):
                problem = actions_problem(calls, group, f"{here}.threads[{number}]", calls_only=True)
                if problem:
                    return problem
        if kind == "holding":
            spec = action["holding"]
            if not isinstance(spec, dict) or spec.get("lock") not in ("git", "board"):
                return f"{here} holds neither the git nor the board lock"
            problem = actions_problem(spec.get("do"), group, f"{here}.holding.do", calls_only=True)
            if problem:
                return problem
    return None


def read_request(path: Path) -> tuple[Path, list[dict]]:
    """The request's resolved work folder and cases; anything malformed raises `MalformedRequest`."""
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise MalformedRequest(f"cannot read the request {path}: {error}") from error
    if not isinstance(request, dict) or not isinstance(request.get("work"), str) or not isinstance(request.get("cases"), list):
        raise MalformedRequest("the request is not {'work': str, 'cases': list}")
    for index, case in enumerate(request["cases"]):
        if not isinstance(case, dict) or any(key not in case for key in CASE_KEYS):
            raise MalformedRequest(f"case {index} does not hold {', '.join(CASE_KEYS)}")
        if case["call"] not in GROUP_MODULES:
            raise MalformedRequest(f"case {index} ({case['id']}) has the unknown group {case['call']!r}")
        given = case["given"]
        if not isinstance(given, dict) or not isinstance(given.get("observe", {}), dict) or set(given) - {"do", "observe"}:
            raise MalformedRequest(f"case {index} ({case['id']}) has a given that is not {{'do': list, 'observe': object}}")
        problem = actions_problem(given.get("do"), case["call"], f"case {index} ({case['id']}) do")
        if problem:
            raise MalformedRequest(problem)
    Path(request["work"]).mkdir(parents=True, exist_ok=True)
    return Path(request["work"]).resolve(), request["cases"]


def main(argv: list[str]) -> int:
    """Run the request named by `argv[0]` and print the answer; 0, or 2 with one line on stderr for a malformed request."""
    if len(argv) != 1:
        sys.stderr.write("usage: steps_driver.py <request.json>\n")
        return 2
    try:
        work, cases = read_request(Path(argv[0]))
    except MalformedRequest as error:
        sys.stderr.write(f"{error}\n")
        return 2
    answers = [run_case(case, work) for case in cases]
    sys.stdout.write(json.dumps({"cases": answers}) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
