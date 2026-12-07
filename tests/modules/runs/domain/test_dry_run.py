import dataclasses

import pytest

from unlit.modules.runs.domain.dry_run import DryRunPlan


def test_a_dry_run_plan_is_a_frozen_dataclass_of_levels_then_integrate():
    plan = DryRunPlan(levels=[{"level": 0}], integrate={"branch": "m3-integrate"})
    assert dataclasses.is_dataclass(DryRunPlan)
    assert [field.name for field in dataclasses.fields(DryRunPlan)] == ["levels", "integrate"]
    assert plan == DryRunPlan(levels=[{"level": 0}], integrate={"branch": "m3-integrate"})
    with pytest.raises(dataclasses.FrozenInstanceError):
        plan.levels = []
