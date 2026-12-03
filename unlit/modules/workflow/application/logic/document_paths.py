"""The document paths a subtask's phases read, from the workflow's `writes:` templates and the card."""

from unlit.kernel.logic.task_stem import task_stem
from unlit.modules.workflow.application.logic.writes_path import expand_writes
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Workflow

_DOCUMENT_INPUTS = {"spec_path": "spec", "plan_path": "plan"}
"""The phase, by name, whose `writes:` template each document-path input is taken from."""


def document_paths(workflow: Workflow, card: Card | None) -> dict[str, str]:
    """`spec_path` and `plan_path`, each only when an agent phase of `workflow` declares it as an input.

    A path is the `writes:` template of the agent phase named `spec` (for `spec_path`) or `plan` (for `plan_path`),
    expanded with the card's task stem. It is computed once for the whole subtask, whether or not that phase runs. A
    workflow declaring neither gives `{}` and does not read `card`. The inputs are resolved in sorted order. An input
    whose phase is missing, is a step, or has no `writes:` raises `EngineError` with its `parameter` and no `phase`;
    a `card` of `None` then raises `EngineError` with the writing `phase` and the `parameter`. The `EngineError` of a
    template that cannot be expanded, and the `ValueError` of a card whose id is not a card id, propagate.
    """
    declared = {
        name
        for phase in workflow.phases
        if isinstance(phase, AgentPhase)
        for name in phase.inputs
        if name in _DOCUMENT_INPUTS
    }
    paths: dict[str, str] = {}
    for name in sorted(declared):
        phase_name, writes = _writing_phase(workflow, _DOCUMENT_INPUTS[name], name)
        if card is None:
            raise EngineError(
                f"is declared as an input, but no card was supplied to expand {writes!r} "
                "(the stem comes from the card's id and title)",
                phase=phase_name,
                parameter=name,
            )
        paths[name] = expand_writes(writes, task_stem(card), phase=phase_name, input_name=name)
    return paths


def _writing_phase(workflow: Workflow, phase_name: str, input_name: str) -> tuple[str, str]:
    found = next((phase for phase in workflow.phases if phase.name == phase_name), None)
    if not isinstance(found, AgentPhase) or found.writes is None:
        raise EngineError(
            f"is declared as an input, but this workflow has no agent phase named {phase_name!r} with a `writes:` "
            f"template to take the path from (phases: {', '.join(workflow.phase_names)})",
            parameter=input_name,
        )
    return found.name, found.writes
