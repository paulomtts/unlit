"""Integration: the `run_suite` cases of the steps seam recording, replayed against `VerifyService.run_suite` over the
real suite logs of a wired program, one per case, and a fresh `FakeCommandRunner` per step: `<case>` is read as a
folder of the sandbox, `<python>` kept as written; a snapshot is every file of the sandbox, the program's data folder
included, written since the wiring until that step."""

import hashlib
import shlex
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.modules.workflow.application.wired import wired
from tests.modules.workflow.verify_recording import RUNS, Case, Run, build, expand, plain, suite_cases
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import VerifyError

CASE = str(SANDBOX / "case")
MASKS = {"<case>": CASE}
LAUNCH_ERRORS = {
    "FileNotFoundError": lambda argv: FileNotFoundError(2, "No such file or directory", argv[0]),
    "PermissionError": lambda argv: PermissionError(13, "Permission denied", argv[0]),
    "NotADirectoryError": lambda argv: NotADirectoryError(20, "Not a directory", argv[0]),
}
NOT_COMPARED = {"environ", "trees", "captured"}


def _named(args: dict[str, Any]) -> list[Any]:
    """Every command a recorded `run_suite` step names, as recorded: its commands, then Explore's typecheck and lint."""
    commands = args.get("commands")
    if isinstance(commands, dict) and "$tuple" in commands:
        commands = commands["$tuple"]
    named = list(commands) if isinstance(commands, list) else []
    explore = args.get("explore")
    verification = explore.get("verification") if isinstance(explore, dict) else None
    if isinstance(verification, dict):
        named.append(verification.get("typecheck"))
        lint = verification.get("lint")
        named.extend(lint if isinstance(lint, list) else [])
    return named


def _argv(command: Any) -> list[str] | None:
    """The argv a recorded command is run as, `<case>` expanded; `None` for anything that is not a command."""
    built = build(expand(command, MASKS))
    if isinstance(built, str):
        try:
            return shlex.split(built) or None
        except ValueError:
            return None
    if isinstance(built, (list, tuple)) and built and all(isinstance(word, str) for word in built):
        return list(built)
    return None


def _real(run: Run) -> CommandResult:
    return CommandResult(run.exit_code, expand(run.stdout, MASKS), expand(run.stderr, MASKS))


def _scripted(answer: dict[str, Any], argv: list[str]) -> CommandResult | BaseException:
    if "raise" in answer:
        return LAUNCH_ERRORS[answer["raise"]](argv)
    return CommandResult(answer["exit_code"], answer["stdout"], answer["stderr"])


def _script(step: dict[str, Any]) -> tuple[list[tuple[list[str], CommandResult | BaseException]], dict[tuple[str, ...], Run]]:
    """The fake runner's answers for a step, one per command it names, and the `RUNS` entry of each real command."""
    named = [(command, _argv(command)) for command in _named(step["args"])]
    if "runner" not in step:
        runs = {tuple(argv): RUNS[command] for command, argv in named if argv is not None}
        return [(list(argv), _real(run)) for argv, run in runs.items()], runs
    answers: list[tuple[list[str], CommandResult | BaseException]] = []
    for _, argv in named:
        recorded = [answer for answer in step["runner"]["answers"] if argv and all(token in argv for token in answer["when"])]
        if argv and recorded:
            answers.append((argv, _scripted(recorded[0], argv)))
    return answers, {}


def _raised(error: Exception) -> dict[str, Any]:
    attributes = {"argv": error.argv, "message": error.message} if isinstance(error, VerifyError) else {}
    return {"attributes": attributes, "message": str(error), "type": type(error).__name__}


def _call(call: tuple[list[str], str, dict[str, str] | None]) -> dict[str, Any]:
    argv, cwd, env = call
    return {"argv": argv, "cwd": cwd, "env": "absent" if env is None else env}


def _files() -> set[str]:
    return {str(path) for path in SANDBOX.rglob("*") if path.is_file()}


def _text(path: str, written: dict[str, str]) -> str | None:
    """The file's text on disk, else what a scripted command wrote there, else `None`."""
    return Path(path).read_text(encoding="utf-8") if Path(path).is_file() else written.get(path)


def _digest(text: str) -> dict[str, Any]:
    masked = text.replace(CASE, "<case>")
    return {"length": len(masked), "sha256": hashlib.sha256(masked.encode()).hexdigest()}


@pytest.mark.parametrize("case", suite_cases())
def test_each_run_suite_case_answers_what_am_recorded(case: Case):
    w = wired(folders=[Path(CASE)])
    logs = w.app.ports.workflow.logs
    wiring = _files()
    directories = {CASE}
    answers: list[dict[str, Any]] = []
    calls: dict[str, list[dict[str, Any]]] = {}
    written: dict[str, str] = {}
    snapshots: dict[str, list[str]] = {}
    for step in case.given["do"]:
        if "mkdir" in step or "repo" in step:
            folder = expand(step.get("mkdir") or step.get("repo"), MASKS)
            directories.add(folder)
            Path(folder).mkdir(parents=True, exist_ok=True)
        if "snapshot" in step:
            snapshots[step["snapshot"]["name"]] = sorted(_files() - wiring)
        if step.get("call") != "run_suite":
            continue
        script, runs = _script(step)
        runner = FakeCommandRunner(script, directories=directories)
        try:
            answers.append({"returned": plain(VerifyService(runner, logs, w.app.ports.workflow.journal).run_suite(
                **build(expand(step["args"], MASKS))))})
        except (ValueError, VerifyError, OSError) as error:
            answers.append({"raised": _raised(error)})
        if step.get("runner", {}).get("record"):
            calls[str(len(answers) - 1)] = [_call(call) for call in runner.calls]
        for argv, _, _ in runner.calls:
            if tuple(argv) in runs:
                written.update(expand(runs[tuple(argv)].writes, MASKS))
    wanted = case.given.get("observe", {})
    seen: dict[str, Any] = {}
    if calls:
        seen["command_calls"] = calls
    if "files" in wanted:
        seen["files"] = {path: _text(path, written) for path in expand(wanted["files"], MASKS)}
    if "digests" in wanted:
        seen["digests"] = {path: _digest(Path(path).read_text(encoding="utf-8")) for path in expand(wanted["digests"], MASKS)}
    if "dirs" in wanted:
        seen["dirs"] = {
            path: sorted(name.name for name in Path(path).iterdir() if name.is_file()) for path in expand(wanted["dirs"], MASKS)
        }
    if snapshots:
        seen["snapshots"] = snapshots
    expected = {key: value for key, value in expand(case.observed, MASKS).items() if key not in NOT_COMPARED}
    assert (answers, case.raised, seen) == (expand(case.returned, MASKS), None, expected)
