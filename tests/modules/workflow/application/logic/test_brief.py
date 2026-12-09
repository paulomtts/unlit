import json
import re
from pathlib import Path
from typing import Any

import pytest

from unlit.modules.workflow.application.logic.brief import (
    FEEDBACK_HEADING,
    INSTRUCTIONS_HEADING,
    METHODOLOGY_HEADING_PREFIX,
    PROCESS_SAFETY_BLOCK,
    RESULT_HEADING,
    compose_brief,
    standing_text,
)
from unlit.modules.workflow.application.logic.prompt import render_prompt
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)
from unlit.modules.workflow.domain.roles import Policy, RoleBundle

POLICY = Policy(allowed_tools=["Read", "Edit"], default_model={"claude": "sonnet"}, max_attempts=2)
CODER_SYSTEM = "# Coder\n\nYou execute an implementation plan under strict TDD.\n"
TDD_BODY = "# Test-driven development\n\n## Red\n\nWrite the failing test.\n"
PLANS_BODY = "# Writing plans\n\nBite-sized steps, real code in every step.\n"
PLAN_HASH = "9f3a12bc"
FEEDBACK = "The verify step failed: two tests error on a missing fixture."
RESULT_PATH = "/var/unlit/runs/r1/card/implement.1/result.json"
PHASE_LINE = re.compile(r"^# phase: ", re.M)

CONTEXT: dict[str, Any] = {
    "branch": "m1/task-968fba15",
    "base": "m1/story-base",
    "docs_commit": {"plan_hash": PLAN_HASH},
}


class StandInResult:
    @classmethod
    def model_json_schema(cls) -> dict[str, Any]:
        return {
            "properties": {
                "summary": {"title": "Summary", "type": "string"},
                "files": {"default": [], "items": {"type": "string"}, "title": "Files", "type": "array"},
            },
            "required": ["summary"],
            "title": "StandInResult",
            "type": "object",
        }


class UnicodeResult:
    @classmethod
    def model_json_schema(cls) -> dict[str, Any]:
        return {
            "properties": {"summary": {"description": "the finding — in one line", "title": "Summary", "type": "string"}},
            "required": ["summary"],
            "title": "UnicodeResult",
            "type": "object",
        }


def role(name: str = "coder", *, system: str = CODER_SYSTEM, methodology: dict[str, str] | None = None) -> RoleBundle:
    return RoleBundle(name=name, system=system, policy=POLICY, methodology=dict(methodology or {}))


def rendered(inputs: tuple[str, ...] = ("branch", "base_branch")) -> RenderedPrompt:
    return render_prompt(AgentPhase(name="implement", role="coder", inputs=inputs, result=None), CONTEXT)


def fenced_json(brief: str) -> dict[str, Any]:
    return json.loads(brief.split("```json\n", 1)[1].split("\n```", 1)[0])


def contract_refusal(**contract: Any) -> EngineError:
    with pytest.raises(EngineError) as caught:
        compose_brief(role(), rendered(), **contract)
    return caught.value


def test_the_headings_are_fixed():
    assert (FEEDBACK_HEADING, METHODOLOGY_HEADING_PREFIX, RESULT_HEADING) == (
        "## feedback on the previous attempt",
        "## methodology: ",
        "## Result contract",
    )


def test_the_brief_orders_system_then_methodology_then_the_rendered_prompt():
    brief = compose_brief(role(methodology={"test-driven-development.md": TDD_BODY, "writing-plans.md": PLANS_BODY}), rendered())

    positions = [
        brief.index("# Coder"),
        brief.index("## methodology: test-driven-development.md"),
        brief.index("## methodology: writing-plans.md"),
        brief.index("# phase: implement"),
    ]
    assert positions == sorted(set(positions))


def test_each_methodology_file_gets_its_own_heading_and_a_verbatim_body():
    brief = compose_brief(role(methodology={"test-driven-development.md": TDD_BODY, "writing-plans.md": PLANS_BODY}), rendered())

    assert "## methodology: test-driven-development.md\n" + TDD_BODY.strip("\n") in brief
    assert "## methodology: writing-plans.md\n" + PLANS_BODY.strip("\n") in brief


def test_a_role_with_no_methodology_puts_the_rendered_prompt_after_system_and_the_process_safety_block():
    brief = compose_brief(role("reviewer", system="# Reviewer\n\nYou review finished work.\n"), rendered())

    assert METHODOLOGY_HEADING_PREFIX not in brief
    assert brief.startswith("# Reviewer\n\nYou review finished work.\n\n" + PROCESS_SAFETY_BLOCK + "\n\n# phase: implement\n")


def test_the_brief_carries_the_rendered_text_verbatim_and_ends_in_one_newline():
    prompt = rendered()

    brief = compose_brief(role(), prompt)

    assert prompt.text.strip("\n") in brief
    assert brief.endswith("\n")
    assert not brief.endswith("\n\n")


def test_two_roles_produce_different_briefs_from_the_same_rendered_prompt():
    prompt = rendered()

    coder_brief = compose_brief(role(methodology={"test-driven-development.md": TDD_BODY}), prompt)
    critic_brief = compose_brief(role("spec_critic", system="# Spec critic\n\nYou adversarially review.\n"), prompt)

    assert ("# Coder" in coder_brief, "# Spec critic" in coder_brief) == (True, False)
    assert ("# Coder" in critic_brief, "# Spec critic" in critic_brief) == (False, True)


def test_composing_twice_is_byte_identical():
    bundle = role(methodology={"writing-plans.md": PLANS_BODY})
    prompt = rendered()

    assert compose_brief(bundle, prompt) == compose_brief(bundle, prompt)


@pytest.mark.parametrize("system", [
    pytest.param("# Coder\n\nDo the work.\n\n\n\n", id="trailing blank lines in the system text collapse to one separator"),
    pytest.param("# Coder\n\nDo the work.", id="a system text with no trailing newline still gets one blank line"),
])
def test_the_system_text_is_followed_by_one_blank_line(system):
    brief = compose_brief(role(system=system), rendered())

    assert brief.startswith("# Coder\n\nDo the work.\n\n" + PROCESS_SAFETY_BLOCK + "\n\n")


def test_a_methodology_body_keeps_its_own_headings_and_interior_blank_lines():
    body = "# Writing plans\n\n## Step one\n\nWrite the test.\n\n## Step two\n\nRun it.\n"

    brief = compose_brief(role(methodology={"writing-plans.md": body}), rendered())

    assert "## methodology: writing-plans.md\n" + body.strip("\n") in brief


def test_the_process_safety_block_starts_with_its_heading_and_has_no_edge_newlines():
    assert PROCESS_SAFETY_BLOCK.startswith("## Process safety\n")
    assert PROCESS_SAFETY_BLOCK == PROCESS_SAFETY_BLOCK.strip("\n")
    assert len(PROCESS_SAFETY_BLOCK.splitlines()) == 8


@pytest.mark.parametrize("literal", [
    pytest.param("`pkill -f`", id="pkill -f is forbidden"),
    pytest.param("`pkill` by name", id="pkill by name is forbidden"),
    pytest.param("`killall`", id="killall is forbidden"),
    pytest.param("`kill -1`", id="kill -1 is forbidden"),
    pytest.param("`kill` with a pattern", id="kill with a pattern is forbidden"),
    pytest.param("`timeout`", id="timeout is the safe alternative"),
    pytest.param("PID", id="a PID is named"),
    pytest.param("started", id="a PID the agent started"),
    pytest.param("recorded", id="a PID the agent recorded"),
])
def test_the_process_safety_block_names_every_forbidden_kill_and_the_safe_alternatives(literal):
    assert literal in PROCESS_SAFETY_BLOCK


@pytest.mark.parametrize("needle", [
    pytest.param(RESULT_HEADING, id="the block holds no result heading"),
    pytest.param("```json", id="the block holds no json fence"),
    pytest.param(METHODOLOGY_HEADING_PREFIX, id="the block holds no methodology heading"),
    pytest.param(FEEDBACK_HEADING, id="the block holds no feedback heading"),
    pytest.param("${", id="the block holds no template placeholder"),
])
def test_the_process_safety_block_cannot_be_mistaken_for_brief_structure(needle):
    assert needle not in PROCESS_SAFETY_BLOCK


def test_no_line_of_the_process_safety_block_is_a_phase_or_role_header():
    assert [line for line in PROCESS_SAFETY_BLOCK.splitlines() if line.startswith(("# phase:", "# role:"))] == []


@pytest.mark.parametrize("bundle, after", [
    pytest.param(role("reviewer", system="# Reviewer\n\nYou review finished work.\n"), "\n\n# phase: implement\n",
                 id="without methodology the block is followed by the rendered prompt"),
    pytest.param(role(methodology={"test-driven-development.md": TDD_BODY, "writing-plans.md": PLANS_BODY}),
                 "\n\n## methodology: test-driven-development.md\n",
                 id="with two methodology files the block is followed by the first"),
    pytest.param(role("planner", system="# Planner\n\nFollow the `## methodology: writing-plans.md` section exactly.\n",
                      methodology={"writing-plans.md": PLANS_BODY}),
                 "\n\n## methodology: writing-plans.md\n",
                 id="a system text mentioning its methodology heading inline still puts the block before the methodology"),
])
def test_a_brief_carries_the_process_safety_block_once_in_its_place(bundle, after):
    prompt = rendered()
    system = bundle.system.strip("\n")

    brief = compose_brief(bundle, prompt)

    assert brief.count(PROCESS_SAFETY_BLOCK) == 1
    assert brief.index(system) == 0
    assert 0 < brief.index(PROCESS_SAFETY_BLOCK) < brief.index(prompt.text.strip("\n"))
    assert brief.index(PROCESS_SAFETY_BLOCK) + len(PROCESS_SAFETY_BLOCK) == brief.index(after, len(system))
    assert len(PHASE_LINE.findall(brief)) == 1
    assert brief == compose_brief(bundle, prompt)


def test_the_process_safety_block_sits_between_system_and_methodology():
    brief = compose_brief(role(methodology={"test-driven-development.md": TDD_BODY, "writing-plans.md": PLANS_BODY}), rendered())

    positions = [
        brief.index("# Coder"),
        brief.index(PROCESS_SAFETY_BLOCK),
        brief.index("## methodology: test-driven-development.md"),
        brief.index("# phase: implement"),
    ]
    assert positions == sorted(set(positions))


def test_the_process_safety_block_is_present_without_methodology_contract_or_feedback():
    system = "# Reviewer\n\nYou review finished work."

    brief = compose_brief(role("reviewer", system=system), rendered())

    assert brief.startswith(system + "\n\n" + PROCESS_SAFETY_BLOCK + "\n\n# phase: implement\n")
    assert brief.count(PROCESS_SAFETY_BLOCK) == 1


@pytest.mark.parametrize("system", [
    pytest.param("\n", id="a one newline system text is left out"),
    pytest.param("\n\n", id="a two newline system text is left out"),
])
def test_an_empty_system_text_brief_starts_with_the_process_safety_block(system):
    brief = compose_brief(role(system=system), rendered())

    assert brief.startswith(PROCESS_SAFETY_BLOCK + "\n\n# phase: implement\n")
    assert brief.count(PROCESS_SAFETY_BLOCK) == 1


def test_the_plan_hash_section_survives_composition():
    brief = compose_brief(role(), rendered(("branch", "base_branch", "plan_hash")))

    assert f"\n## plan_hash\n{PLAN_HASH}\n" in brief


def test_the_contract_states_the_absolute_path_and_embeds_the_real_schema():
    brief = compose_brief(role(), rendered(), result_path=Path(RESULT_PATH), result_model=StandInResult)

    assert "\n## Result contract\n" in brief
    assert f"\n\n{RESULT_PATH}\n\n" in brief
    assert fenced_json(brief) == StandInResult.model_json_schema()


def test_the_contract_is_the_exact_text():
    brief = compose_brief(role(), rendered(), result_path=RESULT_PATH, result_model=StandInResult)

    assert brief.endswith(
        "## Result contract\n"
        "When you are done, write your result as valid JSON to exactly this path:\n"
        "\n"
        f"{RESULT_PATH}\n"
        "\n"
        "That path is deliberately outside the worktree you are working in. Do not create the file inside the worktree, "
        "and do not write it anywhere else -- nothing else is read as your result.\n"
        "\n"
        "The JSON must validate against this schema:\n"
        "\n"
        "```json\n"
        f"{json.dumps(StandInResult.model_json_schema(), indent=2, ensure_ascii=False)}\n"
        "```\n"
    )


def test_the_spec_authors_contract_names_its_path_and_embeds_the_real_schema():
    result_path = "/var/unlit/runs/r1/card/spec.1/result.json"

    brief = compose_brief(role("spec_author"), rendered(), result_path=Path(result_path), result_model=SpecResult)

    assert result_path in brief
    assert fenced_json(brief) == SpecResult.model_json_schema()
    assert set(fenced_json(brief)["properties"]) == {"path", "note"}


@pytest.mark.parametrize("model", [
    pytest.param(CriticResult, id="the critic result embeds its own schema"),
    pytest.param(ExploreResult, id="the explore result embeds its own schema"),
    pytest.param(ImplementResult, id="the implement result embeds its own schema"),
    pytest.param(PlanResult, id="the plan result embeds its own schema"),
    pytest.param(ResolveResult, id="the resolve result embeds its own schema"),
    pytest.param(ReviewResult, id="the review result embeds its own schema"),
    pytest.param(SpecResult, id="the spec result embeds its own schema"),
])
def test_every_shipped_result_model_embeds_its_own_schema_in_the_contract(model):
    result_path = f"/var/unlit/runs/r1/card/{model.__name__}.1/result.json"

    brief = compose_brief(role(), rendered(), result_path=Path(result_path), result_model=model)

    assert result_path in brief
    assert fenced_json(brief) == model.model_json_schema()


def test_the_contract_says_write_valid_json_and_stay_out_of_the_worktree():
    brief = compose_brief(role(), rendered(), result_path=Path(RESULT_PATH), result_model=StandInResult)

    contract = brief.split(RESULT_HEADING, 1)[1]
    assert "valid JSON" in contract
    assert "outside the worktree" in contract


def test_the_contract_lands_after_the_rendered_prompt():
    brief = compose_brief(
        role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), result_path=Path("/runs/r1/implement.1/result.json"),
        result_model=StandInResult,
    )

    assert brief.index("# phase: implement") < brief.index(RESULT_HEADING)


def test_a_phase_with_no_result_gets_no_contract_section():
    brief = compose_brief(role(), rendered())

    assert RESULT_HEADING not in brief
    assert "```json" not in brief


def test_a_result_path_given_as_a_string_is_accepted_and_rendered():
    brief = compose_brief(role(), rendered(), result_path="/runs/r1/implement.1/result.json", result_model=StandInResult)

    assert "\n\n/runs/r1/implement.1/result.json\n\n" in brief


def test_a_schema_with_non_ascii_prose_is_embedded_unescaped():
    brief = compose_brief(role(), rendered(), result_path="/runs/r1/implement.1/result.json", result_model=UnicodeResult)

    assert "the finding — in one line" in brief
    assert "\\u2014" not in brief
    assert fenced_json(brief) == UnicodeResult.model_json_schema()


@pytest.mark.parametrize("contract, reason", [
    pytest.param({"result_path": "/runs/r1/implement.1/result.json"},
                 "a result contract needs both result_path and result_model; got "
                 "result_path='/runs/r1/implement.1/result.json' and result_model=None",
                 id="a result path without a model is refused"),
    pytest.param({"result_model": StandInResult},
                 "a result contract needs both result_path and result_model; got result_path=None and "
                 "result_model='StandInResult'",
                 id="a result model without a path is refused"),
    pytest.param({"result_path": "attempts/implement.1/result.json", "result_model": StandInResult},
                 "the result path 'attempts/implement.1/result.json' is not absolute; the brief has to name one unambiguous "
                 "location outside the worktree the agent runs in, and a relative path would resolve inside it",
                 id="a relative result path is refused"),
])
def test_half_a_contract_or_a_relative_path_is_refused(contract, reason):
    error = contract_refusal(**contract)

    assert (error.phase, error.parameter, error.reason) == ("implement", None, reason)


def test_feedback_is_the_last_section_and_comes_after_the_contract():
    brief = compose_brief(
        role(), rendered(), result_path="/runs/r1/implement.1/result.json", result_model=StandInResult, feedback=FEEDBACK
    )

    assert brief.index(RESULT_HEADING) < brief.index(FEEDBACK_HEADING)
    assert brief.endswith(f"{FEEDBACK_HEADING}\n{FEEDBACK}\n")


def test_without_feedback_the_heading_is_absent():
    brief = compose_brief(role(), rendered(), result_path="/runs/r1/implement.1/result.json", result_model=StandInResult)

    assert FEEDBACK_HEADING not in brief


def test_the_brief_without_feedback_is_a_prefix_of_the_brief_with_it():
    bundle = role(methodology={"test-driven-development.md": TDD_BODY})
    prompt = rendered()

    base = compose_brief(bundle, prompt, result_path="/runs/r1/implement.1/result.json", result_model=StandInResult)
    retry = compose_brief(bundle, prompt, result_path="/runs/r1/implement.1/result.json", result_model=StandInResult, feedback=FEEDBACK)

    assert retry.startswith(base)
    assert retry.count(RESULT_HEADING) == 1


@pytest.mark.parametrize("blank", [
    pytest.param("", id="empty feedback adds nothing"),
    pytest.param("   ", id="feedback of spaces adds nothing"),
    pytest.param("\n\n", id="feedback of newlines adds nothing"),
    pytest.param(" \t\n ", id="feedback of mixed whitespace adds nothing"),
])
def test_blank_feedback_produces_no_feedback_section(blank):
    assert compose_brief(role(), rendered(), feedback=blank) == compose_brief(role(), rendered())


def test_feedback_that_already_ends_in_newlines_does_not_accumulate_blank_lines():
    base = compose_brief(role(), rendered())

    retry = compose_brief(role(), rendered(), feedback=FEEDBACK + "\n\n\n")

    assert retry.startswith(base)
    assert retry.endswith(f"{FEEDBACK_HEADING}\n{FEEDBACK}\n")


def test_feedback_still_appends_after_the_process_safety_block():
    bundle = role(methodology={"test-driven-development.md": TDD_BODY})
    prompt = rendered()

    base = compose_brief(bundle, prompt)
    retry = compose_brief(bundle, prompt, feedback=FEEDBACK)

    assert retry.startswith(base)
    assert retry.count(PROCESS_SAFETY_BLOCK) == 1
    assert retry.index(PROCESS_SAFETY_BLOCK) < retry.index(FEEDBACK_HEADING)


NOTES = "## Engine notes\n\nThe engine that runs you adds these.\n\n- Never run `git commit`."


@pytest.mark.parametrize("blank", [
    pytest.param(None, id="both None"),
    pytest.param("", id="both empty"),
    pytest.param("\n  \n", id="both only whitespace"),
])
def test_a_brief_with_no_instructions_and_no_notes_is_unchanged(blank):
    given = {"result_path": RESULT_PATH, "result_model": StandInResult, "feedback": FEEDBACK}
    plain = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), **given)

    brief = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), **given,
                          instructions=blank, notes=blank)

    assert brief == plain


def test_the_instructions_follow_the_methodology_and_the_notes_precede_the_contract():
    plain = compose_brief(role(), rendered(), result_path=RESULT_PATH, result_model=StandInResult)
    contract = RESULT_HEADING + plain.split(RESULT_HEADING, 1)[1].rstrip("\n")

    brief = compose_brief(role(methodology={"writing-plans.md": PLANS_BODY}), rendered(), result_path=RESULT_PATH,
                          result_model=StandInResult, feedback=FEEDBACK, instructions="\nReject any new dependency.\n\n",
                          notes=NOTES)

    assert brief == "\n\n".join([
        CODER_SYSTEM.strip("\n"),
        PROCESS_SAFETY_BLOCK,
        METHODOLOGY_HEADING_PREFIX + "writing-plans.md\n" + PLANS_BODY.strip("\n"),
        "## Instructions of this repository\nReject any new dependency.",
        rendered().text.strip("\n"),
        NOTES,
        contract,
        FEEDBACK_HEADING + "\n" + FEEDBACK,
    ]) + "\n"
    assert INSTRUCTIONS_HEADING == "## Instructions of this repository"


@pytest.mark.parametrize("methodology, instructions", [
    pytest.param({}, None, id="no methodology"),
    pytest.param({"tdd.md": "Red, then green.\n"}, None, id="one methodology file"),
    pytest.param({"tdd.md": "Red.\n", "commits.md": "Commit.\n"}, "Run the linter.", id="instructions"),
])
def test_the_standing_text_is_the_start_of_every_brief(methodology, instructions):
    role = RoleBundle(
        name="coder",
        system="You write the code.\n",
        policy=Policy(allowed_tools=["Read"], default_model={"claude": "sonnet"}, max_attempts=1),
        methodology=methodology,
    )

    brief = compose_brief(
        role,
        RenderedPrompt(phase="implement", text="# phase: implement\n"),
        instructions=instructions,
        feedback="fix the test",
    )

    assert brief.startswith(standing_text(role, instructions, None))
    assert brief[len(standing_text(role, instructions, None)):].startswith("\n# phase: implement")
