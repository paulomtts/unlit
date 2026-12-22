"""Integration: `VerifyService.run_suite` over the wired program's real suite logs in the sandbox and the command runner
edge fake."""

import inspect
import re
import shutil
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.modules.workflow.application.wired import Wired, running, wired
from unlit.kernel.usage import ResourceUse
from unlit.modules.workflow.application.ports.command_runner import CommandRunner
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import VerifyError

WT = str(SANDBOX / "case" / "wt")
LOGS = SANDBOX / "case" / "logs"
GREEN = CommandResult(0, "fine\n", "")
TIMED_OUT_TAIL = "exit -9 (signal SIGKILL) — unlit: timed out after 3600s; the command and what it started were killed"


def program(
    commands: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (([], GREEN),),
    *,
    logs: bool = False,
    unresolvable: Iterable[str] = (),
) -> Wired:
    """A wired program whose runner knows the folder `WT` and answers `commands`; with `logs`, the folder `LOGS` is made."""
    return wired(folders=[Path(WT), *([LOGS] if logs else [])], commands=commands, unresolvable=unresolvable)


def verify(w: Wired, runner: CommandRunner | None = None) -> VerifyService:
    return VerifyService(runner or w.fakes.commands, w.app.ports.workflow.logs, w.app.ports.workflow.journal)


def logged() -> dict[Path, str]:
    return {path: path.read_text(encoding="utf-8") for path in sorted(LOGS.iterdir())}


def test_run_suite_takes_explore_before_the_keyword_only_options():
    parameters = inspect.signature(VerifyService.run_suite).parameters
    shape = [(name, parameter.kind.name, parameter.default) for name, parameter in parameters.items()]
    assert shape == [
        ("self", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("commands", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("worktree", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("explore", "POSITIONAL_OR_KEYWORD", None),
        ("log_dir", "KEYWORD_ONLY", None),
        ("run_id", "KEYWORD_ONLY", None),
        ("card", "KEYWORD_ONLY", None),
        ("nice", "KEYWORD_ONLY", 0),
    ]


def test_an_explore_command_whose_program_does_not_resolve_is_skipped():
    w = program(unresolvable=["no", "card-tool"])
    explore = {"verification": {"typecheck": "no separate lint command; see CLAUDE.md", "lint": ["ruff check ."]}}
    result = verify(w).run_suite(["uv run pytest", "card-tool --all"], WT, explore)
    runner = w.fakes.commands
    assert [call[0] for call in runner.calls] == [["uv", "run", "pytest"], ["card-tool", "--all"], ["ruff", "check", "."]]
    assert runner.resolved == [("no", WT), ("ruff", WT)]
    assert [row["command"] for row in result["verified"]] == ["uv run pytest", "card-tool --all", "ruff check ."]


def test_an_explore_lint_list_naming_one_program_twice_runs_both():
    w = program()
    explore = {"verification": {"lint": ["ruff check .", "ruff format --check ."]}}
    result = verify(w).run_suite([], WT, explore)
    runner = w.fakes.commands
    assert runner.resolved == [("ruff", WT), ("ruff", WT)]
    assert [call[0] for call in runner.calls] == [["ruff", "check", "."], ["ruff", "format", "--check", "."]]
    assert result["passed"] is True


def test_a_timed_out_command_is_a_red_row_and_stops_the_suite():
    timed_out = CommandResult.timed_out(3600.0, "partial\n", "")
    w = program([(["first"], timed_out), ([], GREEN)], logs=True)
    result = verify(w).run_suite(["first", "second"], WT, log_dir=LOGS)
    header = "==> first (exit -9 (signal SIGKILL))\n"
    notice = "unlit: timed out after 3600s; the command and what it started were killed\n"
    assert result == {
        "passed": False,
        "verified": [{"command": "first", "ok": False, "exit_code": -9, "tail": TIMED_OUT_TAIL}],
        "detail": f"verification failed: first — {TIMED_OUT_TAIL}",
    }
    assert [call[0] for call in w.fakes.commands.calls] == [["first"]]
    assert logged() == {LOGS / "stderr.log": header + notice, LOGS / "stdout.log": header + "partial\n"}


@pytest.mark.parametrize("ids", [
    pytest.param({}, id="no ids"),
    pytest.param({"run_id": "", "card": "  "}, id="both blank"),
    pytest.param({"run_id": None, "card": "\t"}, id="none and blank"),
])
def test_the_runner_gets_no_overlay_without_ids(ids: Mapping[str, object]):
    w = program()
    verify(w).run_suite(["a"], WT, **ids)
    assert w.fakes.commands.calls == [(["a"], WT, None)]


def test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked():
    w = program()
    result = verify(w).run_suite(["a"], Path(f"  {WT} "))
    assert w.fakes.commands.calls == [(["a"], WT, None)]
    assert result["passed"] is True
    assert w.fakes.commands.niceness == [0]


class LogsRemovedAtSecond:
    """The `runner` it wraps, which removes the real folder `LOGS` when it is asked to run `second`, before it runs;
    `removed` holds what the logs held at that moment."""

    def __init__(self, runner: CommandRunner) -> None:
        self.runner = runner
        self.removed: dict[Path, str] = {}

    def is_directory(self, path: str) -> bool:
        return self.runner.is_directory(path)

    def resolves(self, program: str, cwd: str) -> bool:
        return self.runner.resolves(program, cwd)

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None, nice: int = 0) -> CommandResult:
        if argv == ["second"]:
            self.removed = logged()
            shutil.rmtree(LOGS)
        return self.runner.run(argv, cwd, env, nice)


def test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section():
    w = program(logs=True)
    runner = LogsRemovedAtSecond(w.fakes.commands)
    with pytest.raises(FileNotFoundError) as raised:
        verify(w, runner).run_suite(["first", "second", "third"], WT, log_dir=LOGS)
    assert str(raised.value) == f"[Errno 2] No such file or directory: '{LOGS}/stdout.log'"
    assert [call[0] for call in w.fakes.commands.calls] == [["first"], ["second"]]
    assert runner.removed == {LOGS / "stderr.log": "==> first (exit 0)\n", LOGS / "stdout.log": "==> first (exit 0)\nfine\n"}


RED = CommandResult(1, "ok so far\n", "lint: 2 errors\n")


def test_run_commands_answers_ok_and_the_failures_detail():
    w = program([(["lint"], RED), ([], GREEN)], logs=True)
    service = verify(w)

    passed = service.run_commands(("uv run pytest",), WT, run_id="run-1", card="card-1")
    nothing = service.run_commands([], WT)
    failed = service.run_commands(["uv run pytest", "uv run lint", "uv run never"], WT, log_dir=LOGS)

    assert (passed, list(passed)) == ({"ok": True, "feedback": ""}, ["ok", "feedback"])
    assert nothing == {"ok": True, "feedback": ""}
    assert (failed, list(failed)) == (
        {"ok": False, "feedback": "verification failed: uv run lint — exit 1 — lint: 2 errors"}, ["ok", "feedback"])
    assert w.fakes.commands.calls == [
        (["uv", "run", "pytest"], WT, {"UNLIT_RUN_ID": "run-1", "UNLIT_CARD_ID": "card-1"}),
        (["uv", "run", "pytest"], WT, None),
        (["uv", "run", "lint"], WT, None),
    ]
    assert logged() == {
        LOGS / "stderr.log": "==> uv run pytest (exit 0)\n==> uv run lint (exit 1)\nlint: 2 errors\n",
        LOGS / "stdout.log": "==> uv run pytest (exit 0)\nfine\n==> uv run lint (exit 1)\nok so far\n",
    }


def test_run_commands_never_runs_explores_commands():
    parameters = list(inspect.signature(VerifyService.run_commands).parameters)
    w = program()

    answer = verify(w).run_commands(["uv run lint"], WT)

    assert parameters == ["self", "step_commands", "worktree", "log_dir", "run_id", "card", "nice"]
    assert w.fakes.commands.resolved == []
    assert [call[0] for call in w.fakes.commands.calls] == [["uv", "run", "lint"]]
    assert answer == {"ok": True, "feedback": ""}


@pytest.mark.parametrize("commands, worktree, message", [
    pytest.param(["uv run lint"], "relative/wt", "verify.run_suite needs an existing absolute worktree directory, got 'relative/wt'",
                 id="a relative worktree"),
    pytest.param(["uv run lint"], None, "verify.run_suite needs an absolute worktree path, got None", id="no worktree"),
    pytest.param("uv run lint", WT, "verify.run_suite needs a sequence of commands, got 'uv run lint'", id="a string of commands"),
])
def test_run_commands_refuses_before_anything_runs(commands, worktree, message):
    w = program()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        verify(w).run_commands(commands, worktree)

    assert str(raised.value) == message
    assert w.fakes.commands.calls == []


def test_run_commands_raises_verify_error_for_a_program_that_cannot_start():
    missing = FileNotFoundError(2, "No such file or directory", "nosuch")
    w = program([(["nosuch"], missing)])

    with pytest.raises(VerifyError) as raised:
        verify(w).run_commands(["nosuch --flag"], WT)

    assert raised.value.argv == ["nosuch", "--flag"]
    assert raised.value.__cause__ is missing


def test_the_suite_passes_the_niceness_to_every_command():
    w = program(logs=True)

    result = verify(w).run_suite(["uv run pytest", "uv run lint"], WT, log_dir=LOGS, nice=10)

    runner = w.fakes.commands
    assert (runner.niceness, [call[0] for call in runner.calls]) == (
        [10, 10], [["uv", "run", "pytest"], ["uv", "run", "lint"]])
    assert [row["command"] for row in result["verified"]] == ["uv run pytest", "uv run lint"]
    assert logged() == {
        LOGS / "stderr.log": "==> uv run pytest (exit 0)\n==> uv run lint (exit 0)\n",
        LOGS / "stdout.log": "==> uv run pytest (exit 0)\nfine\n==> uv run lint (exit 0)\nfine\n",
    }


def test_run_commands_passes_the_niceness_through():
    w = program()

    answer = verify(w).run_commands(["uv run lint"], WT, nice=7)

    assert (answer, w.fakes.commands.niceness) == ({"ok": True, "feedback": ""}, [7])


RUN_ID = "run-1"
FIRST_USE = ResourceUse(10.0, 300_000, 20.0)
SECOND_USE = ResourceUse(5.0, 500_000, 8.0)
SUITE_COST = {"class": "gate", "wall_seconds": 28.0, "cpu_seconds": 15.0, "peak_rss_kb": 500_000}


def costs(w: Wired) -> list[tuple[str | None, str | None, str | None, int | None, object]]:
    rows = w.app.ports.runstore.events_reader.read_run(RUN_ID, None, None, None, None).rows
    return [(row.story_id, row.card_id, row.phase, row.attempt, row.payload) for row in rows if row.kind == "step_cost"]


@pytest.mark.parametrize("card", [pytest.param("c-1", id="a card"), pytest.param(None, id="no card")])
def test_a_suite_records_one_cost_for_all_its_commands(card):
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)), (["second"], CommandResult(0, "", "", SECOND_USE))])

    with running(w, RUN_ID):
        result = verify(w).run_suite(["first", "second"], WT, card=card)
        recorded = costs(w)

    assert (result["passed"], [row["command"] for row in result["verified"]], recorded) == (
        True, ["first", "second"], [(None, card, None, None, SUITE_COST)])


def test_a_red_suite_still_records_its_cost():
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)),
                 (["second"], CommandResult(1, "", "boom\n", SECOND_USE)),
                 (["third"], CommandResult(0, "", "", ResourceUse(99.0, 900_000, 99.0)))])

    with running(w, RUN_ID):
        result = verify(w).run_suite(["first", "second", "third"], WT, card="c-1")
        recorded = costs(w)

    assert (result["passed"], [call[0] for call in w.fakes.commands.calls], recorded) == (
        False, [["first"], ["second"]], [(None, "c-1", None, None, SUITE_COST)])


def test_a_suite_with_no_usage_records_none():
    w = program()

    with running(w, RUN_ID):
        result = verify(w).run_suite(["a", "b"], WT, card="c-1")
        recorded = costs(w)

    assert (result["passed"], recorded) == (True, [])


def test_a_command_that_cannot_start_records_no_cost():
    missing = FileNotFoundError(2, "No such file or directory", "nosuch")
    w = program([(["first"], CommandResult(0, "fine\n", "", FIRST_USE)), (["nosuch"], missing)])

    with running(w, RUN_ID):
        with pytest.raises(VerifyError):
            verify(w).run_suite(["first", "nosuch"], WT, card="c-1")
        recorded = costs(w)

    assert recorded == []
