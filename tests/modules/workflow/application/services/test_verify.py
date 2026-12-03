"""Integration: `VerifyService.run_suite` over a fake runner and fake logs."""

import inspect
from collections.abc import Mapping
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_suite_logs import FakeSuiteLogs
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
LOGS = Path("/case/logs")
GREEN = CommandResult(0, "fine\n", "")
TIMED_OUT_TAIL = "exit -9 (signal SIGKILL) — unlit: timed out after 3600s; the command and what it started were killed"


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
    ]


def test_an_explore_command_whose_program_does_not_resolve_is_skipped():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT], unresolvable=["no", "card-tool"])
    explore = {"verification": {"typecheck": "no separate lint command; see CLAUDE.md", "lint": ["ruff check ."]}}
    result = VerifyService(runner, FakeSuiteLogs()).run_suite(["uv run pytest", "card-tool --all"], WT, explore)
    assert [call[0] for call in runner.calls] == [["uv", "run", "pytest"], ["card-tool", "--all"], ["ruff", "check", "."]]
    assert runner.resolved == [("no", WT), ("ruff", WT)]
    assert [row["command"] for row in result["verified"]] == ["uv run pytest", "card-tool --all", "ruff check ."]


def test_an_explore_lint_list_naming_one_program_twice_runs_both():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    explore = {"verification": {"lint": ["ruff check .", "ruff format --check ."]}}
    result = VerifyService(runner, FakeSuiteLogs()).run_suite([], WT, explore)
    assert runner.resolved == [("ruff", WT), ("ruff", WT)]
    assert [call[0] for call in runner.calls] == [["ruff", "check", "."], ["ruff", "format", "--check", "."]]
    assert result["passed"] is True


def test_a_timed_out_command_is_a_red_row_and_stops_the_suite():
    timed_out = CommandResult.timed_out(3600.0, "partial\n", "")
    runner = FakeCommandRunner([(["first"], timed_out), ([], GREEN)], directories=[WT])
    logs = FakeSuiteLogs([LOGS])
    result = VerifyService(runner, logs).run_suite(["first", "second"], WT, log_dir=LOGS)
    header = "==> first (exit -9 (signal SIGKILL))\n"
    notice = "unlit: timed out after 3600s; the command and what it started were killed\n"
    assert result == {
        "passed": False,
        "verified": [{"command": "first", "ok": False, "exit_code": -9, "tail": TIMED_OUT_TAIL}],
        "detail": f"verification failed: first — {TIMED_OUT_TAIL}",
    }
    assert [call[0] for call in runner.calls] == [["first"]]
    assert logs.files == {LOGS / "stdout.log": header + "partial\n", LOGS / "stderr.log": header + notice}


@pytest.mark.parametrize("ids", [
    pytest.param({}, id="no ids"),
    pytest.param({"run_id": "", "card": "  "}, id="both blank"),
    pytest.param({"run_id": None, "card": "\t"}, id="none and blank"),
])
def test_the_runner_gets_no_overlay_without_ids(ids: Mapping[str, object]):
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    VerifyService(runner, FakeSuiteLogs()).run_suite(["a"], WT, **ids)
    assert runner.calls == [(["a"], WT, None)]


def test_a_path_worktree_with_surrounding_spaces_is_stripped_then_checked():
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])
    result = VerifyService(runner, FakeSuiteLogs()).run_suite(["a"], Path(f"  {WT} "))
    assert runner.calls == [(["a"], WT, None)]
    assert result["passed"] is True


class VanishingLogsRunner(FakeCommandRunner):
    """Removes `LOGS` from `logs` when it is asked to run `second`."""

    def __init__(self, logs: FakeSuiteLogs) -> None:
        super().__init__([([], GREEN)], directories=[WT])
        self.logs = logs

    def run(self, argv: list[str], cwd: str, env: Mapping[str, str] | None) -> CommandResult:
        if argv == ["second"]:
            self.logs.folders.discard(LOGS)
        return super().run(argv, cwd, env)


def test_a_log_dir_that_disappears_between_two_commands_raises_and_keeps_the_first_section():
    logs = FakeSuiteLogs([LOGS])
    runner = VanishingLogsRunner(logs)
    with pytest.raises(FileNotFoundError) as raised:
        VerifyService(runner, logs).run_suite(["first", "second", "third"], WT, log_dir=LOGS)
    assert str(raised.value) == "[Errno 2] No such file or directory: '/case/logs/stdout.log'"
    assert [call[0] for call in runner.calls] == [["first"], ["second"]]
    assert logs.files == {LOGS / "stdout.log": "==> first (exit 0)\nfine\n", LOGS / "stderr.log": "==> first (exit 0)\n"}
