"""The role bundle one agent phase runs on: the bundle to load for it, and that bundle laid over with the prompt and
the model a repository wrote for the step."""

from collections.abc import Collection
from typing import Any

from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.roles import RoleBundle

BASE_ROLE = "reviewer"
"""The role whose bundle a step runs on when its own role is no bundle."""


def base_role(phase: AgentPhase, bundles: Collection[str]) -> str:
    """The name of the bundle `phase` runs on: `phase.role` when it is one of `bundles` or the phase has neither a
    `prompt` nor a `model`, else `BASE_ROLE`."""
    if phase.role in bundles or (phase.prompt is None and phase.model is None):
        return phase.role
    return BASE_ROLE


def phase_role(phase: AgentPhase, base: RoleBundle, default_harness: str) -> RoleBundle:
    """The bundle `phase` runs on, `base` being the bundle `base_role` names.

    With neither `phase.prompt` nor `phase.model`, it is `base` itself. Otherwise it is `base` named `phase.role`; with
    `phase.prompt` its `system` is the prompt and its `methodology` is empty; with `phase.model` its policy's
    `default_model` maps `default_harness` to that model, every other entry and every other policy field the base's.
    Every other field is the base's.
    """
    if phase.prompt is None and phase.model is None:
        return base
    update: dict[str, Any] = {"name": phase.role}
    if phase.prompt is not None:
        update["system"] = phase.prompt
        update["methodology"] = {}
    if phase.model is not None:
        models = {**base.policy.default_model, default_harness: phase.model}
        update["policy"] = base.policy.model_copy(update={"default_model": models})
    return base.model_copy(update=update)
