import re

import pytest

from unlit.modules.workflow.application.logic.protected_paths import (
    PROFILE_FILE,
    changed_paths,
    counted_ignored,
    ignore_files,
    listed_paths,
    pathspecs,
    prompt_paths,
    protected_entries,
    tree_entries,
)
from unlit.modules.workflow.domain.declaration import FlowPlan


def test_the_profile_file_is_always_first_and_listed_once():
    assert PROFILE_FILE == "unlit.toml"
    assert protected_entries(()) == ["unlit.toml"]
    assert protected_entries(("a", "unlit.toml")) == ["unlit.toml", "a"]
    assert protected_entries(["unlit.toml/", "a"]) == ["unlit.toml", "a"]


def test_a_trailing_slash_changes_nothing_and_duplicates_are_dropped():
    assert protected_entries(("architecture/", "architecture", "b//")) == ["unlit.toml", "architecture", "b"]


def test_entries_keep_their_order():
    assert protected_entries(["pyproject.toml", "architecture", "docs/project/"]) == [
        "unlit.toml",
        "pyproject.toml",
        "architecture",
        "docs/project",
    ]
    assert protected_entries(entry for entry in ("b", "a")) == ["unlit.toml", "b", "a"]


@pytest.mark.parametrize("protected", [
    pytest.param((), id="nothing"),
    pytest.param(("architecture/", "architecture", "b//"), id="slashes and duplicates"),
    pytest.param(["unlit.toml", "x", "unlit.toml/"], id="the profile file listed again"),
])
def test_protected_entries_is_idempotent(protected):
    once = protected_entries(protected)
    assert protected_entries(once) == once


@pytest.mark.parametrize("protected, message", [
    pytest.param("a", "the protected paths need a list of relative paths, got 'a'", id="a string"),
    pytest.param(b"a", "the protected paths need a list of relative paths, got b'a'", id="bytes"),
    pytest.param(3, "the protected paths need a list of relative paths, got 3", id="not iterable"),
])
def test_a_string_or_non_iterable_is_refused(protected, message):
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        protected_entries(protected)
    assert str(raised.value) == message


@pytest.mark.parametrize("entry, shown", [
    pytest.param(3, "3", id="not a string"),
    pytest.param("", "''", id="empty"),
    pytest.param("  ", "'  '", id="blank"),
    pytest.param("/", "'/'", id="the root, named as given"),
    pytest.param("/etc", "'/etc'", id="absolute"),
    pytest.param("../x", "'../x'", id="a leading dot dot"),
    pytest.param("a/../b", "'a/../b'", id="an inner dot dot"),
])
def test_an_entry_that_is_not_a_relative_path_inside_is_refused(entry, shown):
    message = f"a protected path must be a relative path inside the repository, got {shown}"
    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        protected_entries(["fine", entry, "/also-bad"])
    assert str(raised.value) == message


def test_changed_paths_names_changed_added_and_removed_sorted():
    before = {"b": "1", "c": "2", "a": "3"}
    after = {"b": "9", "a": "3", "d": "4"}
    assert changed_paths(before, after) == ["b", "c", "d"]


@pytest.mark.parametrize("before, after", [
    pytest.param({}, {}, id="both empty"),
    pytest.param({"a": "1", "b": "2"}, {"b": "2", "a": "1"}, id="same keys in another order"),
])
def test_equal_fingerprints_have_no_changed_path(before, after):
    assert changed_paths(before, after) == []


def test_the_prompt_paths_are_each_table_s_prompt_path_in_order():
    plan = FlowPlan(
        tables=(
            {"name": "worktree", "step": "ensure_worktree"},
            {"name": "audit", "role": "audit", "prompt": {"path": ".unlit/prompts/audit.md", "text": "Audit."}},
            {"name": "implement", "role": "coder"},
            {"name": "fix", "role": "fixer", "prompt": {"path": ".unlit/prompts/fix.md", "text": "Fix."}},
        ),
        left_out=(),
        warnings=(),
    )

    assert prompt_paths(plan) == (".unlit/prompts/audit.md", ".unlit/prompts/fix.md")


def test_a_plan_with_no_prompt_has_no_prompt_path():
    assert prompt_paths(FlowPlan(({"name": "worktree", "step": "ensure_worktree"},), (), ())) == ()


def test_the_pathspecs_are_the_entries_in_posix_form_after_a_double_dash():
    assert pathspecs(["unlit.toml", "./c.md", "a//b.md", "docs/project"]) == [
        "--", "unlit.toml", "c.md", "a/b.md", "docs/project",
    ]


def test_listed_paths_reads_a_nul_separated_listing_once_each_in_order():
    assert listed_paths("b.md\0a b.md\0b.md\0dir/\u00e9.md\0") == ["b.md", "a b.md", "dir/\u00e9.md"]
    assert listed_paths("") == []


def test_tree_entries_reads_each_entry_s_mode_and_object_by_path():
    listing = (
        "100644 blob 3b18e512dba79e4c8300dd08aeb37f8e728b8dad\tunlit.toml\0"
        "120000 blob 1f2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c\tarchitecture/link.md\0"
        "160000 commit 0123456789abcdef0123456789abcdef01234567\tvendored\twith a tab\0"
    )

    assert tree_entries(listing) == {
        "unlit.toml": "100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad",
        "architecture/link.md": "120000 1f2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c",
        "vendored\twith a tab": "160000 0123456789abcdef0123456789abcdef01234567",
    }
    assert tree_entries("") == {}


@pytest.mark.parametrize("listing", [
    pytest.param("unlit.toml\0", id="no tab"),
    pytest.param("100644 3b18e5\tunlit.toml\0", id="no type"),
])
def test_a_tree_entry_of_another_shape_is_refused(listing):
    with pytest.raises(ValueError, match=re.escape(f"git ls-tree printed an entry it does not print: {listing[:-1]!r}")):
        tree_entries(listing)


def test_the_ignore_files_are_the_gitignore_of_every_folder_above_each_entry_once_root_first():
    assert ignore_files(["unlit.toml", "./a/b/c", "a//d", "e/"]) == [".gitignore", "a/.gitignore", "a/b/.gitignore"]
    assert ignore_files([]) == []


def test_an_ignored_path_counts_when_a_gitignore_at_or_above_its_folder_is_not_held_at_head():
    ignored = [
        "guard/.gitignore", "guard/planted.txt", "guard/__pycache__/x.pyc", "tests/.gitignore",
        "tests/architecture/conftest.py", "tests/architecture/__pycache__/t.pyc", "other/__pycache__/o.pyc",
    ]
    listed = ["unlit.toml", "staged/.gitignore", "staged/a/b.txt"]
    committed = {".gitignore": "100644 a", "unlit.toml": "100644 b"}

    assert counted_ignored(ignored, listed, committed) == [
        "guard/.gitignore", "guard/planted.txt", "guard/__pycache__/x.pyc", "tests/.gitignore",
        "tests/architecture/conftest.py", "tests/architecture/__pycache__/t.pyc",
    ]
    assert counted_ignored(["staged/a/c.pyc"], listed, committed) == ["staged/a/c.pyc"]
    assert counted_ignored(["other/__pycache__/o.pyc"], [".gitignore"], committed) == []
