from pathlib import Path

import pytest

from tests.fakes.fake_files import FakeFiles
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.worktree_answers import (
    BASE,
    BRANCH,
    LIST,
    NO_ORIGIN,
    OTHER,
    PROBE,
    REFS,
    REPO,
    WT,
    add,
    porcelain,
    refs,
    rev_list,
)
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError

KEYS = ["branch", "worktree", "branch_existed", "worktree_existed", "created", "commit_count"]
ARGS = {"branch": BRANCH, "base": BASE, "worktree": WT, "repo_dir": REPO}
ONLY_REPO = porcelain((REPO, BASE))
LIVE_HERE = porcelain((REPO, BASE), (WT, BRANCH))
STALE_OTHER_BRANCH = porcelain((REPO, BASE), (WT, "m1/other"), (OTHER, BRANCH))
FRESH_ADD = add(WT, "-b", BRANCH, BASE)
FRESH = [REFS, LIST, PROBE, LIST, FRESH_ADD, rev_list()]
EXISTING = [REFS, LIST, PROBE, rev_list()]
ALREADY_EXISTS = GitError(f"fatal: '{WT}' already exists", argv=list(FRESH_ADD), exit_code=128)
USED_ELSEWHERE = GitError(f"fatal: '{BRANCH}' is already used by worktree at '{OTHER}'", argv=list(add(WT, BRANCH)), exit_code=128)
MISSING_BUT_REGISTERED = GitError(
    f"fatal: '{WT}' is a missing but already registered worktree;\nuse 'add -f' to override, or 'prune' or 'remove' to clear",
    argv=list(add(WT, BRANCH)), exit_code=128,
)
OCCUPIED = GitError(f"fatal: '{WT}' already exists", argv=list(add("-f", WT, BRANCH)), exit_code=128)
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(REFS), exit_code=128)
BAD_REVISION = GitError("fatal: bad revision 'main..HEAD'", argv=list(rev_list()), exit_code=128)
NOTHING = {"answers": {}, "folders": []}
FORBIDDEN = ("reset", "clean", "commit", "push", "prune")


def result(**changes: object) -> dict[str, object]:
    return {"branch": BRANCH, "worktree": WT, "branch_existed": False, "worktree_existed": False, "created": True,
            "commit_count": 0, **changes}


ROWS = [
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a fresh branch and no worktree are created from the local base"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, FRESH_ADD: "", rev_list(): "0\n",
                               PROBE: GitError("fatal: bad revision", argv=list(PROBE), exit_code=128)},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a failing origin probe leaves the base local and is no error"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: "1111\n",
                               add(WT, "-b", BRANCH, "origin/main"): "", rev_list("origin/main"): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(),
                 [REFS, LIST, PROBE, LIST, add(WT, "-b", BRANCH, "origin/main"), rev_list("origin/main")],
                 id="an origin base that resolves is cut from and counted against"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, BRANCH): "",
                               rev_list(): "1\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True, commit_count=1),
                 [REFS, LIST, PROBE, LIST, add(WT, BRANCH), rev_list()], id="an existing branch is checked out with no -b"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, "-b", "m1/task-", BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {"branch": "m1/task-"}, result(branch="m1/task-"),
                 [REFS, LIST, PROBE, LIST, add(WT, "-b", "m1/task-", BASE), rev_list()],
                 id="a branch sharing only a prefix with an existing one is cut new"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, rev_list(): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False), EXISTING,
                 id="a live registered worktree is neither re-checked nor added"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN,
                               rev_list(worktree=f"{WT}/./"): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {"worktree": f"{WT}/./"},
                 result(worktree=f"{WT}/./", branch_existed=True, worktree_existed=True, created=False),
                 [REFS, LIST, PROBE, rev_list(worktree=f"{WT}/./")], id="another spelling of a live worktree counts as existing"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/task-8"), LIST: porcelain((REPO, BASE), (OTHER, "m1/task-8")), PROBE: NO_ORIGIN,
                               FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, result(), FRESH, id="a sibling worktree at another path does not count as this one"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, BRANCH): "",
                               rev_list(): "1\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True, commit_count=1),
                 [REFS, LIST, PROBE, LIST, add("-f", WT, BRANCH), rev_list()],
                 id="a registered worktree whose folder is gone is re-added with -f, its branch checked out"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, "-b", BRANCH, BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(),
                 [REFS, LIST, PROBE, LIST, add("-f", WT, "-b", BRANCH, BASE), rev_list()],
                 id="a registered worktree whose folder and branch are gone is re-cut with -f"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a cleanly removed worktree and branch take the plain add"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add(WT, BRANCH): MISSING_BUT_REGISTERED},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, MISSING_BUT_REGISTERED, [REFS, LIST, PROBE, LIST, add(WT, BRANCH)],
                 id="a stale path is not forced while its branch is live at another path"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add("-f", WT, BRANCH): "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True),
                 [REFS, LIST, PROBE, LIST, add("-f", WT, BRANCH), rev_list()],
                 id="a stale path is forced when the other path holding its branch is gone too"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: [ONLY_REPO, LIVE_HERE], PROBE: NO_ORIGIN, rev_list(): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False),
                 [REFS, LIST, PROBE, LIST, rev_list()],
                 id="a worktree another process created before the re-check is not added"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: ALREADY_EXISTS},
                      folders=[Path(REPO), Path(WT)]),
                 {}, ALREADY_EXISTS, [REFS, LIST, PROBE, LIST, FRESH_ADD],
                 id="a folder that is not a registered worktree surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE), (OTHER, BRANCH)), PROBE: NO_ORIGIN,
                               add(WT, BRANCH): USED_ELSEWHERE},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, USED_ELSEWHERE, [REFS, LIST, PROBE, LIST, add(WT, BRANCH)],
                 id="a branch live at another path surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, BRANCH): OCCUPIED},
                      folders=[Path(REPO)]),
                 {}, OCCUPIED, [REFS, LIST, PROBE, LIST, add("-f", WT, BRANCH)],
                 id="a stale path now holding a file surfaces gits failure from add -f"),
    pytest.param(dict(answers={REFS: NOT_A_REPOSITORY}, folders=[]),
                 {}, NOT_A_REPOSITORY, [REFS], id="a repo dir that is not a repository stops at the first command"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "\n"},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="an empty commit count is zero"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "not a number"},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a commit count that is not a number is zero"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, rev_list(): "2\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False, commit_count=2), EXISTING,
                 id="the commits on top of the base are counted"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): BAD_REVISION},
                      folders=[Path(REPO)]),
                 {}, BAD_REVISION, FRESH, id="a failing commit count propagates"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {"worktree": Path(WT), "repo_dir": Path(REPO)}, result(), FRESH, id="paths given as path objects are used as text"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {"worktree": f"  {WT}  ", "repo_dir": f"{REPO} "}, result(), FRESH, id="padded paths are stripped"),
    pytest.param(NOTHING, {"branch": ""},
                 ValueError("worktree.ensure needs a non-empty branch name, got ''"), [], id="empty-branch"),
    pytest.param(NOTHING, {"branch": "   "},
                 ValueError("worktree.ensure needs a non-empty branch name, got '   '"), [], id="blank-branch"),
    pytest.param(NOTHING, {"base": ""},
                 ValueError("worktree.ensure needs a non-empty base name, got ''"), [], id="empty-base"),
    pytest.param(NOTHING, {"base": "   "},
                 ValueError("worktree.ensure needs a non-empty base name, got '   '"), [], id="blank-base"),
    pytest.param(NOTHING, {"worktree": "relative/wt"},
                 ValueError("worktree.ensure needs an absolute path for worktree, got 'relative/wt'"), [], id="relative-worktree"),
    pytest.param(NOTHING, {"worktree": ""},
                 ValueError("worktree.ensure needs an absolute path for worktree, got ''"), [], id="empty-worktree"),
    pytest.param(NOTHING, {"repo_dir": "relative/repo"},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got 'relative/repo'"), [], id="relative-repo-dir"),
    pytest.param(NOTHING, {"repo_dir": ""},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got ''"), [], id="empty-repo-dir"),
    pytest.param(NOTHING, {"branch": None},
                 ValueError("worktree.ensure needs a non-empty branch name, got None"), [], id="none-branch"),
    pytest.param(NOTHING, {"base": None},
                 ValueError("worktree.ensure needs a non-empty base name, got None"), [], id="none-base"),
    pytest.param(NOTHING, {"worktree": None},
                 ValueError("worktree.ensure needs an absolute path for worktree, got None"), [], id="none-worktree"),
    pytest.param(NOTHING, {"repo_dir": 42},
                 ValueError("worktree.ensure needs an absolute path for repo_dir, got 42"), [], id="non-path-repo-dir"),
]


def ensured(given: dict[str, object], when: dict[str, object]) -> tuple[object, FakeGitPort, FakeFiles]:
    git = FakeGitPort(given["answers"])
    files = FakeFiles(folders=given["folders"])
    try:
        outcome: object = WorktreeService(git, files).ensure(**{**ARGS, **when})
    except (ValueError, GitError) as error:
        outcome = error
    return outcome, git, files


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_ensure(given, when, then, calls):
    outcome, git, files = ensured(given, when)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, ValueError):
        assert (type(outcome), str(outcome), files.asked) == (ValueError, str(then), [])
    else:
        assert outcome == then
        assert list(outcome) == KEYS


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_no_forbidden_git_operation_runs_on_any_path(given, when, then, calls):
    _, git, _ = ensured(given, when)

    for argv in git.calls:
        assert not set(argv) & set(FORBIDDEN), argv
        assert not ("checkout" in argv and "-f" in argv), argv
        assert not ("worktree" in argv and "remove" in argv), argv
