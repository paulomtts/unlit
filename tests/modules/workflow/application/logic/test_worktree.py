from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.worktree import (
    add_argv,
    branch_exists,
    checkout_of,
    commit_count,
    paths_holding,
    required_absolute,
    required_name,
    worktree_paths,
)

TWO_RECORDS = (
    "worktree /abs/repo\n"
    "HEAD 1111111111111111111111111111111111111111\n"
    "branch refs/heads/main\n"
    "\n"
    "worktree /abs/wt\n"
    "HEAD 2222222222222222222222222222222222222222\n"
    "branch refs/heads/m1/task-9\n"
)


@pytest.mark.parametrize("porcelain, paths", [
    pytest.param(TWO_RECORDS, ["/abs/repo", "/abs/wt"], id="two records"),
    pytest.param("worktree /abs/repo\nbare\n\nworktree /abs/wt\nHEAD 2222\ndetached\nlocked\nprunable gitdir file points to "
                 "non-existent location\n", ["/abs/repo", "/abs/wt"], id="bare detached locked and prunable lines are not paths"),
    pytest.param("worktree /abs/my wt ü\nHEAD 1111\nbranch refs/heads/main\n", ["/abs/my wt ü"],
                 id="a path with inner spaces and non-ascii characters is kept whole"),
    pytest.param("worktree /abs/wt  \n", ["/abs/wt"], id="a trailing space is stripped"),
    pytest.param("  worktree /abs/wt\n", [], id="an indented worktree line is not a record"),
])
def test_worktree_paths_takes_only_the_worktree_lines(porcelain, paths):
    assert worktree_paths(porcelain) == paths


def test_worktree_paths_of_empty_output_is_empty():
    assert worktree_paths("") == []


def test_branch_exists_matches_a_whole_line_never_a_prefix():
    refs = "main\nm1/task-9\n"

    assert branch_exists(refs, "m1/task-9") is True
    assert branch_exists(refs, "m1/task-") is False


def test_branch_exists_ignores_blank_and_padded_lines():
    assert branch_exists("main\n\n  m1/task-9  \n", "m1/task-9") is True
    assert branch_exists("main\n\n\n", "") is False


@pytest.mark.parametrize("check, value, field, message", [
    pytest.param(required_name, "", "branch", "worktree.ensure needs a non-empty branch name, got ''", id="empty-branch"),
    pytest.param(required_name, "   ", "branch", "worktree.ensure needs a non-empty branch name, got '   '", id="blank-branch"),
    pytest.param(required_name, "", "base", "worktree.ensure needs a non-empty base name, got ''", id="empty-base"),
    pytest.param(required_name, "   ", "base", "worktree.ensure needs a non-empty base name, got '   '", id="blank-base"),
    pytest.param(required_absolute, "relative/wt", "worktree",
                 "worktree.ensure needs an absolute path for worktree, got 'relative/wt'", id="relative-worktree"),
    pytest.param(required_absolute, "", "worktree", "worktree.ensure needs an absolute path for worktree, got ''",
                 id="empty-worktree"),
    pytest.param(required_absolute, "relative/repo", "repo_dir",
                 "worktree.ensure needs an absolute path for repo_dir, got 'relative/repo'", id="relative-repo-dir"),
    pytest.param(required_absolute, "", "repo_dir", "worktree.ensure needs an absolute path for repo_dir, got ''",
                 id="empty-repo-dir"),
    pytest.param(required_name, None, "branch", "worktree.ensure needs a non-empty branch name, got None", id="none-branch"),
    pytest.param(required_name, None, "base", "worktree.ensure needs a non-empty base name, got None", id="none-base"),
    pytest.param(required_absolute, None, "worktree", "worktree.ensure needs an absolute path for worktree, got None",
                 id="none-worktree"),
    pytest.param(required_absolute, 42, "repo_dir", "worktree.ensure needs an absolute path for repo_dir, got 42",
                 id="non-path-repo-dir"),
    pytest.param(required_absolute, "   ", "worktree", "worktree.ensure needs an absolute path for worktree, got '   '",
                 id="blank-worktree"),
    pytest.param(required_absolute, Path("relative/wt"), "worktree",
                 "worktree.ensure needs an absolute path for worktree, got PosixPath('relative/wt')", id="relative-path-object"),
])
def test_a_bad_argument_is_refused_with_its_message(check, value, field, message):
    with pytest.raises(ValueError, match="worktree.ensure needs") as raised:
        check(value, field)

    assert str(raised.value) == message


@pytest.mark.parametrize("check, value, accepted", [
    pytest.param(required_absolute, Path("/abs/wt"), "/abs/wt", id="a path object is accepted and returned as text"),
    pytest.param(required_absolute, " /abs/wt ", "/abs/wt", id="an absolute path is returned stripped"),
    pytest.param(required_name, " b ", " b ", id="a name is returned unstripped"),
])
def test_a_good_argument_is_returned(check, value, accepted):
    assert check(value, "field") == accepted


@pytest.mark.parametrize("porcelain, branch, paths", [
    pytest.param("worktree /abs/wt\nHEAD 1111\nbranch refs/heads/m1/task-9\n", "m1/task-9", ["/abs/wt"], id="one record"),
    pytest.param("worktree /abs/a\nbranch refs/heads/m1/task-9\n\nworktree /abs/b\nbranch refs/heads/m1/task-9\n", "m1/task-9",
                 ["/abs/a", "/abs/b"], id="two records"),
    pytest.param("branch refs/heads/m1/task-9\nworktree /abs/wt\nbranch refs/heads/main\n", "m1/task-9", [],
                 id="a branch line before any worktree line names no path"),
    pytest.param("worktree /abs/wt\nbranch refs/heads/m1/task-9\n", "m1/task-", [],
                 id="a branch whose name is a prefix of another does not match"),
    pytest.param("worktree /abs/wt\n  branch refs/heads/m1/task-9  \n", "m1/task-9", ["/abs/wt"], id="a padded branch line matches"),
    pytest.param(TWO_RECORDS, "main", ["/abs/repo"], id="only the record holding the branch"),
])
def test_paths_holding_a_branch(porcelain, branch, paths):
    assert paths_holding(porcelain, branch) == paths


@pytest.mark.parametrize("raw, count", [
    pytest.param("3\n", 3, id="a number and a newline"),
    pytest.param(" 12 ", 12, id="a padded number"),
    pytest.param("", 0, id="empty"),
    pytest.param("\n", 0, id="a newline only"),
    pytest.param("not a number", 0, id="not a number"),
])
def test_a_commit_count_is_read_or_is_zero(raw, count):
    assert commit_count(raw) == count


@pytest.mark.parametrize("branch_existed, force, argv", [
    pytest.param(False, False, ["-C", "/abs/repo", "worktree", "add", "/abs/wt", "-b", "m1/task-9", "main"], id="a new branch"),
    pytest.param(True, False, ["-C", "/abs/repo", "worktree", "add", "/abs/wt", "m1/task-9"], id="an existing branch"),
    pytest.param(False, True, ["-C", "/abs/repo", "worktree", "add", "-f", "/abs/wt", "-b", "m1/task-9", "main"],
                 id="a new branch forced"),
    pytest.param(True, True, ["-C", "/abs/repo", "worktree", "add", "-f", "/abs/wt", "m1/task-9"], id="an existing branch forced"),
])
def test_the_worktree_add_argv(branch_existed, force, argv):
    assert add_argv("/abs/repo", "/abs/wt", "m1/task-9", "main", branch_existed=branch_existed, force=force) == argv


@pytest.mark.parametrize("porcelain, branch, checkout", [
    pytest.param(TWO_RECORDS, "main", "/abs/repo", id="checked out in the main worktree"),
    pytest.param(TWO_RECORDS, "m1/task-9", "/abs/wt", id="checked out in a linked worktree"),
    pytest.param(TWO_RECORDS, "other", None, id="checked out nowhere"),
    pytest.param("worktree /abs/wt\nHEAD 1111\nbranch refs/heads/main2\n", "main", None,
                 id="only a branch sharing a prefix is checked out"),
    pytest.param("worktree /abs/wt\n  branch refs/heads/main  \n", "main", "/abs/wt", id="a padded branch line matches"),
    pytest.param("worktree /abs/a\nHEAD 1111\ndetached\n\nworktree /abs/b\nHEAD 2222\nbranch refs/heads/main\n", "main", "/abs/b",
                 id="a detached record before the match is skipped"),
    pytest.param("branch refs/heads/main\nworktree /abs/wt\nbranch refs/heads/main\n", "main", None,
                 id="a branch line before any worktree line names no checkout even when a later record holds it"),
    pytest.param("", "main", None, id="empty output"),
])
def test_the_checkout_of_a_branch(porcelain, branch, checkout):
    assert checkout_of(porcelain, branch) == checkout
