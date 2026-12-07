"""Integration: a verification suite judged in a worktree, answered as a result through the controller."""

from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import (
    StepRefused,
    SuiteFailed,
    SuiteMissing,
    SuiteUnrunnable,
    SuiteVerified,
    VerifySuite,
)
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
GREEN = CommandResult(0, "1 passed\n", "")
RED = CommandResult(1, "", "1 failed\n")
CALLER_EMPTY = (
    "no full-suite command is available for this repo, so nothing downstream could verify this subtask — Ship would run"
    " zero commands and still report success. The caller passed an empty verification.fullSuite; the orchestrator"
    " discovers these from origin/<baseBranch>, so check that the base branch actually documents its test commands."
    " Document the command, pass verification.fullSuite explicitly, or set allowNoVerification: true to proceed"
    " unverified on purpose."
)

ROWS = [
    pytest.param([(["ruff"], GREEN), (["pytest"], GREEN)], VerifySuite(Path(WT), ("ruff check", "pytest"), False),
                 SuiteVerified(), [(["ruff", "check"], WT), (["pytest"], WT)], id="a green suite is verified"),
    pytest.param([(["ruff"], GREEN), (["pytest"], RED)], VerifySuite(Path(WT), ("ruff check", "pytest"), False),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["ruff", "check"], WT), (["pytest"], WT)],
                 id="a red command fails with the suite's detail"),
    pytest.param([(["pytest"], RED)], VerifySuite(Path(WT), ("pytest",), True),
                 SuiteFailed("verification failed: pytest — exit 1 — 1 failed"), [(["pytest"], WT)],
                 id="an opt-out does not skip a given suite"),
    pytest.param([], VerifySuite(Path(WT), (), False), SuiteMissing(CALLER_EMPTY), [],
                 id="an empty suite not allowed is missing and runs nothing"),
    pytest.param([], VerifySuite(Path(WT), (), True), SuiteVerified(), [],
                 id="an empty suite allowed is verified and runs nothing"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope"))],
                 VerifySuite(Path(WT), ("nope",), False),
                 SuiteUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], WT)], id="a command that cannot start is unrunnable naming it"),
    pytest.param([], VerifySuite(Path("/case/missing"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('/case/missing')"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], VerifySuite(Path("wt"), ("pytest",), False),
                 StepRefused("verify.run_suite needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
]


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_verify_suite(given, when, then, ran):
    runner = FakeCommandRunner(given, directories=[WT])

    result = walk_parts(runner=runner).controller.verify_suite(when)

    assert (result, [(argv, cwd) for argv, cwd, _env in runner.calls]) == (then, ran)
