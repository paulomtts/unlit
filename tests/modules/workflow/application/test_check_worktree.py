"""Integration: a checker run once in a worktree, with no attempt folder, answered as a result through the controller."""

import hashlib
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import (
    CheckSettings,
    CheckUnrunnable,
    CheckWorktree,
    StepRefused,
    WorktreeChecked,
)
from unlit.modules.workflow.domain.command_result import CommandResult

WT = "/case/wt"
ROOT = Path(WT)
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = CommandResult(
    1, '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n', ""
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


ONLY_PROFILE = {"unlit.toml": sha(PROFILE)}
FINGERPRINT = {"pyproject.toml": sha(b"project"), "unlit.toml": sha(PROFILE)}
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": ONLY_PROFILE}
NO_DOCUMENT = (
    'lint printed no findings document (one JSON object with a "findings" list): the output is not JSON: Expecting value:'
    " line 1 column 1 (char 0) (argv=['lint'])"
)

ROWS = [
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, CheckSettings(("lint",))), WorktreeChecked(CLEAN_REPORT),
                 [(["lint"], WT, None)], id="a clean check is checked and clean"),
    pytest.param([(["lint"], ONE_FINDING)], CheckWorktree(ROOT, CheckSettings(("lint",), protected=("pyproject.toml",))),
                 WorktreeChecked({
                     "clean": False,
                     "count": 1,
                     "findings": [{"command": "lint", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401",
                                   "fix": None, "hint": None}],
                     "detail": "1 finding(s) from the check:\n- a.py:3: unused import [F401]",
                     "protected": FINGERPRINT,
                 }),
                 [(["lint"], WT, None)], id="findings are checked, not unrunnable, and name no findings file"),
    pytest.param([(["lint-a"], NONE_FOUND), (["lint-b"], NONE_FOUND)], CheckWorktree(ROOT, CheckSettings(("lint-a", "lint-b"))),
                 WorktreeChecked(CLEAN_REPORT), [(["lint-a"], WT, None), (["lint-b"], WT, None)], id="two commands run in order"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope")), (["lint"], NONE_FOUND)],
                 CheckWorktree(ROOT, CheckSettings(("nope", "lint"))),
                 CheckUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], WT, None)], id="a checker that cannot start is unrunnable naming it"),
    pytest.param([(["lint"], CommandResult(2, '{"findings": []}\n', ""))], CheckWorktree(ROOT, CheckSettings(("lint",))),
                 CheckUnrunnable("lint exited 2 but reported no finding (argv=['lint'])"),
                 [(["lint"], WT, None)], id="a checker that fails with no finding is unrunnable"),
    pytest.param([(["lint"], CommandResult(0, "not json\n", ""))], CheckWorktree(ROOT, CheckSettings(("lint",))),
                 CheckUnrunnable(NO_DOCUMENT), [(["lint"], WT, None)],
                 id="a checker that prints no findings document is unrunnable, not clean"),
    pytest.param([], CheckWorktree(Path("/case/missing"), CheckSettings(("lint",))),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('/case/missing')"),
                 [], id="a worktree that does not exist is refused"),
    pytest.param([], CheckWorktree(Path("wt"), CheckSettings(("lint",))),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], id="a relative worktree is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(())),
                 StepRefused("check.run needs at least one checker command, got ()"),
                 [], id="a checker with no command is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(("  ",))),
                 StepRefused("check.run needs at least one checker command, got ('  ',)"),
                 [], id="a checker of blank commands is refused"),
    pytest.param([], CheckWorktree(ROOT, CheckSettings(("lint",), protected=("../x",))),
                 StepRefused("a protected path must be a relative path inside the repository, got '../x'"),
                 [], id="a protected path outside the repository is refused"),
]


def a_tree() -> FakeFiles:
    return FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "pyproject.toml": b"project"}, folders=[ROOT])


@pytest.mark.parametrize("given, when, then, ran", ROWS)
def test_check_worktree(given, when, then, ran):
    runner = FakeCommandRunner(given, directories=[WT])

    result = walk_parts(runner=runner, files=a_tree()).controller.check_worktree(when)

    assert (result, runner.calls) == (then, ran)


def test_an_unexpected_error_propagates():
    runner = FakeCommandRunner([(["lint"], RuntimeError("boom"))], directories=[WT])

    with pytest.raises(RuntimeError, match="boom"):
        walk_parts(runner=runner, files=a_tree()).controller.check_worktree(CheckWorktree(ROOT, CheckSettings(("lint",))))
