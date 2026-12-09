"""Unit: one line of a composed `task`, built from its phase, its plan table and its role bundle."""

from datetime import timedelta

import pytest

from unlit.modules.workflow.application.logic.brief import (
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    PROCESS_SAFETY_BLOCK,
)
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.application.logic.flow_lines import BUILT_IN_PROMPT, flow_line
from unlit.modules.workflow.domain.declaration import FlowLine
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1)
CODER = RoleBundle(
    name="coder",
    system="You write the code.\n",
    policy=POLICY,
    methodology={"tdd.md": "\nRed, then green.\n", "commits.md": "Commit often.\n"},
)
OWN = RoleBundle(name="security_review", system="Look for secrets in the diff.", policy=POLICY)


def run(**_: object) -> dict[str, object]:
    return {}


def agent(**changes: object) -> AgentPhase:
    fields: dict[str, object] = {"name": "implement", "role": "coder", "inputs": ("card", "branch"), "result": None}
    return AgentPhase(**(fields | changes))


def test_an_engine_step_is_its_step_word():
    blocking = flow_line(Step("worktree", run), {"name": "worktree", "step": "ensure_worktree"}, None)
    advisory = flow_line(
        Step("mark_done", run, best_effort=True), {"name": "mark_done", "step": "set_card_status"}, None
    )
    looping = flow_line(Step("recheck", run, on_fail=Goto("fix", 1)), {"name": "recheck", "step": "run_check"}, None)

    assert blocking == FlowLine("worktree", "engine", "ensure_worktree", None, None, None, (), True, None, (), None)
    assert (advisory.kind, advisory.does, advisory.blocks) == ("engine", "set_card_status", False)
    assert (looping.does, looping.on_fail) == ("run_check", "fix")


def test_a_command_step_joins_its_commands():
    table = {"name": "lint", "step": "run_commands", "args": {"step_commands": ["a", "b"]}, "best_effort": True}

    line = flow_line(Step("lint", run, args={"step_commands": ("a", "b")}, best_effort=True), table, None)

    assert line == FlowLine("lint", "command", "a && b", None, None, None, (), False, None, (), None)


def test_a_built_in_agent_step_is_built_in():
    line = flow_line(agent(), {"name": "implement", "role": "coder"}, CODER)

    assert (line.kind, line.does, line.prompt, line.model, line.inputs, line.blocks, line.on_fail, line.notes) == (
        "agent", "coder", BUILT_IN_PROMPT, None, ("card", "branch"), True, None, ())
    assert line.text == (
        "You write the code.\n\n"
        + PROCESS_SAFETY_BLOCK + "\n\n"
        + METHODOLOGY_HEADING_PREFIX + "tdd.md\nRed, then green.\n\n"
        + METHODOLOGY_HEADING_PREFIX + "commits.md\nCommit often.\n"
    )


def test_an_own_prompt_replaces_the_system_text_and_the_notes_follow():
    phase = agent(name="security_review", role="security_review", prompt="Look for secrets in the diff.",
                  notes=("one_shot",), on_fail=Goto("implement", 1), model="opus")
    table = {"name": "security_review", "role": "security_review",
             "prompt": {"path": ".unlit/prompts/security.md", "text": "Look for secrets in the diff."}}

    line = flow_line(phase, table, OWN)

    assert (line.prompt, line.model, line.on_fail, line.notes) == (
        ".unlit/prompts/security.md", "opus", "implement", ("one_shot",))
    assert line.text == (
        "Look for secrets in the diff.\n\n" + PROCESS_SAFETY_BLOCK + "\n\n" + engine_notes(("one_shot",)) + "\n"
    )
    assert METHODOLOGY_HEADING_PREFIX not in line.text


def test_instructions_sit_after_the_methodology():
    line = flow_line(agent(instructions="\nRun the linter first.\n"), {"name": "implement", "role": "coder"}, CODER)

    assert line.text.endswith(
        METHODOLOGY_HEADING_PREFIX + "commits.md\nCommit often.\n\n" + INSTRUCTIONS_HEADING + "\nRun the linter first.\n"
    )


def test_blank_instructions_and_a_newline_only_system_are_left_out():
    blank = RoleBundle(name="coder", system="\n\n", policy=POLICY)

    line = flow_line(agent(instructions="  \n"), {"name": "implement", "role": "coder"}, blank)

    assert line.text == PROCESS_SAFETY_BLOCK + "\n"


@pytest.mark.parametrize("limit, minutes", [
    pytest.param(timedelta(minutes=45), 45.0, id="45 minutes"),
    pytest.param(timedelta(seconds=90), 1.5, id="a minute and a half"),
    pytest.param(None, None, id="no limit"),
])
def test_minutes_is_the_limit(limit, minutes):
    assert flow_line(agent(limit=limit), {"name": "implement", "role": "coder"}, CODER).minutes == minutes


def test_an_advisory_agent_step_does_not_block():
    assert flow_line(agent(blocks=False), {"name": "implement", "role": "coder"}, CODER).blocks is False


def test_an_agent_step_needs_its_role():
    with pytest.raises(ValueError, match="the agent phase 'implement' needs its role bundle"):
        flow_line(agent(), {"name": "implement", "role": "coder"}, None)
