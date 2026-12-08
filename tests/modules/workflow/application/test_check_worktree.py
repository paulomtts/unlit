"""Integration: a checker run once in a worktree, with no attempt folder, answered as a result through the controller."""

import hashlib
from pathlib import Path

import pytest

from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.helpers import walk_parts
from unlit.modules.workflow.contract import (
    CheckUnrunnable,
    CheckWorktree,
    StepRefused,
    WorktreeChecked,
)
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import GitError

WT = "/case/wt"
ROOT = Path(WT)
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = CommandResult(
    1, '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n', ""
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


BLOB = "100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad"
STATUS = ("-C", WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
HIDDEN = ("-C", WT, "--no-replace-objects", "ls-files", "-v", "-z")
LISTING = (
    "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
    "--exclude-per-directory=.gitignore", "--",
)
IGNORED = (
    "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
    "--exclude-per-directory=.gitignore", "--",
)
TREE = ("-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--")
ONLY_PROFILE = {"unlit.toml": f"file {sha(PROFILE)} | {BLOB}"}
FINGERPRINT = {"pyproject.toml": f"file {sha(b'project')} | uncommitted", "unlit.toml": f"file {sha(PROFILE)} | {BLOB}"}
NOT_COMMITTED = "the worktree holds work no commit holds, so the check would not judge what the branch holds: "
GIT_FAILED = GitError("fatal: not a git repository", argv=list(STATUS), exit_code=128)
CLEAN_REPORT = {"clean": True, "count": 0, "findings": [], "detail": "", "protected": ONLY_PROFILE}
NO_DOCUMENT = (
    'lint printed no findings document (one JSON object with a "findings" list): the output is not JSON: Expecting value:'
    " line 1 column 1 (char 0) (argv=['lint'])"
)

ROWS = [
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)), WorktreeChecked(CLEAN_REPORT),
                 [(["lint"], WT, None)], {}, id="a clean check is checked and clean"),
    pytest.param([(["lint"], ONE_FINDING)], CheckWorktree(ROOT, ("lint",), protected=("pyproject.toml",)),
                 WorktreeChecked({
                     "clean": False,
                     "count": 1,
                     "findings": [{"command": "lint", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401",
                                   "fix": None, "hint": None}],
                     "detail": "1 finding(s) from the check:\n- a.py:3: unused import [F401]",
                     "protected": FINGERPRINT,
                 }),
                 [(["lint"], WT, None)], {}, id="findings are checked, not unrunnable, and name no findings file"),
    pytest.param([(["lint-a"], NONE_FOUND), (["lint-b"], NONE_FOUND)], CheckWorktree(ROOT, ("lint-a", "lint-b")),
                 WorktreeChecked(CLEAN_REPORT), [(["lint-a"], WT, None), (["lint-b"], WT, None)], {}, id="two commands run in order"),
    pytest.param([(["nope"], FileNotFoundError(2, "No such file or directory", "nope")), (["lint"], NONE_FOUND)],
                 CheckWorktree(ROOT, ("nope", "lint")),
                 CheckUnrunnable("could not run nope: [Errno 2] No such file or directory: 'nope' (argv=['nope'])"),
                 [(["nope"], WT, None)], {}, id="a checker that cannot start is unrunnable naming it"),
    pytest.param([(["lint"], CommandResult(2, '{"findings": []}\n', ""))], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable("lint exited 2 but reported no finding (argv=['lint'])"),
                 [(["lint"], WT, None)], {}, id="a checker that fails with no finding is unrunnable"),
    pytest.param([(["lint"], CommandResult(0, "not json\n", ""))], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(NO_DOCUMENT), [(["lint"], WT, None)],
                 {}, id="a checker that prints no findings document is unrunnable, not clean"),
    pytest.param([], CheckWorktree(Path("/case/missing"), ("lint",)),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('/case/missing')"),
                 [], {}, id="a worktree that does not exist is refused"),
    pytest.param([], CheckWorktree(Path("wt"), ("lint",)),
                 StepRefused("check.run needs an existing absolute worktree directory, got PosixPath('wt')"),
                 [], {}, id="a relative worktree is refused"),
    pytest.param([], CheckWorktree(ROOT, ()),
                 StepRefused("check.run needs at least one checker command, got ()"),
                 [], {}, id="a checker with no command is refused"),
    pytest.param([], CheckWorktree(ROOT, ("  ",)),
                 StepRefused("check.run needs at least one checker command, got ('  ',)"),
                 [], {}, id="a checker of blank commands is refused"),
    pytest.param([], CheckWorktree(ROOT, ("lint",), protected=("../x",)),
                 StepRefused("a protected path must be a relative path inside the repository, got '../x'"),
                 [], {}, id="a protected path outside the repository is refused"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(NOT_COMMITTED + "?? checked-ok; M a.py (staged)"), [],
                 {STATUS: "?? checked-ok\nM  a.py\n"}, id="uncommitted work is unrunnable before any checker runs"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)),
                 CheckUnrunnable(
                     "git status cannot see unlit.toml (skip-worktree), so the branch may not hold what the tree does"
                 ), [], {HIDDEN: "H a.py\0S unlit.toml\0"},
                 id="a file the index hides from git status is unrunnable before any checker runs"),
    pytest.param([(["lint"], NONE_FOUND)], CheckWorktree(ROOT, ("lint",)), CheckUnrunnable(str(GIT_FAILED)), [],
                 {STATUS: GIT_FAILED}, id="a git failure is unrunnable"),
]


def a_git(changes: dict) -> FakeGitPort:
    """A clean worktree whose `HEAD` holds `unlit.toml` and which lists `pyproject.toml` as not ignored, `changes`
    answered over it by argv."""
    return FakeGitPort({
        STATUS: "",
        HIDDEN: "H unlit.toml\0",
        (*LISTING, "unlit.toml", ".gitignore"): "unlit.toml\0",
        (*LISTING, "unlit.toml", "pyproject.toml", ".gitignore"): "unlit.toml\0pyproject.toml\0",
        (*IGNORED, "unlit.toml", ".gitignore"): "",
        (*IGNORED, "unlit.toml", "pyproject.toml", ".gitignore"): "",
        (*TREE, "unlit.toml", ".gitignore"): f"100644 blob {BLOB.split()[1]}\tunlit.toml\0",
        (*TREE, "unlit.toml", "pyproject.toml", ".gitignore"): f"100644 blob {BLOB.split()[1]}\tunlit.toml\0",
        **changes,
    })


def a_tree() -> FakeFiles:
    return FakeFiles(files={ROOT / "unlit.toml": PROFILE, ROOT / "pyproject.toml": b"project"}, folders=[ROOT])


@pytest.mark.parametrize("given, when, then, ran, git", ROWS)
def test_check_worktree(given, when, then, ran, git):
    runner = FakeCommandRunner(given, directories=[WT])

    result = walk_parts(runner=runner, files=a_tree(), git=a_git(git)).controller.check_worktree(when)

    assert (result, runner.calls) == (then, ran)


def test_an_unexpected_error_propagates():
    runner = FakeCommandRunner([(["lint"], RuntimeError("boom"))], directories=[WT])

    with pytest.raises(RuntimeError, match="boom"):
        walk_parts(runner=runner, files=a_tree(), git=a_git({})).controller.check_worktree(CheckWorktree(ROOT, ("lint",)))
