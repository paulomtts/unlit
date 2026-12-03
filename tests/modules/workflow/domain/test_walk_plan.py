"""Unit: what the engine is handed to walk one subtask."""

import dataclasses

import pytest

from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.walk_plan import WalkPlan


def an_hour(name: str) -> float:
    return 3600.0


def test_a_walk_plan_holds_what_it_was_given():
    deps = RunDeps(workflow=None, store=None, story_id="b4c2c86a", subtask=None, agent_runner=None, clock=lambda: None)
    saved = {"name": "run-0:card-1"}

    plan = WalkPlan(deps, {"card": "card-1"}, "run-1:card-1", saved, "run-0:card-1", an_hour)

    assert (plan.deps, plan.binding, plan.agent_name, plan.saved_agent, plan.stale_name, plan.launcher_timeout) == (
        deps, {"card": "card-1"}, "run-1:card-1", saved, "run-0:card-1", an_hour)
    with pytest.raises(dataclasses.FrozenInstanceError):
        plan.agent_name = "run-2:card-1"
