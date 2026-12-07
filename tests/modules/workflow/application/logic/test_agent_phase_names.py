from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow


def agent(name: str) -> AgentPhase:
    return AgentPhase(name, role="coder", inputs=(), result=None)


FIRST = Workflow("first", (Step("worktree", run=len), agent("plan"), agent("implement"), Step("verify", run=len)))
SECOND = Workflow("second", (agent("implement"), agent("resolve")))


def test_agent_phase_names_are_the_agent_phases_in_declared_order_each_once():
    assert (agent_phase_names(FIRST), agent_phase_names(FIRST, SECOND), agent_phase_names(FIRST, FIRST), agent_phase_names()) == (
        ("plan", "implement"), ("plan", "implement", "resolve"), ("plan", "implement"), (),
    )
