"""The runs rig: a sandbox repository from one template, cards on the real board, runs in the real store, the edges
scripted, and the services built as `bootstrap/` builds them."""
import subprocess

import pytest

from tests.fakes.edges import fresh_sandbox
from tests.modules.runs.application.wired import SILENT_PROFILE, a_repository, git


def test_a_repository_is_one_commit_on_main_with_the_profile_given():
    root = a_repository()
    made = (
        git(root, "log", "--format=%s", "main").split(),
        (root / "unlit.toml").read_text(encoding="utf-8"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    )
    fresh_sandbox()
    bare = a_repository(profile=None)

    assert (made, git(bare, "log", "--format=%s", "main").split(), (bare / "unlit.toml").exists()) == (
        (["profile", "first"], SILENT_PROFILE, "main", ""), ["first"], False,
    )


def test_git_reads_no_global_or_system_configuration():
    root = a_repository(profile=None)

    assert {line.split("\t")[0] for line in git(root, "config", "--show-origin", "--list").splitlines()} == {
        "file:.git/config",
    }


def test_a_repository_is_copied_from_one_template_per_process():
    first = git(a_repository(profile=None), "rev-parse", "main")
    fresh_sandbox()

    assert git(a_repository(profile=None), "rev-parse", "main") == first


def test_a_repository_cuts_each_branch_from_the_ref_it_names():
    root = a_repository(
        {"origin/m9/task-b": ["b1"], "m9/task-a": ["a1", "x=text"], "m9/task-c": ["c1"]},
        cut_from={"m9/task-c": "m9/task-a"},
    )

    assert (
        git(root, "rev-list", "--count", "main..m9/task-a").strip(),
        git(root, "rev-list", "--count", "m9/task-a..m9/task-c").strip(),
        git(root, "rev-list", "--count", "main..m9/task-c").strip(),
        git(root, "for-each-ref", "--format=%(refname)", "refs/remotes/").split(),
        git(root, "branch", "--list", "origin/*").strip(),
        git(root, "show", "m9/task-a:x"),
        git(root, "branch", "--show-current").strip(),
        git(root, "status", "--porcelain"),
    ) == ("2", "1", "3", ["refs/remotes/origin/m9/task-b"], "", "text", "main", "")


def test_a_cut_from_that_resolves_nowhere_is_a_git_error():
    with pytest.raises(subprocess.CalledProcessError):
        a_repository({"m9/task-c": ["c1"]}, cut_from={"m9/task-c": "gone"})


def test_two_branches_writing_one_path_conflict_when_merged():
    root = a_repository({"l": ["x=left"], "r": ["x=right"]})
    git(root, "checkout", "-q", "l")

    with pytest.raises(subprocess.CalledProcessError):
        git(root, "merge", "--no-edit", "r")
