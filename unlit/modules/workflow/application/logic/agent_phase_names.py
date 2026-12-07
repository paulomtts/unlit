from unlit.modules.workflow.domain.phases import AgentPhase, Workflow


def agent_phase_names(*workflows: Workflow) -> tuple[str, ...]:
    """The names of the `AgentPhase`s of `workflows`, in declared order across them, each once; a `Step` is never
    named, and no workflow gives `()`."""
    return tuple(dict.fromkeys(
        phase.name for workflow in workflows for phase in workflow.phases if isinstance(phase, AgentPhase)
    ))
