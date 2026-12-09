"""Integration: the run's `task` explained line by line, through the controller over the fakes."""

from pathlib import Path

import pytest

from tests.modules.workflow.application.helpers import walk_parts
from tests.modules.workflow.application.services.declared_workflows import bundle, declared, role_files
from unlit.modules.workflow.application.logic.brief import PROCESS_SAFETY_BLOCK
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.contract import (
    DeclarationProblem,
    ExplainTask,
    FlowLine,
    LeftOut,
    TaskEditsRefused,
    TaskExplained,
)
from unlit.modules.workflow.domain.errors import RoleBundleError

TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
TASK_NAMES = ("worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
              "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done")
SECURITY_TEXT = "Look for secrets in the diff."
OWNERS = {
    "steps": ["explore", "implement", "security_review"],
    "step": {"security_review": {"prompt": {"path": ".unlit/prompts/security.md", "text": SECURITY_TEXT},
                                 "blocks": True, "on_fail": "implement"}},
}
OWN_INPUTS = ("card", "parent_story", "branch", "base_branch", "feedback")


def standing(*parts: str) -> str:
    """`parts` as a brief joins them: each stripped of newlines at both ends, one blank line between, one newline at
    the end."""
    return "\n\n".join(part.strip("\n") for part in parts) + "\n"


def engine(name: str, does: str, blocks: bool = True) -> FlowLine:
    return FlowLine(name, "engine", does, None, None, None, (), blocks, None, (), None)


def explained(**fields: object) -> TaskExplained:
    return walk_parts().controller.explain_task(ExplainTask(**fields))


def test_the_owners_flow_line_for_line():
    answer = explained(task_edits=OWNERS)

    assert answer == TaskExplained(
        flow=(
            engine("worktree", "ensure_worktree"),
            FlowLine("explore", "agent", "explorer", "built-in", None, None,
                     ("card", "parent_story", "repo_docs", "verification"), True, None, (),
                     standing(bundle("explorer").system, PROCESS_SAFETY_BLOCK)),
            engine("mark_in_progress", "set_card_status", blocks=False),
            FlowLine("implement", "agent", "coder", "built-in", None, None, OWN_INPUTS, True, None,
                     ("no_plan", "no_spec", "no_plan_hash"),
                     standing(bundle("coder").system, PROCESS_SAFETY_BLOCK,
                              engine_notes(("no_plan", "no_spec", "no_plan_hash")))),
            FlowLine("security_review", "agent", "security_review", ".unlit/prompts/security.md", None, None,
                     OWN_INPUTS, True, "implement", ("one_shot",),
                     standing(SECURITY_TEXT, PROCESS_SAFETY_BLOCK, engine_notes(("one_shot",)))),
            engine("verify", "run_suite"),
            engine("mark_done", "set_card_status", blocks=False),
        ),
        left_out=(),
        warnings=(),
        digest=declared().service.task(None, OWNERS).digest(),
    )
    assert "## Engine notes" in answer.flow[4].text


def test_the_built_in_flow_is_fourteen_lines():
    answer = explained()

    agents = [line for line in answer.flow if line.kind == "agent"]
    assert tuple(line.name for line in answer.flow) == TASK_NAMES
    assert (answer.left_out, answer.warnings, answer.digest) == ((), (), TASK_DIGEST)
    assert [(line.prompt, line.notes) for line in agents] == [("built-in", ())] * 7
    assert all(line.text == standing(bundle(line.does).system, PROCESS_SAFETY_BLOCK) for line in agents)
    assert all(line.text.startswith(role_files().load(line.does).system) for line in agents)
    assert [line.does for line in answer.flow if line.kind == "engine"] == [
        "ensure_worktree", "set_card_status", "find_validated_plan", "mark_validated", "commit_documents", "run_suite",
        "set_card_status"]


def test_a_checked_explain_is_seventeen_lines():
    answer = explained(max_fixes=2)

    names = tuple(line.name for line in answer.flow)
    lines = {line.name: line for line in answer.flow}
    assert names == TASK_NAMES[:12] + ("check", "fix", "recheck") + TASK_NAMES[12:]
    assert (lines["check"].kind, lines["check"].does) == ("engine", "run_check")
    assert (lines["fix"].kind, lines["fix"].does, lines["fix"].prompt) == ("agent", "fixer", "built-in")
    assert (lines["recheck"].does, lines["recheck"].on_fail) == ("run_check", "fix")
    assert answer.digest == declared().service.task(2).digest()


def test_what_the_flow_leaves_out_and_warns():
    answer = explained(task_edits={"remove": ["spec", "plan"], "verify": False})

    assert tuple(line.name for line in answer.flow) == (
        "worktree", "explore", "mark_in_progress", "implement", "review", "mark_done")
    assert answer.left_out == (LeftOut("validate_spec", "spec"), LeftOut("validate_plan", "plan"))
    assert answer.warnings == ("no verification: this flow has no verify step, so no suite runs on a subtask",)


def test_an_own_command_step_is_its_commands():
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement", "blocks": False}}}

    lines = {line.name: line for line in explained(task_edits=edits).flow}

    assert lines["lint"] == FlowLine("lint", "command", "ruff check && ty check", None, None, None, (), False, None, (),
                                     None)


def test_a_built_in_step_with_a_model_and_a_limit_shows_them():
    edits = {"step": {"implement": {"model": "opus", "timeout_minutes": 45}}}

    line = {line.name: line for line in explained(task_edits=edits).flow}["implement"]

    assert (line.does, line.model, line.minutes, line.prompt) == ("coder", "opus", 45.0, "built-in")
    assert line.text == standing(bundle("coder").system, PROCESS_SAFETY_BLOCK)


REFUSED = [
    pytest.param({"steps": ["validate_plan"]}, ExplainTask(task_edits={"steps": ["validate_plan"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'validate_plan' needs the step 'plan' before it"),)),
                 id="a flow missing a needed step is refused"),
    pytest.param({"steps": ["worktree"]}, ExplainTask(2, {"steps": ["worktree"]}),
                 TaskEditsRefused((DeclarationProblem("steps[0]", "'worktree' is placed by the engine and is not written"),)),
                 id="a checked flow writing an engine step is refused"),
]


@pytest.mark.parametrize("given, when, then", REFUSED)
def test_a_flow_that_does_not_resolve_is_refused(given, when, then):
    assert walk_parts().controller.explain_task(when) == then


def test_a_role_that_does_not_load_with_no_flow_propagates():
    broken = RoleBundleError("system.md is empty", role="coder", path=Path("coder/system.md"))
    walk = walk_parts(workflows=declared(role_files(coder=broken)).service)

    with pytest.raises(RoleBundleError):
        walk.controller.explain_task(ExplainTask())
