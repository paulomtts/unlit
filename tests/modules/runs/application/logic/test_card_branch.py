from pathlib import Path

import pytest

from unlit.modules.runs.application.logic.card_branch import (
    holds_other_work,
    is_stack_branch,
    lacks_base,
    stacked_under,
)


@pytest.mark.parametrize("name, stacks", [
    pytest.param("m9/task-add-greet-c8b626c6", True, id="a card's branch"),
    pytest.param("m9/base-0bc70b16", True, id="a merged base"),
    pytest.param("m9-integrate", True, id="an integrate branch"),
    pytest.param("m9-s2/task-x-1", True, id="a board run's card"),
    pytest.param("main", False, id="main"),
    pytest.param("dev", False, id="dev"),
    pytest.param("task-x", False, id="no prefix"),
    pytest.param("feature/tasks", False, id="another folder"),
])
def test_is_stack_branch(name, stacks):
    assert is_stack_branch(name) is stacks


def test_stacked_under_keeps_the_other_stack_branches_in_order():
    listing = "".join(f"refs/heads/{name}\n" for name in ("m9/task-a", "backup", "m9/task-b", "m9/task-c", "m9/base-s"))

    assert stacked_under(listing, "m9/task-c", "m9/base-s") == ["m9/task-a", "m9/task-b"]


def test_the_refusal_of_a_stacked_branch_names_the_base_to_run_on():
    message = holds_other_work("m9/task-c", "main", "m9/task-b", ["m9/task-a", "m9/task-b"])

    assert (message.startswith("branch m9/task-c already holds the commits of m9/task-a, m9/task-b"),
            "`--base-branch m9/task-b`" in message) == (True, True)


def test_the_refusal_of_a_branch_lacking_its_base_says_how_to_bring_it_in_or_set_the_branch_aside():
    message = lacks_base("m9/task-c", "m9/task-b", Path("/w/wt"))

    assert [command in message for command in (
        "`git -C /w/wt merge m9/task-b`", "`git worktree remove /w/wt`", "`git branch -m m9/task-c m9/task-c-old`",
    )] == [True, True, True]
