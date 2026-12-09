"""One line of a composed `task`: what a phase does, read from the phase, its table in the flow's plan and the role
bundle it runs on."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.brief import standing_text
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.domain.declaration import FlowLine
from unlit.modules.workflow.domain.phases import AgentPhase, Step
from unlit.modules.workflow.domain.roles import RoleBundle

BUILT_IN_PROMPT = "built-in"
"""The `prompt` of an agent phase whose table holds no repository prompt."""

COMMAND_STEP = "run_commands"
"""The step word of an own command step."""


def flow_line(phase: Step | AgentPhase, table: Mapping[str, Any], role: RoleBundle | None) -> FlowLine:
    """The line of `phase`, `table` being its table in the flow's plan and `role` the bundle it runs on (`None` for a
    step).

    An agent phase is `agent`, does its role, has the table's `prompt["path"]` or `BUILT_IN_PROMPT`, its model, its
    limit in minutes, its inputs, `blocks`, `on_fail`, notes, and the `standing_text` of `role`, its instructions and
    its engine notes. A step whose table's `step` is `COMMAND_STEP` is `command` and does the table's
    `args.step_commands` joined by `" && "`; any other step is `engine` and does the table's `step`. A step blocks
    unless it is best effort. An agent phase with no `role` raises `ValueError`."""
    on_fail = None if phase.on_fail is None else phase.on_fail.phase
    if isinstance(phase, AgentPhase):
        if role is None:
            raise ValueError(f"the agent phase {phase.name!r} needs its role bundle")
        prompt = table.get("prompt")
        return FlowLine(
            name=phase.name,
            kind="agent",
            does=phase.role,
            prompt=str(prompt["path"]) if isinstance(prompt, Mapping) else BUILT_IN_PROMPT,
            model=phase.model,
            minutes=None if phase.limit is None else phase.limit.total_seconds() / 60,
            inputs=tuple(phase.inputs),
            blocks=phase.blocks,
            on_fail=on_fail,
            notes=tuple(phase.notes),
            text=standing_text(role, phase.instructions, engine_notes(phase.notes)),
        )
    word = str(table["step"])
    if word == COMMAND_STEP:
        kind, does = "command", " && ".join(str(command) for command in table["args"]["step_commands"])
    else:
        kind, does = "engine", word
    return FlowLine(phase.name, kind, does, None, None, None, (), not phase.best_effort, on_fail, (), None)
