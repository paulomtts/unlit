import re

import pytest

from unlit.modules.workflow.application.logic.protected_paths import (
    PROFILE_FILE,
    changed_paths,
    prompt_paths,
    protected_entries,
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
