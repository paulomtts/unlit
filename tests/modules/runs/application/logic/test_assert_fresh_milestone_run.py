import pytest

from unlit.modules.runs.application.logic.assert_fresh_milestone_run import assert_fresh_milestone_run

GIVEN = {"milestone": "m3", "base_branch": "main", "branch_prefix": "m3", "max_concurrent": 1}
MISSING = "a fresh milestone run needs a milestone, a base branch and a branch prefix"


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="bound-zero"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="bound-negative"),
    pytest.param({"milestone": None}, MISSING, id="no-milestone"),
    pytest.param({"base_branch": None}, MISSING, id="no-base"),
    pytest.param({"branch_prefix": None}, MISSING, id="no-prefix"),
    pytest.param({"max_concurrent": 0, "milestone": None}, "max_concurrent must be at least 1, got 0",
                 id="the-bound-first"),
])
def test_a_bad_fresh_milestone_run_is_refused(overrides, message):
    given = {**GIVEN, **overrides}
    milestone = given.pop("milestone")

    with pytest.raises(ValueError, match="max_concurrent|a fresh milestone run") as caught:
        assert_fresh_milestone_run(milestone, **given)

    assert str(caught.value) == message


def test_good_arguments_pass():
    given = dict(GIVEN)
    milestone = given.pop("milestone")

    assert assert_fresh_milestone_run(milestone, **given) is None
