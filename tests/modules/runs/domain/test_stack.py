import dataclasses

import pytest

from unlit.modules.runs.domain.stack import RootPlan


def test_a_root_plan_is_frozen_and_compares_by_value():
    root = RootPlan(kind="base", branch="main", blockers=())
    assert root == RootPlan("base", "main", ())
    with pytest.raises(dataclasses.FrozenInstanceError):
        root.branch = "other"
