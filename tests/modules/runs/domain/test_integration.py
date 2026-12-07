import dataclasses
from pathlib import Path

import pytest

from unlit.modules.runs.domain.integration import (
    INTEGRATE_PHASE,
    INTEGRATE_STORY_ID,
    INTEGRATE_STORY_TITLE,
    IntegrateEscalation,
    IntegrateSuccess,
)

WT = Path("/w/repo/.claude/worktrees/m7-integrate")


def test_the_integrate_story_and_phase_are_named_integrate():
    assert (INTEGRATE_STORY_ID, INTEGRATE_STORY_TITLE, INTEGRATE_PHASE) == ("integrate", "Integrate", "integrate")


@pytest.mark.parametrize("value, names, values, field", [
    pytest.param(IntegrateSuccess("m7-integrate", WT, ("a", "b"), ("b",)), ["branch", "worktree", "merged", "resolved"],
                 ("m7-integrate", WT, ("a", "b"), ("b",)), "branch", id="a success"),
    pytest.param(IntegrateEscalation("b", ("src/app.py",), "the resolver gave up"), ["story", "files", "detail", "phase"],
                 ("b", ("src/app.py",), "the resolver gave up", "integrate"), "detail",
                 id="an escalation whose phase defaults to integrate"),
    pytest.param(IntegrateEscalation(None, (), "red", "other"), ["story", "files", "detail", "phase"],
                 (None, (), "red", "other"), "story", id="an escalation of the final verification names no story"),
])
def test_each_outcome_keeps_its_fields_in_order_and_is_frozen(value, names, values, field):
    assert ([each.name for each in dataclasses.fields(value)], dataclasses.astuple(value)) == (names, values)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(value, field, None)
