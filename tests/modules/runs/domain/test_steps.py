import dataclasses

import pytest

from unlit.modules.runs.domain.steps import SuiteVerdict, TipMerge, WalkEnd


@pytest.mark.parametrize("value, same, field", [
    pytest.param(TipMerge(conflict=True, files=("a.py",), already_merged=False), TipMerge(True, False, ("a.py",)), "conflict",
                 id="a tip merge"),
    pytest.param(SuiteVerdict(kind="failed", detail="red"), SuiteVerdict("failed", "red"), "kind", id="a suite verdict"),
    pytest.param(WalkEnd(status="escalated", failed_phase="resolve", detail="gave up"), WalkEnd("escalated", "resolve", "gave up"),
                 "status", id="a walk end"),
])
def test_each_step_value_is_frozen_and_compares_by_value(value, same, field):
    assert value == same
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)


def test_the_defaults():
    assert (SuiteVerdict("verified").detail, WalkEnd("done").failed_phase, WalkEnd("done").detail) == ("", None, None)
