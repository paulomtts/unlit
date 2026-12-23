import threading
from collections.abc import Callable, Sequence
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX, fake_edges, wired_app
from tests.fakes.fake_git import FakeGitPort
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.services.worktree_answers import (
    ANCESTOR,
    BASE,
    BEHIND,
    BRANCH,
    LIST,
    LOCK,
    NEW,
    NO_ORIGIN,
    NOT_ANCESTOR,
    OTHER,
    PROBE,
    REFS,
    REPO,
    STALE_PROBES,
    UNLOCK,
    WT,
    Watched,
    add,
    journal,
    merge,
    porcelain,
    refs,
    rev_list,
    status,
)
from tests.modules.workflow.application.wired import Wired, lock_path, no_wait_lock, wired
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, RepositoryLockTimeoutError

BUSY = RepositoryLockTimeoutError(f"timed out after 0s waiting for the git lock {lock_path(REPO)}", repo=REPO)

KEYS = ["branch", "worktree", "branch_existed", "worktree_existed", "created", "commit_count"]
ARGS = {"branch": BRANCH, "base": BASE, "worktree": WT, "repo_dir": REPO}
ONLY_REPO = porcelain((REPO, BASE))
LIVE_HERE = porcelain((REPO, BASE), (WT, BRANCH))
STALE_OTHER_BRANCH = porcelain((REPO, BASE), (WT, "m1/other"), (OTHER, BRANCH))
FRESH_ADD = add(WT, "-b", BRANCH, BASE)
FRESH = [REFS, LIST, PROBE, LOCK, LIST, FRESH_ADD, UNLOCK, rev_list()]
EXISTING = [REFS, LIST, PROBE, rev_list()]
ORIGIN_ADD = add(WT, "-b", BRANCH, "origin/main")
ORIGIN_FRESH = [REFS, LIST, PROBE, LOCK, LIST, ORIGIN_ADD, UNLOCK, rev_list("origin/main")]
STALE_MERGED = [*STALE_PROBES, LOCK, LIST, status(), merge(), UNLOCK]
FRESH_ANSWERS = {REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: "", rev_list(): "0\n"}
LIVE_ANSWERS = {REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, rev_list(): "0\n"}
BEHIND_FRESH = {REFS: refs(BASE), LIST: ONLY_REPO, PROBE: f"{NEW}\n", ORIGIN_ADD: "", rev_list("origin/main"): "0\n", **BEHIND,
                status(): "", merge(): ""}
BEHIND_LIVE = {REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: f"{NEW}\n", rev_list("origin/main"): "0\n", **BEHIND,
               status(): "", merge(): ""}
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
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a fresh branch and no worktree are created from the local base"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, FRESH_ADD: "", rev_list(): "0\n",
                               PROBE: GitError("fatal: bad revision", argv=list(PROBE), exit_code=128)},
                      folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a failing origin probe leaves the base local and is no error"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: "1111\n", ORIGIN_ADD: "", rev_list("origin/main"): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(), ORIGIN_FRESH, id="an origin base that resolves is cut from and counted against"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, BRANCH): "",
                               rev_list(): "1\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True, commit_count=1),
                 [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK, rev_list()], id="an existing branch is checked out with no -b"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: ONLY_REPO, PROBE: NO_ORIGIN, add(WT, "-b", "m1/task-", BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {"branch": "m1/task-"}, result(branch="m1/task-"),
                 [REFS, LIST, PROBE, LOCK, LIST, add(WT, "-b", "m1/task-", BASE), UNLOCK, rev_list()],
                 id="a branch sharing only a prefix with an existing one is cut new"),
    pytest.param(dict(answers=LIVE_ANSWERS, folders=[Path(REPO), Path(WT)]),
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
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK, rev_list()],
                 id="a registered worktree whose folder is gone is re-added with -f, its branch checked out"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, "-b", BRANCH, BASE): "",
                               rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(),
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, "-b", BRANCH, BASE), UNLOCK, rev_list()],
                 id="a registered worktree whose folder and branch are gone is re-cut with -f"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a cleanly removed worktree and branch take the plain add"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add(WT, BRANCH): MISSING_BUT_REGISTERED},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, MISSING_BUT_REGISTERED, [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK],
                 id="a stale path is not forced while its branch is live at another path"),
    pytest.param(dict(answers={REFS: refs(BASE, "m1/other", BRANCH), LIST: STALE_OTHER_BRANCH, PROBE: NO_ORIGIN,
                               add("-f", WT, BRANCH): "", rev_list(): "0\n"},
                      folders=[Path(REPO)]),
                 {}, result(branch_existed=True),
                 [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK, rev_list()],
                 id="a stale path is forced when the other path holding its branch is gone too"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: [ONLY_REPO, LIVE_HERE], PROBE: NO_ORIGIN, rev_list(): "0\n"},
                      folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False),
                 [REFS, LIST, PROBE, LOCK, LIST, UNLOCK, rev_list()],
                 id="a worktree another process created before the re-check is not added"),
    pytest.param(dict(answers={REFS: refs(BASE), LIST: ONLY_REPO, PROBE: NO_ORIGIN, FRESH_ADD: ALREADY_EXISTS},
                      folders=[Path(REPO), Path(WT)]),
                 {}, ALREADY_EXISTS, [REFS, LIST, PROBE, LOCK, LIST, FRESH_ADD, UNLOCK],
                 id="a folder that is not a registered worktree surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: porcelain((REPO, BASE), (OTHER, BRANCH)), PROBE: NO_ORIGIN,
                               add(WT, BRANCH): USED_ELSEWHERE},
                      folders=[Path(REPO), Path(OTHER)]),
                 {}, USED_ELSEWHERE, [REFS, LIST, PROBE, LOCK, LIST, add(WT, BRANCH), UNLOCK],
                 id="a branch live at another path surfaces gits failure"),
    pytest.param(dict(answers={REFS: refs(BASE, BRANCH), LIST: LIVE_HERE, PROBE: NO_ORIGIN, add("-f", WT, BRANCH): OCCUPIED},
                      folders=[Path(REPO)]),
                 {}, OCCUPIED, [REFS, LIST, PROBE, LOCK, LIST, add("-f", WT, BRANCH), UNLOCK],
                 id="a stale path now holding a file surfaces gits failure from add -f"),
    pytest.param(dict(answers={REFS: NOT_A_REPOSITORY}, folders=[]),
                 {}, NOT_A_REPOSITORY, [REFS], id="a repo dir that is not a repository stops at the first command"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): "\n"}, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="an empty commit count is zero"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): "not a number"}, folders=[Path(REPO)]),
                 {}, result(), FRESH, id="a commit count that is not a number is zero"),
    pytest.param(dict(answers={**LIVE_ANSWERS, rev_list(): "2\n"}, folders=[Path(REPO), Path(WT)]),
                 {}, result(branch_existed=True, worktree_existed=True, created=False, commit_count=2), EXISTING,
                 id="the commits on top of the base are counted"),
    pytest.param(dict(answers={**FRESH_ANSWERS, rev_list(): BAD_REVISION}, folders=[Path(REPO)]),
                 {}, BAD_REVISION, FRESH, id="a failing commit count propagates"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {"worktree": Path(WT), "repo_dir": Path(REPO)}, result(), FRESH, id="paths given as path objects are used as text"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)]),
                 {"worktree": f"  {WT}  ", "repo_dir": f"{REPO} "}, result(), FRESH, id="padded paths are stripped"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)]),
                 {"fast_forward": True}, result(base_fast_forwarded=True),
                 [REFS, LIST, *STALE_MERGED, *ORIGIN_FRESH[2:]], id="a stale base is fast-forwarded and reported"),
    pytest.param(dict(answers={**BEHIND_FRESH, ANCESTOR: NOT_ANCESTOR}, folders=[Path(REPO)]),
                 {"fast_forward": True}, result(), [REFS, LIST, *STALE_PROBES, *ORIGIN_FRESH[2:]],
                 id="a base that does not move is not reported"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)]),
                 {}, result(), ORIGIN_FRESH, id="without fast forward no stale base command runs"),
    pytest.param(dict(answers=BEHIND_LIVE, folders=[Path(REPO), Path(WT)]),
                 {"fast_forward": True}, result(branch_existed=True, worktree_existed=True, created=False, base_fast_forwarded=True),
                 [REFS, LIST, *STALE_MERGED, PROBE, rev_list("origin/main")], id="an existing worktree still fast-forwards its base"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)], busy={REPO}),
                 {}, BUSY, [REFS, LIST, PROBE], id="a busy lock stops the add"),
    pytest.param(dict(answers=LIVE_ANSWERS, folders=[Path(REPO), Path(WT)], busy={REPO}),
                 {}, result(branch_existed=True, worktree_existed=True, created=False), EXISTING,
                 id="an existing worktree takes no lock"),
    pytest.param(dict(answers=FRESH_ANSWERS, folders=[Path(REPO)], busy={SANDBOX / "other-repo"}),
                 {}, result(), FRESH, id="another repositorys lock never blocks this one"),
    pytest.param(dict(answers=BEHIND_FRESH, folders=[Path(REPO)], busy={REPO}),
                 {"fast_forward": True}, BUSY, [REFS, LIST, *STALE_PROBES], id="a busy lock stops the stale base"),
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


def service(w: Wired, git: GitPort) -> WorktreeService:
    lock = no_wait_lock(w)
    return WorktreeService(git, w.app.ports.workflow.files, lock, StaleBaseService(git, lock))


def ensured(given: dict[str, object], when: dict[str, object]) -> tuple[object, FakeGitPort, list[list[str]]]:
    busy = list(given.get("busy", ()))
    w = wired(git=given["answers"], folders=given["folders"], busy=busy)
    git = w.fakes.git
    watched = Watched(git, REPO, busy=REPO in busy)
    try:
        outcome: object = service(w, watched).ensure(**{**ARGS, **when})
    except (ValueError, GitError, RepositoryLockTimeoutError) as error:
        outcome = error
    return outcome, git, journal(git, watched)


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_ensure(given, when, then, calls):
    outcome, _, journaled = ensured(given, when)

    assert journaled == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, RepositoryLockTimeoutError):
        assert (type(outcome), str(outcome), getattr(outcome, "repo", None)) == (RepositoryLockTimeoutError, str(then), then.repo)
    elif isinstance(then, ValueError):
        assert (type(outcome), str(outcome)) == (ValueError, str(then))
    else:
        assert outcome == then
        assert list(outcome) == [*KEYS, *(["base_fast_forwarded"] if "base_fast_forwarded" in then else [])]


@pytest.mark.parametrize("given, when, then, calls", ROWS)
def test_no_forbidden_git_operation_runs_on_any_path(given, when, then, calls):
    _, git, _ = ensured(given, when)

    for argv in git.calls:
        assert not set(argv) & set(FORBIDDEN), argv
        assert not ("checkout" in argv and "-f" in argv), argv
        assert not ("worktree" in argv and "remove" in argv), argv
        assert not ("update-ref" in argv and "-d" in argv), argv


@pytest.mark.parametrize("listing, worktree, folders, registered", [
    pytest.param(LIVE_HERE, WT, [Path(REPO), Path(WT)], True, id="listed as given"),
    pytest.param(LIVE_HERE, f"{WT}/", [Path(REPO), Path(WT)], True, id="listed with a trailing slash"),
    pytest.param(LIVE_HERE, f"{WT}/./", [Path(REPO), Path(WT)], True, id="listed spelled with a dot segment"),
    pytest.param(ONLY_REPO, WT, [Path(REPO), Path(WT)], False, id="not listed"),
    pytest.param(LIVE_HERE, WT, [Path(REPO)], True, id="listed but its folder is gone"),
])
def test_is_registered(listing, worktree, folders, registered):
    w = wired(git={LIST: listing}, folders=folders)

    assert service(w, w.fakes.git).is_registered(REPO, worktree) is registered
    assert w.fakes.git.calls == [list(LIST)]


def test_is_registered_propagates_a_failing_worktree_list():
    failure = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(LIST), exit_code=128)
    w = wired(git={LIST: failure})

    with pytest.raises(GitError) as raised:
        service(w, w.fakes.git).is_registered(REPO, WT)

    assert raised.value is failure
    assert w.fakes.git.calls == [list(LIST)]


class Pausing:
    """The real git edge `git`, which runs `during` once, in another thread and to its end, before its first
    `worktree add`, and keeps what `during` returned or raised in `seen`."""

    def __init__(self, git: GitPort, during: Callable[[], object]) -> None:
        self._git = git
        self._during = during
        self.seen: list[object] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        if not self.seen and "worktree" in argv and "add" in argv:
            worker = threading.Thread(target=lambda: self.seen.append(self._caught()))
            worker.start()
            worker.join()
        return self._git.run(argv, timeout=timeout)

    def _caught(self) -> object:
        try:
            return self._during()
        except RepositoryLockTimeoutError as error:
            return error


def a_story_run() -> Wired:
    """A program of its own over the real git, as the process of one story run builds it."""
    fakes = fake_edges(real_git=True)
    app = wired_app(fakes)
    return Wired(app.workflow, app, fakes, ScriptedAgent())


def story_args(story: str) -> dict[str, str]:
    return {"branch": f"m3/task-{story}", "base": BASE, "worktree": f"{REPO}/.claude/worktrees/m3/task-{story}", "repo_dir": REPO}


def test_two_story_runs_on_one_repository_add_their_worktrees_one_at_a_time_under_its_git_lock():
    first, second = a_story_run(), a_story_run()
    git = first.fakes.git
    Path(REPO).mkdir(parents=True, exist_ok=True)
    git.run(["-C", REPO, "init", "-q", "-b", BASE])
    git.run(["-C", REPO, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "root"])
    second_run = service(second, second.fakes.git)
    pausing = Pausing(git, lambda: second_run.ensure(**story_args("b1")))

    added = service(first, pausing).ensure(**story_args("a1"))
    retried = second_run.ensure(**story_args("b1"))

    listed = git.run(["-C", REPO, "worktree", "list", "--porcelain"])
    assert (
        [(type(each), str(each)) for each in pausing.seen], added["created"], retried["created"],
        [story_args(story)["worktree"] in listed for story in ("a1", "b1")],
    ) == ([(RepositoryLockTimeoutError, str(BUSY))], True, True, [True, True])
