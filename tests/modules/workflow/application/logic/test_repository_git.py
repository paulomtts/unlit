"""Unit: the input guards of the repository's git use cases, and whether a remote listing holds `origin`."""

from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.repository_git import has_origin, required_argv, required_ref, required_repo


@pytest.mark.parametrize("value, use_case, kept", [
    pytest.param("/abs/repo", "run_git", "/abs/repo", id="an absolute text path is kept"),
    pytest.param(Path("/abs/repo"), "check_ref", "/abs/repo", id="an absolute path object is kept as text"),
    pytest.param("  /abs/repo ", "refresh_repository", "/abs/repo", id="a padded absolute path is stripped"),
])
def test_an_absolute_repo_is_kept_as_stripped_text(value, use_case, kept):
    assert required_repo(value, use_case) == kept


def test_a_path_object_that_ends_in_a_space_keeps_it():
    assert required_repo(Path("/abs/repo "), "read_card") == "/abs/repo "


@pytest.mark.parametrize("value, use_case, message", [
    pytest.param(Path("repo"), "run_git", "run_git needs an absolute path for repo, got PosixPath('repo')",
                 id="a relative path is refused"),
    pytest.param("   ", "check_ref", "check_ref needs an absolute path for repo, got '   '", id="a blank text is refused"),
    pytest.param("", "refresh_repository", "refresh_repository needs an absolute path for repo, got ''",
                 id="an empty text is refused"),
    pytest.param(None, "run_git", "run_git needs an absolute path for repo, got None", id="a value that is not a path is refused"),
])
def test_a_repo_that_is_not_absolute_is_refused_naming_the_use_case(value, use_case, message):
    with pytest.raises(ValueError, match="needs an absolute path for repo") as raised:
        required_repo(value, use_case)

    assert str(raised.value) == message


@pytest.mark.parametrize("argv, kept", [
    pytest.param(("remote",), ["remote"], id="one argument is kept"),
    pytest.param(["log", "--format=%H %s"], ["log", "--format=%H %s"], id="an argument holding a space stays one argument"),
])
def test_git_arguments_are_kept_in_order_as_a_new_list(argv, kept):
    assert required_argv(argv) == kept


@pytest.mark.parametrize("argv", [
    pytest.param((), id="an empty tuple is refused"),
    pytest.param([], id="an empty list is refused"),
])
def test_no_git_arguments_are_refused(argv):
    with pytest.raises(ValueError, match="at least one git argument") as raised:
        required_argv(argv)

    assert str(raised.value) == "run_git needs at least one git argument, got ()"


def test_a_named_ref_is_kept_as_given():
    assert required_ref("refs/heads/main") == "refs/heads/main"


@pytest.mark.parametrize("value, message", [
    pytest.param("", "check_ref needs a non-empty ref, got ''", id="an empty ref is refused"),
    pytest.param("   ", "check_ref needs a non-empty ref, got '   '", id="a blank ref is refused"),
    pytest.param(None, "check_ref needs a non-empty ref, got None", id="a ref that is not text is refused"),
])
def test_a_blank_ref_is_refused(value, message):
    with pytest.raises(ValueError, match="needs a non-empty ref") as raised:
        required_ref(value)

    assert str(raised.value) == message


@pytest.mark.parametrize("remotes, listed", [
    pytest.param("origin\n", True, id="origin alone is listed"),
    pytest.param("upstream\norigin\n", True, id="origin among other remotes is listed"),
    pytest.param("upstream\norigin-mirror\n", False, id="a remote whose name only starts with origin is not origin"),
    pytest.param("upstream\n", False, id="another remote is not origin"),
    pytest.param("", False, id="no remote at all is not origin"),
])
def test_has_origin_matches_only_an_exact_entry(remotes, listed):
    assert has_origin(remotes) is listed
