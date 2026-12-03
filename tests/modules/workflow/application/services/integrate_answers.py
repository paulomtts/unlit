"""What git answers `IntegrateService.merge_tip` and `MergeGateService`, as `FakeGitPort` scripts: the arguments' usual
values, the argv of each command the two services run, git's printed answers, and the answers and calls of the states a
merge meets. Every builder takes the repository as `repo` (`/abs/repo` unless given) and the integration worktree as
`worktree` (`/abs/wt` unless given)."""

from pathlib import Path

from tests.fakes.fake_files import FakeFiles
from tests.modules.workflow.application.services.worktree_answers import porcelain, refs
from unlit.modules.workflow.domain.errors import GitError

REPO = "/abs/repo"
WT = "/abs/wt"
INTEGRATION = "m5-integrate"
BASE = "main"
TIP = "m5/story-a"
TIP_B = "m5/story-b"
TIP_SHA = "7" * 40
MERGE_HEAD_SHA = "8" * 40
MERGED = "Merge made by the 'ort' strategy.\n a.js | 2 +-\n 1 file changed, 1 insertion(+), 1 deletion(-)\n"
CONFLICT_MESSAGE = (
    "Auto-merging a.js\nCONFLICT (content): Merge conflict in a.js\nAutomatic merge failed; fix conflicts and then commit the "
    "result."
)


def refs_argv(repo: str = REPO) -> tuple[str, ...]:
    """The argv that lists the repository's local branches."""
    return ("-C", repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/")


def listing(repo: str = REPO) -> tuple[str, ...]:
    """The argv that lists the repository's registered worktrees."""
    return ("-C", repo, "worktree", "list", "--porcelain")


def origin_probe(repo: str = REPO) -> tuple[str, ...]:
    """The argv that asks whether `origin/main` resolves."""
    return ("-C", repo, "rev-parse", "--verify", "--quiet", "origin/main")


def absent(argv: tuple[str, ...]) -> GitError:
    """What git raises for `argv` when the ref or ancestry it asks about is not there: exit 1, no output."""
    return GitError("no output", argv=list(argv), exit_code=1)


def add(repo: str, *rest: str) -> tuple[str, ...]:
    """The argv of a `git worktree add` in the repository, `rest` after `add`."""
    return ("-C", repo, "worktree", "add", *rest)


def counted(worktree: str = WT, base: str = BASE) -> tuple[str, ...]:
    """The argv that counts the commits on the worktree's `HEAD` not on `base`."""
    return ("-C", worktree, "rev-list", "--count", f"{base}..HEAD")


def merge_head(worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether a merge is in progress."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", "MERGE_HEAD")


def ancestry(tip: str = TIP, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `HEAD` already contains `tip`."""
    return ("-C", worktree, "merge-base", "--is-ancestor", tip, "HEAD")


def merge(tip: str = TIP, worktree: str = WT) -> tuple[str, ...]:
    """The argv that merges `tip` with `--no-ff` under git's own message."""
    return ("-C", worktree, "merge", "--no-ff", "--no-edit", tip)


def unmerged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the unmerged files, one per line."""
    return ("-C", worktree, "diff", "--name-only", "--diff-filter=U")


def lock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is taken."""
    return ("lock", repo)


def unlock(repo: str = REPO) -> tuple[str, ...]:
    """The event `FakeRepositoryLock` journals when the repository's lock is released."""
    return ("unlock", repo)


def unregistered(repo: str = REPO, worktree: str = WT, branch_existed: bool = False) -> dict[tuple[str, ...], object]:
    """The answers of a repository holding `main` and the two stories (and the integration branch when `branch_existed`),
    with no origin and no worktree registered at `worktree`: both forms of `worktree add` succeed and the count is 0."""
    branches = (BASE, TIP, TIP_B, *([INTEGRATION] if branch_existed else []))
    return {listing(repo): porcelain((repo, BASE)), refs_argv(repo): refs(*branches), origin_probe(repo): absent(origin_probe(repo)),
            add(repo, worktree, "-b", INTEGRATION, BASE): "", add(repo, worktree, INTEGRATION): "", counted(worktree): "0\n"}


def registered(repo: str = REPO, worktree: str = WT) -> dict[tuple[str, ...], object]:
    """The answers of a repository whose integration branch is checked out at `worktree`, with no origin and no merge in
    progress; the count is 1."""
    return {listing(repo): porcelain((repo, BASE), (worktree, INTEGRATION)), merge_head(worktree): absent(merge_head(worktree)),
            refs_argv(repo): refs(BASE, INTEGRATION, TIP, TIP_B), origin_probe(repo): absent(origin_probe(repo)),
            counted(worktree): "1\n"}


def fresh_calls(repo: str = REPO, worktree: str = WT, branch_existed: bool = False, journaled: bool = True) -> list[tuple[str, ...]]:
    """`merge_tip`'s calls up to the ancestry probe when no worktree is registered: the registration check (no
    `MERGE_HEAD` probe), then `ensure` adding the worktree under the lock (its events included when `journaled`)."""
    added = add(repo, worktree, INTEGRATION) if branch_existed else add(repo, worktree, "-b", INTEGRATION, BASE)
    taken = [lock(repo)] if journaled else []
    released = [unlock(repo)] if journaled else []
    return [listing(repo), refs_argv(repo), listing(repo), origin_probe(repo), *taken, listing(repo), added, *released,
            counted(worktree)]


def live_calls(repo: str = REPO, worktree: str = WT) -> list[tuple[str, ...]]:
    """`merge_tip`'s calls up to the ancestry probe when the worktree is registered and live: the registration check,
    the `MERGE_HEAD` probe, then `ensure` reusing the worktree."""
    return [listing(repo), merge_head(worktree), refs_argv(repo), listing(repo), origin_probe(repo), counted(worktree)]


PARENT_SHA = "9" * 40
MARKED = "<<<<<<< HEAD\nfrom story a\n=======\nfrom story b\n>>>>>>> m5/story-b\n"
PLAIN = "from story a\n"
RESOLVED = {"resolved": True, "files": ["a.js"], "summary": "kept both sides"}
IN_PROGRESS_DETAIL = (
    "The merge is not complete: a merge is still in progress (MERGE_HEAD exists); commit it. Conflict markers remain in: "
    "a.js. The working tree is not clean: UU a.js."
)



def status(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the worktree's porcelain status, untracked files included."""
    return ("-C", worktree, "status", "--porcelain", "--untracked-files=all")


def diff_head(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the files that differ from `HEAD`."""
    return ("-C", worktree, "diff", "--name-only", "-z", "HEAD")


def diff_unmerged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the unmerged files."""
    return ("-C", worktree, "diff", "--name-only", "-z", "--diff-filter=U")


def first_parent(worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `HEAD` has a first parent."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", "HEAD^1")


def diff_merge(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists, NUL-separated, the files that differ between `HEAD`'s first parent and `HEAD`."""
    return ("-C", worktree, "diff", "--name-only", "-z", "HEAD^1", "HEAD")


def nul(*names: str) -> str:
    """`names` as git's `-z` listing prints them: each followed by a NUL."""
    return "".join(f"{name}\0" for name in names)


def in_progress(worktree: str = WT, printed: str = "UU a.js\n", diffed: str = nul("a.js"), unmerged_names: str = nul("a.js"),
                ) -> dict[tuple[str, ...], object]:
    """The answers `measure_merge` meets with a merge in progress: `MERGE_HEAD` resolves, the status is `printed`, the files
    differing from `HEAD` are `diffed` and the unmerged ones `unmerged_names`."""
    return {merge_head(worktree): f"{MERGE_HEAD_SHA}\n", status(worktree): printed, diff_head(worktree): diffed,
            diff_unmerged(worktree): unmerged_names}


def finished(worktree: str = WT, printed: str = "", diffed: str = nul("a.js")) -> dict[tuple[str, ...], object]:
    """The answers `measure_merge` meets once a merge is committed: no `MERGE_HEAD`, the status is `printed`, `HEAD` has a
    first parent and the files differing from it are `diffed`."""
    return {merge_head(worktree): absent(merge_head(worktree)), status(worktree): printed,
            first_parent(worktree): f"{PARENT_SHA}\n", diff_merge(worktree): diffed}


def in_progress_calls(worktree: str = WT) -> list[tuple[str, ...]]:
    """`measure_merge`'s calls with a merge in progress."""
    return [merge_head(worktree), status(worktree), diff_head(worktree), diff_unmerged(worktree)]


def finished_calls(worktree: str = WT) -> list[tuple[str, ...]]:
    """`measure_merge`'s calls once a merge is committed and `HEAD` has a first parent."""
    return [merge_head(worktree), status(worktree), first_parent(worktree), diff_merge(worktree)]


def held(files: dict[str, bytes | str], worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` holding each of `files`, keyed by its name under `worktree`."""
    return FakeFiles(files={Path(worktree) / name: body for name, body in files.items()}, folders=[Path(worktree)])
