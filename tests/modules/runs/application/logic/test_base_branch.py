import pytest

from unlit.modules.runs.application.logic.base_branch import (
    CHECKED_OUT,
    LOCAL_BRANCHES,
    ORIGIN_HEAD,
    branch_probes,
    derived_names,
    listed_branches,
)


def test_the_git_commands_keep_their_arguments():
    assert (ORIGIN_HEAD, CHECKED_OUT, LOCAL_BRANCHES, branch_probes("m1/x")) == (
        ("symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD"),
        ("symbolic-ref", "--quiet", "--short", "HEAD"),
        ("for-each-ref", "--format=%(refname:short)", "refs/heads"),
        (
            ("rev-parse", "--verify", "--quiet", "refs/heads/m1/x"),
            ("rev-parse", "--verify", "--quiet", "refs/remotes/origin/m1/x"),
        ),
    )


@pytest.mark.parametrize("origin_head, checked_out, names", [
    pytest.param("origin/trunk\n", "feature\n", ("trunk", "feature", "master"), id="both"),
    pytest.param(None, "main\n", ("main", "master"), id="no-origin-head"),
    pytest.param(None, None, ("master",), id="detached"),
    pytest.param("", "  \n", ("master",), id="empty-answers"),
    pytest.param("origin/main", "main", ("main", "main", "master"), id="same-twice"),
    pytest.param("trunk", None, ("trunk", "master"), id="no-prefix"),
    pytest.param("  origin/trunk \n", " feature\t\n", ("trunk", "feature", "master"), id="padded"),
    pytest.param("origin/\n", None, ("master",), id="origin-only"),
])
def test_derived_names_take_origin_head_then_the_checked_out_branch_then_master(origin_head, checked_out, names):
    assert derived_names(origin_head, checked_out) == names


@pytest.mark.parametrize("stdout, branches", [
    pytest.param("develop\nmain\n", ("develop", "main"), id="two"),
    pytest.param(None, (), id="none-answered"),
    pytest.param("", (), id="empty"),
    pytest.param("\n", (), id="blank"),
    pytest.param("m1/task-x\n", ("m1/task-x",), id="slashed"),
    pytest.param("main", ("main",), id="no-trailing-newline"),
])
def test_listed_branches_are_the_lines_of_the_answer(stdout, branches):
    assert listed_branches(stdout) == branches
