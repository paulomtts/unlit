"""Calls the public functions of `am`'s launcher for each case of a request, and prints what each returned, raised and left.

Run with the pin's interpreter, never imported by a test:

    uv run --project <pin> python launcher_driver.py <request.json>

The request is `{"work": <folder>, "cases": [{"id", "call", "given"}, ...]}`. Each case runs in its own folder
`<work>/<id>/`; in every string of `given`, `<python>` stands for this interpreter and `<case>` for that folder. Stdout
gets one JSON document, `{"cases": [{"id", "call", "given", "returned", "raised", "observed"}, ...]}` in the request's
order, with `given` as requested and this interpreter's path written as `<python>`; the exit code is 0. A malformed
request writes one line to stderr and exits 2 with nothing on stdout.
"""

import fcntl
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

from agent_manager.harness import launcher

PYTHON_TOKEN = "<python>"
"""Stands for this interpreter in what the driver is given and what it prints."""

CASE_TOKEN = "<case>"
"""Stands for a case's own folder in what the driver is given."""

CASE_KEYS = ("id", "call", "given")
"""The keys every case of a request holds."""

TREE_WAIT = 5.0
"""Seconds the driver waits for a tree case's lock to be free."""

TREE_POLL = 0.05
"""Seconds between two tries of a tree case's lock."""

RUNNER_ERRORS: dict[str, Callable[[list[str]], BaseException]] = {
    "FileNotFoundError": lambda argv: FileNotFoundError(2, "No such file or directory", argv[0]),
    "PermissionError": lambda argv: PermissionError(13, "Permission denied", argv[0]),
    "TimeoutExpired": lambda argv: subprocess.TimeoutExpired(argv, 10.0),
    "RuntimeError": lambda argv: RuntimeError("runner broke"),
}
"""The errors a scripted probe runner can raise, by name, each built from the argv it was given."""


class MalformedRequest(ValueError):
    """The request is not `{"work": str, "cases": [{"id", "call", "given"}, ...]}` with known calls."""


class StandIn:
    """A process in this driver's own group, whose `kill` and `wait` only note that they were called."""

    def __init__(self) -> None:
        self.pid = os.getpid()
        self.killed = False
        self.waited = False

    def kill(self) -> None:
        """Note the kill; signal nothing."""
        self.killed = True

    def wait(self) -> None:
        """Note the wait."""
        self.waited = True


def expand(value: object, case_dir: Path) -> object:
    """`value` with `<python>` and `<case>` expanded in every string, keys and non-strings kept."""
    if isinstance(value, str):
        return value.replace(PYTHON_TOKEN, sys.executable).replace(CASE_TOKEN, str(case_dir))
    if isinstance(value, list):
        return [expand(item, case_dir) for item in value]
    if isinstance(value, dict):
        return {key: expand(item, case_dir) for key, item in value.items()}
    return value


def unexpand(value: object) -> object:
    """`value` with this interpreter's path written as `<python>` in every string and key."""
    if isinstance(value, str):
        return value.replace(sys.executable, PYTHON_TOKEN)
    if isinstance(value, list):
        return [unexpand(item) for item in value]
    if isinstance(value, dict):
        return {unexpand(key): unexpand(item) for key, item in value.items()}
    return value


def raised_of(error: BaseException) -> dict:
    """The error as plain data: its type's name and its message."""
    return {"type": type(error).__name__, "message": str(error)}


def scripted_runner(answers: dict | None) -> tuple[Callable[[list[str]], int] | None, list[list[str]]]:
    """A probe runner answering from `answers` by the argv's first element, and the list of argvs it was given."""
    calls: list[list[str]] = []
    if answers is None:
        return None, calls

    def run(argv: list[str]) -> int:
        calls.append(list(argv))
        answer = answers[argv[0]]
        if "raise" in answer:
            raise RUNNER_ERRORS[answer["raise"]](argv)
        if answer.get("mutate"):
            argv.append("--extra")
        return answer["exit"]

    return run, calls


def lock_is_free(lock: Path) -> bool:
    """Whether the driver takes `lock` within `TREE_WAIT` seconds: no process of the tree holds it any more."""
    deadline = time.monotonic() + TREE_WAIT
    with lock.open("a") as handle:
        while True:
            try:
                fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    return False
                time.sleep(TREE_POLL)
            else:
                return True


def with_stdin(text: str, action: Callable[[], object]) -> object:
    """Run `action` with a pipe holding `text` on this process's fd 0, then put the old fd 0 back."""
    read_fd, write_fd = os.pipe()
    os.write(write_fd, text.encode())
    os.close(write_fd)
    saved = os.dup(0)
    try:
        os.dup2(read_fd, 0)
        os.close(read_fd)
        return action()
    finally:
        os.dup2(saved, 0)
        os.close(saved)


def call_run(launch: Callable, given: dict, observed: dict) -> object:
    """Run one `run_*` launcher as `given` says and return its `Outcome` as plain data; fill `observed` even when it raises."""
    spawned: list = []
    kwargs: dict = {}
    if "on_spawn" in given:

        def record(process: subprocess.Popen) -> None:
            spawned.append(process)
            observed["spawn_calls"] = len(spawned)
            observed["spawn_saw_live_process"] = process.poll() is None
            observed["spawn_args0"] = process.args[0]

        def broke(process: subprocess.Popen) -> None:
            spawned.append(process)
            observed["spawn_calls"] = len(spawned)
            raise RuntimeError("hook broke")

        hooks = {None: None, "record": record, "raise": broke}
        kwargs["on_spawn"] = hooks[given["on_spawn"]]
    timeout = float("nan") if given["timeout"] == "nan" else given["timeout"]
    stdout_path = Path(given["stdout_path"])

    def action() -> object:
        return launch(given["argv"], cwd=Path(given["cwd"]), timeout=timeout, stdout_path=stdout_path, **kwargs)

    try:
        outcome = with_stdin(given["stdin"], action) if "stdin" in given else action()
    finally:
        observed["log"] = stdout_path.read_text(encoding="utf-8") if stdout_path.is_file() else None
        if given.get("on_spawn") == "record" and spawned:
            observed["spawn_returncode"] = spawned[0].returncode
        if given.get("on_spawn") == "raise" and spawned:
            observed["child_exited"] = spawned[0].poll() is not None
        if "lock" in given:
            observed["ready"] = Path(given["ready"]).exists()
            observed["tree_gone"] = lock_is_free(Path(given["lock"]))
    return {
        "argv": outcome.argv,
        "exit_code": outcome.exit_code,
        "timed_out": outcome.timed_out,
        "duration": outcome.duration,
        "stdout_path": str(outcome.stdout_path),
    }


def call_wrap_argv(given: dict, observed: dict) -> object:
    """`wrap_argv(mode, argv, cwd)`, noting whether the passed list was left as it was and a new list came back."""
    argv = given["argv"]
    before = list(argv)
    try:
        wrapped = launcher.wrap_argv(given["mode"], argv, Path(given["cwd"]))
    finally:
        observed["input_unchanged"] = argv == before
    observed["new_list"] = wrapped is not argv
    return wrapped


def call_kill_tree(given: dict, observed: dict) -> object:
    """`kill_tree` on a stand-in in this driver's own group, noting whether it was killed and waited for."""
    if given["process"] != "own-group":
        raise MalformedRequest(f"kill_tree is only given own-group, not {given['process']!r}")
    stand_in = StandIn()
    try:
        return launcher.kill_tree(stand_in)
    finally:
        observed["killed"] = stand_in.killed
        observed["waited"] = stand_in.waited


def call_steps(answer: Callable[[dict, Callable | None], object], given: dict, observed: dict) -> object:
    """Clear the probe cache once, then answer each step with its own scripted runner; note each runner's argvs."""
    launcher.clear_probe_cache()
    results: list[dict] = []
    calls: list[list[list[str]]] = []
    observed["runner_calls"] = calls
    for step in given["steps"]:
        runner, seen = scripted_runner(step["runner"])
        try:
            results.append({"returned": answer(step, runner)})
        except Exception as error:
            results.append({"raised": raised_of(error)})
        calls.append(seen)
    return results


def resolved(step: dict, runner: Callable | None) -> object:
    """`resolve_isolation` for one step, as plain data."""
    isolation = launcher.resolve_isolation(step["requested"], runner=runner)
    return {"mode": isolation.mode, "warning": isolation.warning}


CALLS: dict[str, Callable[[dict, dict], object]] = {
    "run_direct": lambda given, observed: call_run(launcher.run_direct, given, observed),
    "run_bwrap": lambda given, observed: call_run(launcher.run_bwrap, given, observed),
    "run_unshare": lambda given, observed: call_run(launcher.run_unshare, given, observed),
    "wrap_argv": call_wrap_argv,
    "get_launcher": lambda given, observed: launcher.get_launcher(given["kind"]).__name__,
    "launchers": lambda given, observed: {mode: None if fn is None else fn.__name__ for mode, fn in launcher.LAUNCHERS.items()},
    "kill_tree": call_kill_tree,
    "probe": lambda given, observed: call_steps(lambda step, runner: launcher.probe(step["mode"], runner=runner), given, observed),
    "resolve_isolation": lambda given, observed: call_steps(resolved, given, observed),
    "default_probe_runner": lambda given, observed: launcher.default_probe_runner(given["argv"]),
}
"""Every call the driver supports, by name: each takes the expanded `given` and the case's `observed`, and returns plain data."""


def read_request(path: Path) -> tuple[Path, list[dict]]:
    """The request's work folder and cases; anything malformed raises `MalformedRequest`."""
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise MalformedRequest(f"cannot read the request {path}: {error}") from error
    if not isinstance(request, dict) or not isinstance(request.get("work"), str) or not isinstance(request.get("cases"), list):
        raise MalformedRequest("the request is not {'work': str, 'cases': list}")
    for index, case in enumerate(request["cases"]):
        if not isinstance(case, dict) or any(key not in case for key in CASE_KEYS):
            raise MalformedRequest(f"case {index} does not hold {', '.join(CASE_KEYS)}")
        if case["call"] not in CALLS:
            raise MalformedRequest(f"case {index} ({case['id']}) has the unknown call {case['call']!r}")
        if not isinstance(case["given"], dict):
            raise MalformedRequest(f"case {index} ({case['id']}) has a given that is not an object")
    return Path(request["work"]), request["cases"]


def run_case(case: dict, work: Path) -> dict:
    """Run one case in its own folder under `work`; what it returned, raised and left behind, with `given` as requested."""
    case_dir = work / case["id"]
    case_dir.mkdir(parents=True)
    given = expand(case["given"], case_dir)
    for name, text in given.get("files", {}).items():
        path = Path(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    observed: dict = {}
    try:
        returned, raised = CALLS[case["call"]](given, observed), None
    except Exception as error:
        returned, raised = None, raised_of(error)
    return {"id": case["id"], "call": case["call"], "given": case["given"], "returned": returned, "raised": raised, "observed": observed}


def main(argv: list[str]) -> int:
    """Run the request named by `argv[0]` and print the answer; 0, or 2 with one line on stderr for a malformed request."""
    if len(argv) != 1:
        sys.stderr.write("usage: launcher_driver.py <request.json>\n")
        return 2
    try:
        work, cases = read_request(Path(argv[0]))
    except MalformedRequest as error:
        sys.stderr.write(f"{error}\n")
        return 2
    answers = [run_case(case, work) for case in cases]
    sys.stdout.write(json.dumps(unexpand({"cases": answers})) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
