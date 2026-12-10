from pathlib import Path

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services import integrate_answers as integrate
from tests.modules.workflow.application.services.integrate_answers import (
    BASE,
    CONFLICT_MESSAGE,
    INTEGRATION,
    MERGE_HEAD_SHA,
    MERGED,
    TIP,
    TIP_B,
    TIP_SHA,
    absent,
)
from tests.modules.workflow.application.services.worktree_answers import REPO, WT, Watched, journal, porcelain, refs
from tests.modules.workflow.application.wired import no_wait_lock, wired
from unlit.modules.workflow.application.services.integrate_service import IntegrateService
from unlit.modules.workflow.application.services.stale_base_service import StaleBaseService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.domain.errors import GitError, MergeInProgressError


def listing() -> tuple[str, ...]:
    return integrate.listing(REPO)


def refs_argv() -> tuple[str, ...]:
    return integrate.refs_argv(REPO)


def origin_probe() -> tuple[str, ...]:
    return integrate.origin_probe(REPO)


def add(repo: str, *rest: str) -> tuple[str, ...]:
    return integrate.add(repo, *rest)


def counted(base: str = BASE) -> tuple[str, ...]:
    return integrate.counted(WT, base)


def merge_head(worktree: str = WT) -> tuple[str, ...]:
    return integrate.merge_head(worktree)


def ancestry(tip: str = TIP) -> tuple[str, ...]:
    return integrate.ancestry(tip, WT)


def merge(tip: str = TIP) -> tuple[str, ...]:
    return integrate.merge(tip, WT)


def unmerged() -> tuple[str, ...]:
    return integrate.unmerged(WT)


def lock() -> tuple[str, ...]:
    return integrate.lock(REPO)


def unlock() -> tuple[str, ...]:
    return integrate.unlock(REPO)


def unregistered(branch_existed: bool = False) -> dict[tuple[str, ...], object]:
    return integrate.unregistered(REPO, WT, branch_existed)


def registered() -> dict[tuple[str, ...], object]:
    return integrate.registered(REPO, WT)


def fresh_calls(branch_existed: bool = False) -> list[tuple[str, ...]]:
    return integrate.fresh_calls(REPO, WT, branch_existed)


def live_calls() -> list[tuple[str, ...]]:
    return integrate.live_calls(REPO, WT)


ARGS = {"repo_dir": REPO, "worktree": WT, "integration_branch": INTEGRATION, "base_branch": BASE, "tip": TIP}
FORBIDDEN = ("reset", "clean", "commit", "push", "prune", "--abort", "update-ref", "branch")
WRITES = ("merge", "update-ref", "push", "reset", "commit", "branch", "checkout")
LIVE = [Path(REPO), Path(WT)]
GONE = [Path(REPO)]
NOT_A_REPOSITORY = GitError("fatal: not a git repository (or any of the parent directories): .git", argv=list(listing()), exit_code=128)
PROBE_BROKE = GitError("fatal: unable to read MERGE_HEAD", argv=list(merge_head()), exit_code=128)
BAD_TIP = GitError("fatal: Not a valid object name m5/no-such-story", argv=list(ancestry("m5/no-such-story")), exit_code=128)
CONFLICT = GitError(CONFLICT_MESSAGE, argv=list(merge(TIP_B)), exit_code=1)
TWO_CONFLICTS = GitError(
    "Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\nAuto-merging b.js\nCONFLICT (content): Merge conflict in "
    "b.js\nAutomatic merge failed; fix conflicts and then commit the result.", argv=list(merge(TIP_B)), exit_code=1,
)
LOCAL_EDITS = GitError(
    "error: Your local changes to the following files would be overwritten by merge:\n\tb.js\nPlease commit your changes or "
    "stash them before you merge.\nAborting", argv=list(merge("m5/story-c")), exit_code=2,
)
ORIGIN_ADD = add(REPO, WT, "-b", INTEGRATION, "origin/main")
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(merge_head()), exit_code=None)


def result(**changes: object) -> dict[str, object]:
    return {"created": True, "conflict": False, "files": [], "merged": TIP, "already_merged": False, "detail": "", **changes}


def conflicted(files: list[str]) -> dict[str, object]:
    return result(created=False, conflict=True, files=files, merged=None, detail="Auto-merging a.js")


def a_fresh_merge(tip: str = TIP) -> dict[tuple[str, ...], object]:
    return {**unregistered(), ancestry(tip): absent(ancestry(tip)), merge(tip): MERGED}


def a_live_merge(tip: str = TIP, answer: object = MERGED) -> dict[tuple[str, ...], object]:
    return {**registered(), ancestry(tip): absent(ancestry(tip)), merge(tip): answer}


ROWS = [
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a fresh worktree is cut from the local base when there is no origin"),
    pytest.param({**a_fresh_merge(), origin_probe(): f"{'6' * 40}\n", ORIGIN_ADD: "", counted(base="origin/main"): "0\n"}, GONE, {},
                 result(),
                 [listing(), refs_argv(), listing(), origin_probe(), lock(), listing(), ORIGIN_ADD, unlock(),
                  counted(base="origin/main"), ancestry(), merge()],
                 id="a fresh worktree is cut from origin base when origin resolves"),
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a clean merge reports what was merged"),
    pytest.param(a_live_merge(TIP_B), LIVE, {"tip": TIP_B}, result(created=False, merged=TIP_B),
                 [*live_calls(), ancestry(TIP_B), merge(TIP_B)],
                 id="an existing worktree is reused after a MERGE_HEAD probe answering none"),
    pytest.param({**unregistered(branch_existed=True), ancestry(TIP_B): absent(ancestry(TIP_B)), merge(TIP_B): MERGED}, GONE,
                 {"tip": TIP_B}, result(merged=TIP_B), [*fresh_calls(branch_existed=True), ancestry(TIP_B), merge(TIP_B)],
                 id="a removed worktree is re-added on the existing branch without -b"),
    pytest.param(a_fresh_merge(TIP_SHA), GONE, {"tip": TIP_SHA}, result(merged=TIP_SHA),
                 [*fresh_calls(), ancestry(TIP_SHA), merge(TIP_SHA)],
                 id="a tip given as a sha is merged and reported as given"),
    pytest.param({**registered(), ancestry(): ""}, LIVE, {}, result(created=False, already_merged=True), [*live_calls(), ancestry()],
                 id="an already merged tip returns the no-op and never runs merge"),
    pytest.param(a_live_merge(answer="Already up to date.\n"), LIVE, {}, result(created=False, already_merged=True),
                 [*live_calls(), ancestry(), merge()], id="git saying already up to date is also the no-op"),
    pytest.param(a_live_merge(answer="Already up-to-date.\n"), LIVE, {}, result(created=False, already_merged=True),
                 [*live_calls(), ancestry(), merge()], id="git saying already up-to-date is also the no-op"),
    pytest.param({**a_live_merge(TIP_B, CONFLICT), unmerged(): "a.js\n"}, LIVE, {"tip": TIP_B}, conflicted(["a.js"]),
                 [*live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged()],
                 id="a conflict is reported with its files and first line and left in progress"),
    pytest.param({**a_live_merge(TIP_B, TWO_CONFLICTS), unmerged(): "a.js\nb.js\n"}, LIVE, {"tip": TIP_B},
                 conflicted(["a.js", "b.js"]), [*live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged()],
                 id="a conflict across several files lists them all in git's order"),
    pytest.param({**unregistered(), ancestry("m5/no-such-story"): BAD_TIP}, GONE, {"tip": "m5/no-such-story"}, BAD_TIP,
                 [*fresh_calls(), ancestry("m5/no-such-story")], id="a bad tip ref raises the ancestry probe's error"),
    pytest.param({**a_live_merge("m5/story-c", LOCAL_EDITS), unmerged(): ""}, LIVE, {"tip": "m5/story-c"}, LOCAL_EDITS,
                 [*live_calls(), ancestry("m5/story-c"), merge("m5/story-c"), unmerged()],
                 id="a merge refused with no unmerged file raises the merge's error"),
    pytest.param({**registered(), merge_head(): f"{MERGE_HEAD_SHA}\n"}, LIVE, {"tip": "m5/story-c"}, MergeInProgressError(WT),
                 [listing(), merge_head()], id="a merge in progress refuses before ensure runs"),
    pytest.param({listing(): porcelain((REPO, BASE), (WT, INTEGRATION)), merge_head(f"{WT}/./"): f"{MERGE_HEAD_SHA}\n"}, LIVE,
                 {"worktree": f"{WT}/./", "tip": TIP_B}, MergeInProgressError(f"{WT}/./"), [listing(), merge_head(f"{WT}/./")],
                 id="a differently spelled worktree path is still refused mid-merge"),
    pytest.param({**registered(), merge_head(): PROBE_BROKE}, LIVE, {"tip": TIP_B}, PROBE_BROKE, [listing(), merge_head()],
                 id="a MERGE_HEAD probe failing otherwise propagates"),
    pytest.param(a_fresh_merge(), GONE, {}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="a worktree not yet registered skips the MERGE_HEAD probe"),
    pytest.param({**registered(), ancestry(TIP_B): ""}, LIVE, {"tip": TIP_B}, result(created=False, merged=TIP_B, already_merged=True),
                 [*live_calls(), ancestry(TIP_B)], id="a conflict a human resolved and committed is the no-op on relaunch"),
    pytest.param({listing(): NOT_A_REPOSITORY}, GONE, {}, NOT_A_REPOSITORY, [listing()],
                 id="a failing worktree list propagates before anything else"),
    pytest.param(a_fresh_merge(), GONE, {"worktree": Path(WT), "repo_dir": Path(REPO)}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="paths given as path objects reach git as text"),
    pytest.param(a_fresh_merge(), GONE, {"worktree": f"  {WT} ", "repo_dir": f"{REPO}  "}, result(), [*fresh_calls(), ancestry(), merge()],
                 id="padded paths reach every git command stripped"),
    pytest.param({**registered(), ancestry(): absent(ancestry()), merge(): MERGED, add(REPO, "-f", WT, INTEGRATION): ""}, GONE, {},
                 result(created=True), [listing(), refs_argv(), listing(), origin_probe(), lock(), listing(),
                                        add(REPO, "-f", WT, INTEGRATION), unlock(), counted(), ancestry(), merge()],
                 id="a registered worktree whose folder is gone is re-added without probing it for a merge"),
    pytest.param({**registered(), merge_head(): NO_GIT}, LIVE, {}, NO_GIT, [listing(), merge_head()],
                 id="git that cannot start is never read as no merge in progress"),
]


def merged_tip(answers: dict[tuple[str, ...], object], folders: list[Path], when: dict[str, object],
               ) -> tuple[object, FakeGitPort, list[list[str]]]:
    """What `merge_tip` gives for `when` over a program wired with git's `answers` and the `folders` made, the
    program's git fake, and its calls with the real git lock's taking and letting go journaled among them."""
    w = wired(git=answers, folders=folders)
    git, lock_ = w.fakes.git, no_wait_lock(w)
    watched = Watched(git, REPO)
    service = IntegrateService(watched, WorktreeService(watched, w.app.ports.workflow.files, lock_, StaleBaseService(watched, lock_)))
    try:
        outcome: object = service.merge_tip(**{**ARGS, **when})
    except (ValueError, GitError, MergeInProgressError) as error:
        outcome = error
    return outcome, git, journal(git, watched)


def forbidden(argv: list[str]) -> bool:
    return bool(set(argv) & set(FORBIDDEN)) or ("checkout" in argv and "-f" in argv) or ("worktree" in argv and "remove" in argv)


def writes_the_base(argv: list[str]) -> bool:
    return len(argv) > 2 and argv[2] in WRITES and any(part == BASE or part.endswith(f"/{BASE}") for part in argv[3:])


@pytest.mark.parametrize("when, message", [
    pytest.param({"tip": ""}, "merge_tip needs a non-empty tip ref, got ''", id="empty tip"),
    pytest.param({"tip": "   "}, "merge_tip needs a non-empty tip ref, got '   '", id="blank tip"),
    pytest.param({"tip": None}, "merge_tip needs a non-empty tip ref, got None", id="none tip"),
    pytest.param({"integration_branch": ""}, "worktree.ensure needs a non-empty integration_branch name, got ''",
                 id="empty integration branch"),
    pytest.param({"integration_branch": None}, "worktree.ensure needs a non-empty integration_branch name, got None",
                 id="none integration branch"),
    pytest.param({"base_branch": "   "}, "worktree.ensure needs a non-empty base_branch name, got '   '", id="blank base branch"),
    pytest.param({"worktree": "relative/wt"}, "worktree.ensure needs an absolute path for worktree, got 'relative/wt'",
                 id="relative worktree"),
    pytest.param({"repo_dir": "relative/repo"}, "worktree.ensure needs an absolute path for repo_dir, got 'relative/repo'",
                 id="relative repo dir"),
])
def test_bad_arguments_raise_before_any_git_runs(when, message):
    outcome, git, _ = merged_tip({}, [], when)

    assert (type(outcome), str(outcome)) == (ValueError, message)
    assert git.calls == []


@pytest.mark.parametrize("answers, folders, when, then, calls", ROWS)
def test_merge_tip(answers, folders, when, then, calls):
    outcome, git, journaled = merged_tip(answers, folders, when)

    assert journaled == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, MergeInProgressError):
        assert (type(outcome), str(outcome), getattr(outcome, "worktree", None)) == (MergeInProgressError, str(then), then.worktree)
    else:
        assert outcome == then
        assert list(outcome) == ["created", "conflict", "files", "merged", "already_merged", "detail"]
    assert not [argv for argv in git.calls if forbidden(argv) or writes_the_base(argv)]


def test_a_merge_a_no_op_a_conflict_and_a_refusal_run_no_forbidden_verb():
    only_repo = porcelain((REPO, BASE))
    live_here = porcelain((REPO, BASE), (WT, INTEGRATION))
    w = wired(git={
        listing(): [only_repo, only_repo, only_repo, live_here, live_here, live_here, live_here, live_here],
        merge_head(): [absent(merge_head()), absent(merge_head()), f"{MERGE_HEAD_SHA}\n"],
        refs_argv(): [refs(BASE, TIP, TIP_B), refs(BASE, INTEGRATION, TIP, TIP_B), refs(BASE, INTEGRATION, TIP, TIP_B)],
        origin_probe(): absent(origin_probe()),
        add(REPO, WT, "-b", INTEGRATION, BASE): "",
        counted(): ["0\n", "1\n", "1\n"],
        ancestry(): [absent(ancestry()), ""],
        ancestry(TIP_B): absent(ancestry(TIP_B)),
        merge(): MERGED,
        merge(TIP_B): CONFLICT,
        unmerged(): "a.js\n",
    }, folders=LIVE)
    git, lock_ = w.fakes.git, no_wait_lock(w)
    watched = Watched(git, REPO)
    service = IntegrateService(watched, WorktreeService(watched, w.app.ports.workflow.files, lock_, StaleBaseService(watched, lock_)))

    fresh = service.merge_tip(**ARGS)
    again = service.merge_tip(**ARGS)
    conflict = service.merge_tip(**{**ARGS, "tip": TIP_B})
    with pytest.raises(MergeInProgressError) as refused:
        service.merge_tip(**{**ARGS, "tip": "m5/story-c"})

    assert (fresh, again, conflict) == (result(), result(created=False, already_merged=True), conflicted(["a.js"]))
    assert refused.value.worktree == WT
    assert journal(git, watched) == [list(argv) for argv in [
        *fresh_calls(), ancestry(), merge(),
        *live_calls(), ancestry(),
        *live_calls(), ancestry(TIP_B), merge(TIP_B), unmerged(),
        listing(), merge_head(),
    ]]
    assert not [argv for argv in git.calls if forbidden(argv) or writes_the_base(argv)]
