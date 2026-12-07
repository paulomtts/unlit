import os
import shutil
import stat
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.git.modules.workflow.adapters.repos import (
    DRAFT_AUTHOR,
    GIT,
    IDENTITY,
    PLAN,
    SIGNATURE,
    SPEC,
    behind_origin,
    commit,
    commit_object,
    drafts,
    git,
    ignore_documents,
    init_repo,
    names,
    registered,
    stale_worktree,
    write_documents,
)
from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.domain.errors import GitError

BRANCH = "m1/task-9"


def test_run_returns_stdout(tmp_path):
    repo = init_repo(tmp_path / "repo")

    assert GIT.run(["-C", str(repo), "rev-parse", "--abbrev-ref", "HEAD"]) == "main\n"


def outside(tmp_path: Path) -> Path:
    return tmp_path


def a_repository(tmp_path: Path) -> Path:
    return init_repo(tmp_path / "repo")


def an_edited_repository(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    (repo / "README.md").write_text("edited\n", encoding="utf-8")
    return repo


@pytest.mark.parametrize("arrange, argv, exit_code, fragment", [
    pytest.param(outside, ["rev-parse", "--verify", "origin/nope"], 128, "not a git repository", id="outside a repository"),
    pytest.param(a_repository, ["rev-parse", "--verify", "--quiet", "origin/nope"], 1, "no output",
                 id="a failure with no output says no output"),
    pytest.param(an_edited_repository, ["diff", "--exit-code"], 1, "diff --git a/README.md b/README.md",
                 id="a failure with output only on stdout carries that stdout"),
])
def test_a_failing_command_raises_a_git_error(tmp_path, arrange, argv, exit_code, fragment):
    folder = arrange(tmp_path)
    whole = ["-C", str(folder), *argv]

    with pytest.raises(GitError) as raised:
        GIT.run(whole)

    assert (raised.value.argv, raised.value.exit_code) == (whole, exit_code)
    assert fragment in raised.value.message
    assert str(raised.value) == f"{raised.value.message} (argv={whole!r}, exit_code={exit_code})"


def a_repository_with_a_branch_a_tag_and_a_remote_tracking_ref(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "branch", "a-branch")
    git(repo, "tag", "a-tag")
    git(repo, "update-ref", "refs/remotes/origin/a-remote-branch", "HEAD")
    return repo


@pytest.mark.parametrize("arrange, name, exit_code", [
    pytest.param(a_repository_with_a_branch_a_tag_and_a_remote_tracking_ref, "a-branch", 0, id="a local branch exists"),
    pytest.param(a_repository_with_a_branch_a_tag_and_a_remote_tracking_ref, "a-tag", 1, id="a tag is no branch"),
    pytest.param(a_repository_with_a_branch_a_tag_and_a_remote_tracking_ref, "a-remote-branch", 1,
                 id="a remote-tracking ref is no branch"),
    pytest.param(a_repository_with_a_branch_a_tag_and_a_remote_tracking_ref, "origin/a-remote-branch", 1,
                 id="a remote-tracking ref is no branch under its remote name either"),
    pytest.param(outside, "a-branch", 128, id="outside a repository is a failure and no answer"),
])
def test_the_local_branch_lookup_answers_for_local_branches_only(tmp_path, arrange, name, exit_code):
    folder = arrange(tmp_path)

    try:
        GIT.run(["-C", str(folder), "rev-parse", "--verify", "--quiet", f"refs/heads/{name}"])
        answered = 0
    except GitError as error:
        answered = error.exit_code

    assert answered == exit_code


def a_clone(tmp_path: Path) -> Path:
    return behind_origin(tmp_path)[0]


def a_detached_repository(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "--detach")
    return repo


@pytest.mark.parametrize("arrange, ref, printed_name", [
    pytest.param(a_clone, "refs/remotes/origin/HEAD", "origin/main\n", id="origin HEAD of a clone prints its branch"),
    pytest.param(a_repository, "refs/remotes/origin/HEAD", None, id="origin HEAD with no origin fails"),
    pytest.param(a_repository, "HEAD", "main\n", id="HEAD on a branch prints its short name"),
    pytest.param(a_detached_repository, "HEAD", None, id="a detached HEAD fails"),
])
def test_the_short_symbolic_ref_lookups_of_a_base_branch(tmp_path, arrange, ref, printed_name):
    folder = arrange(tmp_path)

    try:
        answered = (0, GIT.run(["-C", str(folder), "symbolic-ref", "--quiet", "--short", ref]))
    except GitError as error:
        answered = (error.exit_code, None)

    assert answered == (1 if printed_name is None else 0, printed_name)


def test_a_missing_git_executable_becomes_a_git_error(tmp_path):
    argv = ["-C", str(tmp_path), "rev-parse", "HEAD"]

    with pytest.raises(GitError) as raised:
        GitCli(executable=str(tmp_path / "no-git" / "git")).run(argv)

    assert (raised.value.message, raised.value.argv, raised.value.exit_code) == (
        "could not run git: No such file or directory", argv, None)
    assert isinstance(raised.value.__cause__, FileNotFoundError)


def test_a_file_that_is_not_executable_raises_as_it_is(tmp_path):
    program = tmp_path / "git"
    program.write_text("not a program\n", encoding="utf-8")
    program.chmod(stat.S_IRUSR | stat.S_IWUSR)

    with pytest.raises(PermissionError):
        GitCli(executable=str(program)).run(["--version"])


def fresh(tmp_path: Path) -> Path:
    return init_repo(tmp_path / "repo")


def with_a_killed_runs_branch(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    staging = tmp_path / "staging-wt"
    git(repo, "worktree", "add", "-q", str(staging), "-b", BRANCH)
    commit(staging, "prior.txt", "work from a killed run\n")
    git(repo, "worktree", "remove", str(staging))
    return repo


def with_a_stray_folder(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    (tmp_path / "wt").mkdir()
    (tmp_path / "wt" / "stray.txt").write_text("not a worktree\n", encoding="utf-8")
    return repo


def with_the_branch_live_elsewhere(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", str(tmp_path / "wt1"), "-b", BRANCH)
    return repo


def with_a_stale_worktree(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", str(tmp_path / "sibling-wt"), "-b", "m1/task-8")
    git(repo, "worktree", "add", "-q", str(tmp_path / "other-stale-wt"), "-b", "m1/task-7")
    shutil.rmtree(tmp_path / "other-stale-wt")
    stale_worktree(repo, tmp_path / "wt", BRANCH)
    return repo


def with_a_stale_worktree_and_no_branch(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    stale_worktree(repo, tmp_path / "wt", BRANCH)
    git(repo, "update-ref", "-d", f"refs/heads/{BRANCH}")
    return repo


def with_a_file_at_a_stale_path(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    stale_worktree(repo, tmp_path / "wt", BRANCH)
    (tmp_path / "wt").write_text("someone else's file\n", encoding="utf-8")
    return repo


def with_two_branches_and_a_spaced_worktree(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", str(tmp_path / "my wt ü"), "-b", BRANCH)
    stale_worktree(repo, tmp_path / "gone-wt", "m1/task-8")
    return repo


def with_an_origin(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    origin = tmp_path / "origin.git"
    GIT.run(["init", "-q", "--bare", "-b", "main", str(origin)])
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "push", "-q", "origin", "main")
    git(repo, "fetch", "-q", "origin")
    return repo


def with_two_commits_on_top(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", BRANCH)
    commit(tmp_path / "wt", "one.txt", "1\n")
    commit(tmp_path / "wt", "two.txt", "2\n")
    return repo


def with_local_changes(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", BRANCH)
    (tmp_path / "wt" / "README.md").write_text("edited by a killed run\n", encoding="utf-8")
    (tmp_path / "wt" / "scratch.txt").write_text("untracked work in progress\n", encoding="utf-8")
    return repo


def checked_out(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    wt = tmp / "wt"
    return {
        "head": git(wt, "rev-parse", "--abbrev-ref", "HEAD").strip(),
        "files": names(wt),
        "on top of main": git(wt, "rev-list", "--count", "main..HEAD").strip(),
    }


def refused(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else None,
            "branches": git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/"),
            "registered": len(registered(repo))}


def recovered(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {**checked_out(repo, tmp, out), "registered": sorted(Path(path).name for path in registered(repo)),
            "other stale gone": not (tmp / "other-stale-wt").exists()}


def kept_the_file(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else None,
            "file": (tmp / "wt").read_text(encoding="utf-8")}


def printed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out}


def listed(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    lines = str(out).splitlines()
    return {"paths": sorted(line.removeprefix("worktree ") for line in lines if line.startswith("worktree ")),
            "branches": sorted(line for line in lines if line.startswith("branch ")),
            "prunable": sum(line.startswith("prunable") for line in lines)}


def resolved(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else 0,
            "is origin's main": out == git(repo, "rev-parse", "origin/main") if isinstance(out, str) else False}


def untouched(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    wt = tmp / "wt"
    return {"README.md": (wt / "README.md").read_text(encoding="utf-8"),
            "scratch.txt": (wt / "scratch.txt").read_text(encoding="utf-8"),
            "status": git(wt, "status", "--porcelain")}


LOCAL_CHANGES = {"README.md": "edited by a killed run\n", "scratch.txt": "untracked work in progress\n",
                 "status": " M README.md\n?? scratch.txt\n"}

COMMANDS = [
    pytest.param(fresh, ["{repo}", "worktree", "add", "{tmp}/wt", "-b", BRANCH, "main"], None, checked_out,
                 {"head": BRANCH, "files": ["README.md"], "on top of main": "0"},
                 id="add -b creates the branch at main and the worktree with main's files"),
    pytest.param(with_a_killed_runs_branch, ["{repo}", "worktree", "add", "{tmp}/wt", BRANCH], None, checked_out,
                 {"head": BRANCH, "files": ["README.md", "prior.txt"], "on top of main": "1"},
                 id="add of an existing branch checks it out with its commits and files"),
    pytest.param(with_a_stray_folder, ["{repo}", "worktree", "add", "{tmp}/wt", "-b", BRANCH, "main"], "already exists",
                 refused, {"exit code": 128, "branches": f"{BRANCH}\nmain\n", "registered": 1},
                 id="add -b onto an existing unregistered folder is refused and registers nothing, though git has cut the branch"),
    pytest.param(with_the_branch_live_elsewhere, ["{repo}", "worktree", "add", "{tmp}/wt2", BRANCH],
                 "is already used by worktree at", refused, {"exit code": 128, "branches": f"{BRANCH}\nmain\n", "registered": 2},
                 id="add of a branch checked out at another path is refused"),
    pytest.param(with_a_stale_worktree, ["{repo}", "worktree", "add", "{tmp}/wt", BRANCH],
                 "is a missing but already registered worktree", refused,
                 {"exit code": 128, "branches": f"m1/task-7\nm1/task-8\n{BRANCH}\nmain\n", "registered": 4},
                 id="add onto a stale registration without -f is refused"),
    pytest.param(with_a_stale_worktree, ["{repo}", "worktree", "add", "-f", "{tmp}/wt", BRANCH], None, recovered,
                 {"head": BRANCH, "files": ["README.md", "prior.txt"], "on top of main": "1",
                  "registered": ["other-stale-wt", "repo", "sibling-wt", "wt"], "other stale gone": True},
                 id="add -f onto a stale registration re-adds it with its commits and keeps every other worktree"),
    pytest.param(with_a_stale_worktree_and_no_branch, ["{repo}", "worktree", "add", "-f", "{tmp}/wt", "-b", BRANCH, "main"],
                 None, checked_out, {"head": BRANCH, "files": ["README.md"], "on top of main": "0"},
                 id="add -f -b onto a stale registration whose branch is gone re-cuts it from main"),
    pytest.param(with_a_file_at_a_stale_path, ["{repo}", "worktree", "add", "-f", "{tmp}/wt", BRANCH], "already exists",
                 kept_the_file, {"exit code": 128, "file": "someone else's file\n"},
                 id="add -f onto a stale path now holding a file is refused and keeps the file"),
    pytest.param(with_two_branches_and_a_spaced_worktree, ["{repo}", "for-each-ref", "--format=%(refname:short)", "refs/heads/"],
                 None, printed, {"stdout": f"m1/task-8\n{BRANCH}\nmain\n"},
                 id="for-each-ref prints one short branch name per line"),
    pytest.param(with_two_branches_and_a_spaced_worktree, ["{repo}", "worktree", "list", "--porcelain"], None, listed,
                 {"paths": ["{tmp}/gone-wt", "{tmp}/my wt ü", "{tmp}/repo"],
                  "branches": ["branch refs/heads/m1/task-8", f"branch refs/heads/{BRANCH}", "branch refs/heads/main"],
                  "prunable": 1},
                 id="worktree list prints each path whole and still lists an rm -rf worktree"),
    pytest.param(fresh, ["{repo}", "rev-parse", "--verify", "--quiet", "origin/main"], "no output", resolved,
                 {"exit code": 1, "is origin's main": False}, id="the origin probe fails with no remote"),
    pytest.param(with_an_origin, ["{repo}", "rev-parse", "--verify", "--quiet", "origin/main"], None, resolved,
                 {"exit code": 0, "is origin's main": True}, id="the origin probe resolves once origin is fetched"),
    pytest.param(with_two_commits_on_top, ["{tmp}/wt", "rev-list", "--count", "main..HEAD"], None, printed, {"stdout": "2\n"},
                 id="rev-list counts the commits on top of main"),
    pytest.param(with_local_changes, ["{repo}", "for-each-ref", "--format=%(refname:short)", "refs/heads/"], None, untouched,
                 LOCAL_CHANGES, id="for-each-ref leaves local changes as they were"),
    pytest.param(with_local_changes, ["{repo}", "worktree", "list", "--porcelain"], None, untouched, LOCAL_CHANGES,
                 id="worktree list leaves local changes as they were"),
    pytest.param(with_local_changes, ["{repo}", "rev-parse", "--verify", "--quiet", "origin/main"], "no output", untouched,
                 LOCAL_CHANGES, id="the origin probe leaves local changes as they were"),
    pytest.param(with_local_changes, ["{tmp}/wt", "rev-list", "--count", "main..HEAD"], None, untouched, LOCAL_CHANGES,
                 id="rev-list leaves local changes as they were"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", COMMANDS)
def test_what_each_ensure_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    repo = arrange(tmp_path)
    whole = ["-C", *(part.format(repo=repo, tmp=tmp_path) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    expected = {key: [each.format(tmp=tmp_path) for each in value] if key == "paths" else value for key, value in holds.items()}
    assert observe(repo, tmp_path, out) == expected


def behind(tmp_path: Path) -> Path:
    return behind_origin(tmp_path)[0]


def behind_with_a_local_commit(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    commit(local, "local-only", "local-only\n")
    return local


def behind_on_another_branch(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    git(local, "switch", "-q", "-c", "other")
    return local


def behind_and_edited(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    (local / "a").write_text("edited\n", encoding="utf-8")
    return local


def behind_with_an_untracked_file(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    (local / "x").write_text("scratch\n", encoding="utf-8")
    return local


def moved_while_on_another_branch(tmp_path: Path) -> Path:
    local = behind_on_another_branch(tmp_path)
    git(local, "update-ref", "refs/heads/main", git(local, "rev-parse", "refs/remotes/origin/main").strip())
    return local


def exited(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"exit code": out.exit_code if isinstance(out, GitError) else 0}


def main_holders(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    held: list[str | None] = []
    path: str | None = None
    for line in str(out).splitlines():
        if line.startswith("worktree "):
            path = line.removeprefix("worktree ")
        elif line == "branch refs/heads/main":
            held.append(path)
    return {"main held at": held}


def main_tip(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {**exited(repo, tmp, out), "main": git(repo, "rev-parse", "refs/heads/main").strip()}


def merged(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "main": git(repo, "rev-parse", "refs/heads/main").strip(), "files": names(repo)}


def cut_from_origin(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"on top of main": git(tmp / "wt", "rev-list", "--count", "main..HEAD").strip()}


def filled(value: object, values: dict[str, str]) -> object:
    if isinstance(value, str):
        return value.format(**values)
    if isinstance(value, list):
        return [filled(each, values) for each in value]
    if isinstance(value, dict):
        return {key: filled(each, values) for key, each in value.items()}
    return value


STALE_BASE_COMMANDS = [
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/heads/main"], None, printed, {"stdout": "{old}\n"},
                 id="rev-parse verify of the local base prints its sha"),
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main"], None, printed,
                 {"stdout": "{new}\n"}, id="rev-parse verify of origins base prints its sha"),
    pytest.param(behind, ["{local}", "rev-parse", "--verify", "--quiet", "refs/remotes/origin/nope"], "no output", exited,
                 {"exit code": 1}, id="rev-parse verify of a missing origin branch fails with no output"),
    pytest.param(behind, ["{local}", "merge-base", "--is-ancestor", "{old}", "{new}"], None, printed, {"stdout": ""},
                 id="merge-base is-ancestor of a base behind origin succeeds silently"),
    pytest.param(behind, ["{local}", "merge-base", "--is-ancestor", "{new}", "{old}"], "no output", exited, {"exit code": 1},
                 id="merge-base is-ancestor reversed fails"),
    pytest.param(behind_with_a_local_commit, ["{local}", "merge-base", "--is-ancestor", "{old}", "{new}"], "no output", exited,
                 {"exit code": 1}, id="merge-base after a local-only commit fails"),
    pytest.param(behind, ["{local}", "worktree", "list", "--porcelain"], None, main_holders, {"main held at": ["{local}"]},
                 id="worktree list holds main under the clone"),
    pytest.param(behind_on_another_branch, ["{local}", "worktree", "list", "--porcelain"], None, main_holders, {"main held at": []},
                 id="worktree list holds main nowhere once the clone switched away"),
    pytest.param(behind_on_another_branch, ["{local}", "update-ref", "refs/heads/main", "{new}", "{old}"], None, main_tip,
                 {"exit code": 0, "main": "{new}"}, id="update-ref moves a base checked out nowhere"),
    pytest.param(behind_on_another_branch, ["{local}", "update-ref", "refs/heads/main", "{new}", "{new}"], "but expected", main_tip,
                 {"exit code": 128, "main": "{old}"}, id="update-ref with a wrong old value is refused and main stays"),
    pytest.param(behind, ["{local}", "status", "--porcelain"], None, printed, {"stdout": ""},
                 id="status in a clean checkout prints nothing"),
    pytest.param(behind_and_edited, ["{local}", "status", "--porcelain"], None, printed, {"stdout": " M a\n"},
                 id="status in an edited checkout prints the edit"),
    pytest.param(behind_with_an_untracked_file, ["{local}", "status", "--porcelain"], None, printed, {"stdout": "?? x\n"},
                 id="status with an untracked file prints it"),
    pytest.param(behind, ["{local}", "merge", "--ff-only", "-q", "{new}"], None, merged,
                 {"stdout": "", "main": "{new}", "files": ["a", "upstream-only"]},
                 id="merge ff-only in a clean checkout moves main and its files to origin"),
    pytest.param(moved_while_on_another_branch, ["{local}", "worktree", "add", "{tmp}/wt", "-b", "task-1", "origin/main"], None,
                 cut_from_origin, {"on top of main": "0"},
                 id="a worktree cut from origin main after the base moved has nothing on top of main"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", STALE_BASE_COMMANDS)
def test_what_each_stale_base_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    local = arrange(tmp_path)
    values = {"local": str(local), "tmp": str(tmp_path), "old": git(local, "rev-parse", "refs/heads/main").strip(),
              "new": git(local, "rev-parse", "refs/remotes/origin/main").strip()}
    whole = ["-C", *(part.format(**values) for part in argv)]

    try:
        out: str | GitError = GIT.run(whole)
    except GitError as error:
        out = error

    assert (failure is None) == isinstance(out, str)
    if isinstance(out, GitError):
        assert failure in out.message
    assert observe(local, tmp_path, out) == filled(holds, values)


SUBJECT = "docs: add spec and plan for Commit the spec and plan with the Plan-Hash trailer"
TRAILER = "Plan-Hash: 28140e8b"
BOTH = f"{PLAN}\n{SPEC}\n"
CHECK_SPEC = ["check-ignore", "-q", "--", SPEC]
COMMIT_DOCUMENTS = ["{repo}", "commit", "-m", SUBJECT, "-m", TRAILER, "--", SPEC, PLAN]
DIFF_DOCUMENTS = ["{repo}", "diff", "--cached", "--name-only", "--", SPEC, PLAN]


def with_documents(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    write_documents(repo)
    return repo


def with_documents_ignored(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "gitignore")
    write_documents(repo)
    return repo


def with_documents_excluded(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "exclude")
    write_documents(repo)
    return repo


def with_documents_staged(tmp_path: Path) -> Path:
    repo = with_documents(tmp_path)
    git(repo, "add", "--", SPEC, PLAN)
    return repo


def with_documents_committed(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    git(repo, "commit", "-q", "-m", "docs: committed by hand")
    return repo


def with_tracked_documents_under_a_rule(tmp_path: Path) -> Path:
    repo = with_documents_committed(tmp_path)
    ignore_documents(repo, "gitignore")
    return repo


def with_documents_and_a_staged_readme(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    (repo / "README.md").write_text("staged by somebody else\n", encoding="utf-8")
    git(repo, "add", "README.md")
    return repo


def with_documents_a_stray_and_an_edit(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    (repo / "stray.txt").write_text("not mine\n", encoding="utf-8")
    (repo / "README.md").write_text("edited by somebody else\n", encoding="utf-8")
    return repo


def with_no_commit(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    GIT.run(["init", "-q", "-b", "main", str(root)])
    return root


def with_a_tagged_commit(tmp_path: Path) -> Path:
    repo = with_documents_staged(tmp_path)
    git(repo, "commit", "-q", "-m", SUBJECT, "-m", TRAILER)
    return repo


def a_task_worktree(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "worktree", "add", "-q", "-b", "task", str(tmp_path / "wt"), "main")
    write_documents(tmp_path / "wt")
    return repo


def a_task_worktree_under_a_rule(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    ignore_documents(repo, "gitignore")
    git(repo, "worktree", "add", "-q", "-b", "task", str(tmp_path / "wt"), "main")
    write_documents(tmp_path / "wt")
    return repo


def cached(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"stdout": out, "cached": git(repo, "diff", "--cached", "--name-only")}


def committed_alone(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"message": git(repo, "cat-file", "commit", "HEAD").split("\n\n", 1)[1],
            "names": git(repo, "show", "--name-only", "--format=", "HEAD"),
            "staged": git(repo, "diff", "--cached", "--name-only"),
            "commits": git(repo, "rev-list", "--count", "HEAD").strip()}


def left_alone(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"names": git(repo, "show", "--name-only", "--format=", "HEAD"), "status": git(repo, "status", "--porcelain")}


def trailer_lines(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"trailer lines": [line for line in str(out).splitlines() if line.startswith("Plan-Hash: ")]}


BACKFILL_MESSAGE = "docs_commit: backfill Plan-Hash 28140e8b"
REBUILT_A = ("tree {a_tree}\nparent {base}\nauthor " + DRAFT_AUTHOR + " 981153306 +0530\ncommitter " + IDENTITY
             + " 1015243567 -0700\n\ndraft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: 28140e8b\n")
STALE_REF = "refs/unlit/stale/task/{c_short}-20261203T020707Z"
EXCLUDED_DOCUMENTS = ["{repo}", "status", "--porcelain", "--", ".", f":(exclude){SPEC}", f":(exclude){PLAN}"]


def with_drafts(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = init_repo(tmp_path / "repo")
    return repo, drafts(repo)


def detached(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "--detach")
    return repo


def with_a_merge(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "-b", "task")
    commit(repo, "one", "1\n")
    git(repo, "checkout", "-q", "-b", "side", "main")
    commit(repo, "two", "2\n")
    git(repo, "checkout", "-q", "task")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge side", "side")
    return repo


def with_an_orphan(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "--orphan", "task")
    commit(repo, "root.txt", "root\n")
    return repo


def with_a_task_off_origin(tmp_path: Path) -> Path:
    local = behind(tmp_path)
    git(local, "checkout", "-q", "-b", "task", "origin/main")
    commit(local, "task.txt", "task\n")
    return local


def with_a_signed_commit(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "-b", "task")
    marks = {"base": git(repo, "rev-parse", "HEAD").strip(), "tree": git(repo, "rev-parse", "HEAD^{tree}").strip()}
    marks["signed"] = commit_object(repo, marks["tree"], marks["base"], f"{DRAFT_AUTHOR} 981153306 +0530",
                                    f"{IDENTITY} 1015243567 -0700", "signed draft\n", SIGNATURE)
    git(repo, "update-ref", "refs/heads/task", marks["signed"])
    return repo, marks


def with_a_rebuilt_draft(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    (tmp_path / "rebuilt").write_bytes(REBUILT_A.format(**marks).encode("utf-8"))
    return repo, marks


def with_a_rewrite(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    marks["new"] = commit_object(repo, marks["c_tree"], marks["c"], f"{IDENTITY} 1767225600 +0000",
                                 f"{IDENTITY} 1767225600 +0000", "rewritten\n")
    return repo, marks


def with_a_rewrite_and_local_changes(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_a_rewrite(tmp_path)
    (repo / "drafts" / "a.md").write_text("edited by a person\n", encoding="utf-8")
    (repo / "drafts" / "staged.md").write_text("staged by a person\n", encoding="utf-8")
    git(repo, "add", "--", "drafts/staged.md")
    return repo, marks


def with_drafts_and_documents(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    write_documents(repo)
    return repo, marks


def with_drafts_documents_and_a_stray(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts_and_documents(tmp_path)
    (repo / "scratch.txt").write_text("work in progress\n", encoding="utf-8")
    return repo, marks


def with_a_preserved_tip(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    repo, marks = with_drafts(tmp_path)
    git(repo, "update-ref", STALE_REF.format(**marks), marks["c"])
    return repo, marks


def row_widths(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"names per row": sorted(len(line.split()) for line in str(out).splitlines())}


def subjects(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"subjects": [git(repo, "log", "-1", "--format=%s", line.split()[0]).strip() for line in str(out).splitlines()]}


def read_back(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    made = str(out).strip()
    return {"plan hash": git(repo, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", made).strip(),
            "co-authored-by": git(repo, "log", "-1", "--format=%(trailers:key=Co-Authored-By,valueonly)", made).strip(),
            "identity": git(repo, "log", "-1", "--date=raw", "--format=%an|%ae|%ad|%cn|%ce|%cd", made).strip(),
            "tree": git(repo, "rev-parse", f"{made}^{{tree}}").strip()}


def reflogged(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    entries = git(repo, "reflog", "show", "--format=%gs", "refs/heads/task").splitlines()
    return {"tip": git(repo, "rev-parse", "refs/heads/task").strip(), "newest": entries[0],
            "backfill entries": entries.count(BACKFILL_MESSAGE)}


def task_tip(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {**exited(repo, tmp, out), "tip": git(repo, "rev-parse", "refs/heads/task").strip()}


def kept_local_changes(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"tip": git(repo, "rev-parse", "refs/heads/task").strip(),
            "status": git(repo, "status", "--porcelain", "--untracked-files=all")}


def preserved(repo: Path, tmp: Path, out: str | GitError) -> dict[str, object]:
    return {"task": git(repo, "rev-parse", "refs/heads/task").strip(),
            "stale": git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/unlit/stale/"),
            "files": names(repo)}


DOCS_COMMIT_COMMANDS = [
    pytest.param(with_documents, ["{repo}", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore of a document no rule ignores fails with exit 1"),
    pytest.param(with_documents_ignored, ["{repo}", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore of a document gitignore ignores exits 0"),
    pytest.param(with_documents_excluded, ["{repo}", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore of a document info exclude ignores exits 0"),
    pytest.param(with_tracked_documents_under_a_rule, ["{repo}", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore of a tracked document under an ignore rule fails with exit 1"),
    pytest.param(outside, ["{repo}", *CHECK_SPEC], "not a git repository", exited, {"exit code": 128},
                 id="check-ignore outside a repository fails with exit 128"),
    pytest.param(with_documents, ["{repo}", "add", "--", SPEC, PLAN], None, cached, {"stdout": "", "cached": BOTH},
                 id="add of the two documents stages exactly them"),
    pytest.param(with_documents_staged, DIFF_DOCUMENTS, None, printed, {"stdout": BOTH},
                 id="diff cached of staged documents names both"),
    pytest.param(with_documents_committed, DIFF_DOCUMENTS, None, printed, {"stdout": ""},
                 id="diff cached of committed documents prints nothing"),
    pytest.param(with_documents_and_a_staged_readme, COMMIT_DOCUMENTS, None, committed_alone,
                 {"message": f"{SUBJECT}\n\n{TRAILER}\n", "names": BOTH, "staged": "README.md\n", "commits": "2"},
                 id="commit with two messages and pathspecs commits only the documents"),
    pytest.param(with_documents_a_stray_and_an_edit, COMMIT_DOCUMENTS, None, left_alone,
                 {"names": BOTH, "status": " M README.md\n?? stray.txt\n"},
                 id="commit with pathspecs leaves an untracked and a modified file alone"),
    pytest.param(with_no_commit, ["{repo}", "log", "--format=%B"], "does not have any commits yet", exited, {"exit code": 128},
                 id="log of a repository with no commit fails"),
    pytest.param(with_a_tagged_commit, ["{repo}", "log", "--format=%B"], None, trailer_lines, {"trailer lines": [TRAILER]},
                 id="log lists the trailer line of a commit"),
    pytest.param(a_task_worktree_under_a_rule, ["{tmp}/wt", *CHECK_SPEC], None, exited, {"exit code": 0},
                 id="check-ignore in a linked task worktree follows the rule committed on main"),
    pytest.param(a_task_worktree, ["{tmp}/wt", *CHECK_SPEC], "no output", exited, {"exit code": 1},
                 id="check-ignore in a linked task worktree with no rule fails with exit 1"),
    pytest.param(a_repository, ["{repo}", "rev-parse", "--verify", "--quiet", "nope^{{commit}}"], "no output", exited,
                 {"exit code": 1}, id="rev-parse verify quiet of a base that does not exist fails with exit 1"),
    pytest.param(with_drafts, ["{repo}", "symbolic-ref", "-q", "HEAD"], None, printed, {"stdout": "refs/heads/task\n"},
                 id="symbolic-ref of a branch prints its ref"),
    pytest.param(detached, ["{repo}", "symbolic-ref", "-q", "HEAD"], "no output", exited, {"exit code": 1},
                 id="symbolic-ref of a detached head fails with exit 1"),
    pytest.param(with_drafts, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, printed,
                 {"stdout": "{c} {b}\n{b} {a}\n{a} {base}\n"},
                 id="rev-list parents lists the task commits newest first with their parent"),
    pytest.param(with_drafts, ["{repo}", "rev-list", "--reverse", "--topo-order", "--parents", "{c}", "^main", "--"], None,
                 printed, {"stdout": "{a} {base}\n{b} {a}\n{c} {b}\n"},
                 id="rev-list reverse topo-order parents lists them oldest first"),
    pytest.param(with_a_merge, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, row_widths,
                 {"names per row": [2, 2, 3]}, id="rev-list parents of a range holding a merge prints a row with two parents"),
    pytest.param(with_an_orphan, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "--"], None, row_widths,
                 {"names per row": [1]}, id="rev-list parents of an orphan branch prints a root row"),
    pytest.param(with_a_task_off_origin, ["{repo}", "rev-list", "--parents", "HEAD", "^main", "^origin/main", "--"], None,
                 subjects, {"subjects": ["add task.txt"]},
                 id="rev-list parents excluding origin main leaves out what origin holds"),
    pytest.param(with_drafts, ["{repo}", "cat-file", "commit", "{a}"], None, printed,
                 {"stdout": "tree {a_tree}\nparent {base}\nauthor Draft Author <draft@example.com> 981153306 +0530\n"
                            "committer unlit tests <tests@example.com> 1015243567 -0700\n\ndraft spec\n\n"
                            "Co-Authored-By: Claude <noreply@anthropic.com>\n"},
                 id="cat-file commit prints the headers and the message verbatim"),
    pytest.param(with_a_signed_commit, ["{repo}", "cat-file", "commit", "{signed}"], None, printed,
                 {"stdout": "tree {tree}\nparent {base}\nauthor Draft Author <draft@example.com> 981153306 +0530\n"
                            "committer unlit tests <tests@example.com> 1015243567 -0700\n"
                            "gpgsig -----BEGIN PGP SIGNATURE-----\n \n iQEzBAABCAAdFiEEfake\n -----END PGP SIGNATURE-----\n\n"
                            "signed draft\n"},
                 id="cat-file commit of a signed commit prints its gpgsig header and continuation lines"),
    pytest.param(with_a_rebuilt_draft, ["{repo}", "hash-object", "-t", "commit", "-w", "{tmp}/rebuilt"], None, read_back,
                 {"plan hash": "28140e8b", "co-authored-by": "Claude <noreply@anthropic.com>",
                  "identity": "Draft Author|draft@example.com|981153306 +0530|unlit tests|tests@example.com|1015243567 -0700",
                  "tree": "{a_tree}"},
                 id="hash-object of a rebuilt commit keeps its tree and identity and git reads its trailers"),
    pytest.param(with_a_rewrite, ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{c}"], None,
                 reflogged, {"tip": "{new}", "newest": BACKFILL_MESSAGE, "backfill entries": 1},
                 id="update-ref with a message and the old tip moves the branch once and writes the reflog line"),
    pytest.param(with_a_rewrite, ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{b}"],
                 "but expected", task_tip, {"exit code": 128, "tip": "{c}"},
                 id="update-ref with an old tip the branch has moved from fails"),
    pytest.param(with_a_rewrite_and_local_changes,
                 ["{repo}", "update-ref", "-m", BACKFILL_MESSAGE, "refs/heads/task", "{new}", "{c}"], None, kept_local_changes,
                 {"tip": "{new}", "status": " M drafts/a.md\nA  drafts/staged.md\n"},
                 id="update-ref to a commit of the same tree leaves the index and the worktree as they were"),
    pytest.param(with_drafts_and_documents, EXCLUDED_DOCUMENTS, None, printed, {"stdout": ""},
                 id="status porcelain excluding the untracked documents prints nothing"),
    pytest.param(with_drafts_documents_and_a_stray, EXCLUDED_DOCUMENTS, None, printed, {"stdout": "?? scratch.txt\n"},
                 id="status porcelain excluding the documents prints another untracked file"),
    pytest.param(with_a_preserved_tip, ["{repo}", "reset", "--hard", "-q", "main"], None, preserved,
                 {"task": "{base}", "stale": STALE_REF + " {c}\n", "files": ["README.md"]},
                 id="reset hard to the base after preserving the tip keeps the tip at the stale ref"),
]


@pytest.mark.parametrize("arrange, argv, failure, observe, holds", DOCS_COMMIT_COMMANDS)
def test_what_each_docs_commit_command_does_to_a_repository(
    tmp_path, arrange: Callable[[Path], Path | tuple[Path, dict[str, str]]], argv: list[str], failure: str | None,
    observe: Callable[[Path, Path, str | GitError], dict[str, object]], holds: dict[str, object],
):
    arranged = arrange(tmp_path)
    repo, marks = arranged if isinstance(arranged, tuple) else (arranged, {})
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


def a_stale_branch_with_rewritten_documents(tmp_path: Path) -> Path:
    repo = init_repo(tmp_path / "repo")
    git(repo, "checkout", "-q", "-b", "task")
    write_documents(repo)
    git(repo, "add", "--", SPEC, PLAN)
    git(repo, "commit", "-q", "-m", "docs: an older plan")
    (repo / PLAN).write_text("# plan\n\nrewritten.\n", encoding="utf-8")
    (repo / SPEC).write_text("# spec\n\nrewritten.\n", encoding="utf-8")
    return repo


def test_a_reset_to_a_base_without_the_documents_deletes_them_and_a_later_add_finds_nothing(tmp_path):
    repo = a_stale_branch_with_rewritten_documents(tmp_path)

    git(repo, "reset", "--hard", "-q", "main")

    assert ((repo / SPEC).exists(), (repo / PLAN).exists()) == (False, False)
    with pytest.raises(GitError) as raised:
        git(repo, "add", "--", SPEC, PLAN)
    assert "did not match any files" in raised.value.message


def test_documents_saved_before_a_reset_are_written_back_byte_for_byte_after_it(tmp_path):
    repo = a_stale_branch_with_rewritten_documents(tmp_path)
    saved = [(path, git(repo, "hash-object", "-w", "--", path).strip()) for path in (SPEC, PLAN)]

    git(repo, "reset", "--hard", "-q", "main")
    for path, blob in saved:
        git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}")
        git(repo, "checkout-index", "-f", "--", path)
    git(repo, "add", "--", SPEC, PLAN)

    assert ((repo / SPEC).read_text(encoding="utf-8"), (repo / PLAN).read_text(encoding="utf-8")) == (
        "# spec\n\nrewritten.\n", "# plan\n\nrewritten.\n")
    assert git(repo, "diff", "--cached", "--name-only").split() == [PLAN, SPEC]


def test_hash_object_of_a_missing_file_exits_128(tmp_path):
    repo = init_repo(tmp_path / "repo")

    with pytest.raises(GitError) as raised:
        git(repo, "hash-object", "-w", "--", SPEC)

    assert raised.value.exit_code == 128


def test_a_name_that_is_not_utf8_comes_back_as_the_bytes_it_was(tmp_path):
    repo = init_repo(tmp_path / "repo")
    name = os.fsdecode(b"\xff.md")
    commit(repo, name, "odd\n")

    listed = git(repo, "diff", "--name-only", "-z", "HEAD^1", "HEAD")

    assert listed.encode("utf-8", errors="surrogateescape") == b"\xff.md\0"


def test_a_commit_in_another_encoding_comes_back_as_the_bytes_it_was(tmp_path):
    repo = init_repo(tmp_path / "repo")
    tree = git(repo, "write-tree").strip()
    body = (f"tree {tree}\nauthor {IDENTITY} 1015243567 +0000\ncommitter {IDENTITY} 1015243567 +0000\n"
            "encoding ISO-8859-1\n\n").encode("utf-8") + "café\n".encode("latin-1")
    text = tmp_path / "commit-object"
    text.write_bytes(body)
    sha = git(repo, "hash-object", "-t", "commit", "-w", str(text)).strip()

    raw = git(repo, "cat-file", "commit", sha)

    assert raw.encode("utf-8", errors="surrogateescape") == body
