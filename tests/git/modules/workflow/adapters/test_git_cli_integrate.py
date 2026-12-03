from collections.abc import Callable
from pathlib import Path

import pytest

from tests.git.modules.workflow.adapters.repos import GIT, commit, git, init_repo, leave_a_conflict, make_tip, registered
from unlit.modules.workflow.domain.errors import GitError

WT = "integrate-wt"
NAMES = ("my notes.md", "café.md", 'say "hi".md')


def a_base(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    commit(repo, "a.js", "shared line\n")
    commit(repo, "b.js", "shared line\n")
    return repo


def marked(repo: Path, **marks: str) -> tuple[Path, dict[str, str]]:
    return repo, {"main": git(repo, "rev-parse", "refs/heads/main").strip(), **marks}


def an_integration_worktree(tmp_path: Path) -> Path:
    repo = a_base(tmp_path)
    git(repo, "worktree", "add", "-q", str(tmp_path / WT), "-b", "m5-integrate", "main")
    return repo


def a_repository(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    return marked(a_base(tmp_path))


def a_root_commit(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    return marked(init_repo(tmp_path / "repo"))


def a_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    return marked(repo, tip=make_tip(repo, tmp_path, "m5/story-a", {"a.js": "from story a\n"}))


def a_merged_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_story(tmp_path)
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-a")
    return repo, marks


def a_conflict_to_come(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    return repo, {**marks, "tip_b": make_tip(repo, tmp_path, "m5/story-b", {"a.js": "from story b\n"})}


def a_conflict(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = a_base(tmp_path)
    return marked(repo, tip_b=leave_a_conflict(repo, tmp_path / WT, tmp_path))


def a_two_file_conflict(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    make_tip(repo, tmp_path, "m5/story-a", {"a.js": "a from a\n", "b.js": "b from a\n"})
    make_tip(repo, tmp_path, "m5/story-b", {"a.js": "a from b\n", "b.js": "b from b\n"})
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-a")
    try:
        git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-b")
    except GitError:
        return marked(repo)
    raise AssertionError("the second story was expected to conflict")


def a_local_edit_in_the_way(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    make_tip(repo, tmp_path, "m5/story-c", {"b.js": "from story c\n"})
    (tmp_path / WT / "b.js").write_text("uncommitted edit\n", encoding="utf-8")
    return repo, marks


def unusual_names_edited(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = a_base(tmp_path)
    for name in NAMES:
        commit(repo, name, "before\n")
    for name in NAMES:
        (repo / name).write_text("after\n", encoding="utf-8")
    return marked(repo)


def a_merged_story_deleting_a_file(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    scratch = tmp_path / "scratch-m5-story-d"
    git(repo, "worktree", "add", "-q", str(scratch), "-b", "m5/story-d", "main")
    (scratch / "a.js").write_text("from story d\n", encoding="utf-8")
    git(scratch, "add", "--", "a.js")
    git(scratch, "rm", "-q", "--", "b.js")
    git(scratch, "commit", "-q", "-m", "work on m5/story-d")
    git(repo, "worktree", "remove", str(scratch))
    git(tmp_path / WT, "merge", "--no-ff", "--no-edit", "m5/story-d")
    return marked(repo)


def a_dirty_merged_story(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = a_merged_story(tmp_path)
    (tmp_path / WT / "scratch.txt").write_text("left behind by the resolver\n", encoding="utf-8")
    (tmp_path / WT / "b.js").write_text("left behind by the resolver\n", encoding="utf-8")
    return repo, marks


def a_removed_integration_worktree(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = an_integration_worktree(tmp_path)
    git(repo, "worktree", "remove", str(tmp_path / WT))
    return marked(repo)


def merge_head_of(wt: Path) -> str | None:
    try:
        return git(wt, "rev-parse", "--verify", "--quiet", "MERGE_HEAD").strip()
    except GitError:
        return None


def printed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out}


def exited(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else 0}


def merge_commit(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"parents": git(tmp / WT, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:],
            "subject": git(tmp / WT, "log", "-1", "--format=%s").strip()}


def mid_merge(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    lines = (tmp / WT / "a.js").read_text(encoding="utf-8").splitlines()
    return {**exited(repo, tmp, out), "merge head": merge_head_of(tmp / WT),
            "opening": any(line.startswith("<<<<<<< ") for line in lines), "closing": any(line.startswith(">>>>>>> ") for line in lines)}


def first_message_line(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"first line": str(out.message if isinstance(out, GitError) else out).splitlines()[0]}


def refused(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"non-zero": isinstance(out, GitError) and out.exit_code not in (None, 0), "merge head": merge_head_of(tmp / WT),
            "b.js": (tmp / WT / "b.js").read_text(encoding="utf-8"), "unmerged": git(tmp / WT, "diff", "--name-only", "--diff-filter=U")}


def listed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "registered": registered(repo)}


def filled(value: object, values: dict[str, str]) -> object:
    if isinstance(value, str):
        return value.format(**values)
    if isinstance(value, list):
        return [filled(each, values) for each in value]
    if isinstance(value, dict):
        return {key: filled(each, values) for key, each in value.items()}
    return value


MERGE_A = ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-a"]
MERGE_B = ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-b"]
MERGE_HEAD = ["{tmp}/integrate-wt", "rev-parse", "--verify", "--quiet", "MERGE_HEAD"]

INTEGRATE_COMMANDS = [
    pytest.param(a_story, MERGE_A, None, merge_commit,
                 {"parents": ["{main}", "{tip}"], "subject": "Merge branch 'm5/story-a' into m5-integrate"},
                 id="merge no-ff no-edit of a story makes a two-parent commit with git's message"),
    pytest.param(a_conflict_to_come, MERGE_B, "CONFLICT (content): Merge conflict in a.js", mid_merge,
                 {"exit code": 1, "merge head": "{tip_b}", "opening": True, "closing": True},
                 id="merge of a conflicting tip exits 1 and leaves MERGE_HEAD and both markers"),
    pytest.param(a_conflict_to_come, MERGE_B, "Automatic merge failed", first_message_line, {"first line": "Auto-merging a.js"},
                 id="the conflicting merge's stdout starts with Auto-merging"),
    pytest.param(a_merged_story, MERGE_A, None, printed, {"stdout": "Already up to date.\n"},
                 id="merge of a tip already contained prints Already up to date"),
    pytest.param(a_local_edit_in_the_way, ["{tmp}/integrate-wt", "merge", "--no-ff", "--no-edit", "m5/story-c"],
                 "would be overwritten by merge", refused,
                 {"non-zero": True, "merge head": None, "b.js": "uncommitted edit\n", "unmerged": ""},
                 id="merge refused by a local edit exits non-zero and leaves no MERGE_HEAD and the edit"),
    pytest.param(a_merged_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/story-a", "HEAD"], None, exited,
                 {"exit code": 0}, id="merge-base is-ancestor of a merged tip succeeds"),
    pytest.param(a_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/story-a", "HEAD"], "no output", exited,
                 {"exit code": 1}, id="merge-base is-ancestor of an unmerged tip exits 1"),
    pytest.param(a_story, ["{tmp}/integrate-wt", "merge-base", "--is-ancestor", "m5/no-such-story", "HEAD"],
                 "Not a valid object name", exited, {"exit code": 128}, id="merge-base is-ancestor of a bad ref exits 128"),
    pytest.param(a_two_file_conflict, ["{tmp}/integrate-wt", "diff", "--name-only", "--diff-filter=U"], None, printed,
                 {"stdout": "a.js\nb.js\n"}, id="diff name-only diff-filter U lists the unmerged files in order"),
    pytest.param(a_merged_story, MERGE_HEAD, "no output", exited, {"exit code": 1},
                 id="rev-parse verify quiet MERGE_HEAD exits 1 with no merge"),
    pytest.param(a_conflict, MERGE_HEAD, None, printed, {"stdout": "{tip_b}\n"},
                 id="rev-parse verify quiet MERGE_HEAD prints the tip mid-merge"),
    pytest.param(a_root_commit, ["{repo}", "rev-parse", "--verify", "--quiet", "HEAD^1"], "no output", exited, {"exit code": 1},
                 id="rev-parse verify quiet HEAD^1 on a root commit exits 1"),
    pytest.param(unusual_names_edited, ["{repo}", "diff", "--name-only", "-z", "HEAD"], None, printed,
                 {"stdout": 'café.md\0my notes.md\0say "hi".md\0'}, id="diff name-only -z HEAD lists the touched names unquoted"),
    pytest.param(a_merged_story_deleting_a_file, ["{tmp}/integrate-wt", "diff", "--name-only", "-z", "HEAD^1", "HEAD"], None,
                 printed, {"stdout": "a.js\0b.js\0"},
                 id="diff name-only -z HEAD^1 HEAD after a merge lists the tip's files including a deleted one"),
    pytest.param(a_dirty_merged_story, ["{tmp}/integrate-wt", "status", "--porcelain", "--untracked-files=all"], None, printed,
                 {"stdout": " M b.js\n?? scratch.txt\n"},
                 id="status porcelain untracked-files all lists an untracked and a modified file"),
    pytest.param(a_repository, ["{tmp}/not-a-repo", "rev-parse", "--verify", "--quiet", "MERGE_HEAD"], "cannot change to", exited,
                 {"exit code": 128}, id="rev-parse in a missing folder exits 128"),
    pytest.param(a_removed_integration_worktree, ["{repo}", "worktree", "list", "--porcelain"], None, listed,
                 {"stdout": "worktree {repo}\nHEAD {main}\nbranch refs/heads/main\n\n", "registered": ["{repo}"]},
                 id="worktree list porcelain stops listing a removed worktree"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", INTEGRATE_COMMANDS)
def test_what_each_integrate_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], tuple[Path, dict[str, str]]], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    repo, marks = arrange(tmp_path)
    values = {"repo": str(repo), "tmp": str(tmp_path), **marks}
    whole = ["-C", *(part.format(**values) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(repo, tmp_path, out) == filled(holds, values)
    assert git(repo, "rev-parse", "refs/heads/main").strip() == marks["main"]
