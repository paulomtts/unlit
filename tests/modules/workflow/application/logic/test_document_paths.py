import pytest

from unlit.modules.workflow.application.logic.document_paths import document_paths
from unlit.modules.workflow.domain.board import Card
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow

CARD = Card(
    id="968fba15-0971-456a-ae9f-57ff2210f0ce",
    title="Resolve phase inputs",
    status="todo",
    parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1",
)
SPEC_PATH = "docs/superpowers/specs/resolve-phase-inputs-968fba15.md"
PLAN_PATH = "docs/superpowers/plans/resolve-phase-inputs-968fba15.md"
NO_PLAN_WRITER = (
    "is declared as an input, but this workflow has no agent phase named 'plan' with a `writes:` template to take the "
    "path from (phases: {phases})"
)
NO_SPEC_WRITER = (
    "is declared as an input, but this workflow has no agent phase named 'spec' with a `writes:` template to take the "
    "path from (phases: {phases})"
)
NO_CARD = (
    "is declared as an input, but no card was supplied to expand 'docs/superpowers/plans/{stem}.md' (the stem comes "
    "from the card's id and title)"
)


def after(spec_path, plan_path):
    return {}


SPEC = AgentPhase("spec", "specifier", (), None, writes="docs/superpowers/specs/{stem}.md")
PLAN = AgentPhase("plan", "planner", (), None, writes="docs/superpowers/plans/{stem}.md")
IMPLEMENT = AgentPhase("implement", "coder", ("spec_path", "plan_path"), None)
IMPLEMENT_SPEC = AgentPhase("implement", "coder", ("spec_path",), None)
IMPLEMENT_PLAN = AgentPhase("implement", "coder", ("plan_path",), None)
DOCUMENT_PATHS = Workflow("document-paths", (SPEC, PLAN, IMPLEMENT, Step("after", after)))
NO_DOCUMENTS = Workflow("no-documents", (SPEC, PLAN, AgentPhase("implement", "coder", ("card",), None), Step("after", after)))


def test_document_paths_are_expanded_from_the_writes_templates():
    assert document_paths(DOCUMENT_PATHS, CARD) == {"spec_path": SPEC_PATH, "plan_path": PLAN_PATH}


@pytest.mark.parametrize("workflow, card, then", [
    pytest.param(Workflow("spec-only", (SPEC, PLAN, IMPLEMENT_SPEC)), CARD, {"spec_path": SPEC_PATH},
                 id="a workflow declaring only spec_path gets only spec_path"),
    pytest.param(NO_DOCUMENTS, CARD, {}, id="a workflow declaring neither gets nothing"),
    pytest.param(NO_DOCUMENTS, None, {}, id="a workflow declaring neither needs no card"),
    pytest.param(Workflow("review-only", (SPEC, PLAN, AgentPhase("review", "reviewer", ("plan_path", "spec_path"), None))), CARD,
                 {"spec_path": SPEC_PATH, "plan_path": PLAN_PATH}, id="a phase with no writes declaring both still gets both"),
])
def test_only_the_declared_document_inputs_are_computed(workflow, card, then):
    assert document_paths(workflow, card) == then


@pytest.mark.parametrize("workflow, card, then", [
    pytest.param(Workflow("orphan", (IMPLEMENT_PLAN,)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="implement")),
                 id="no phase named plan"),
    pytest.param(Workflow("step-plan", (Step("plan", after), IMPLEMENT_PLAN)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="plan, implement")),
                 id="a plan that is a step"),
    pytest.param(Workflow("silent-plan", (AgentPhase("plan", "planner", (), None), IMPLEMENT_PLAN)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="plan, implement")),
                 id="a plan agent phase with no writes"),
    pytest.param(DOCUMENT_PATHS, None, ("plan", None, "plan_path", NO_CARD),
                 id="no card names the plan phase and plan_path first"),
    pytest.param(Workflow("bare", (IMPLEMENT,)), CARD,
                 (None, None, "plan_path", NO_PLAN_WRITER.format(phases="implement")),
                 id="both declared with neither writer names plan_path first"),
    pytest.param(Workflow("spec-missing", (PLAN, IMPLEMENT_SPEC)), None,
                 (None, None, "spec_path", NO_SPEC_WRITER.format(phases="plan, implement")),
                 id="a missing writer is found before a missing card"),
])
def test_document_paths_refuses(workflow, card, then):
    with pytest.raises(EngineError) as caught:
        document_paths(workflow, card)

    assert (caught.value.phase, caught.value.function, caught.value.parameter, caught.value.reason) == then


def test_an_expand_writes_refusal_propagates():
    workflow = Workflow("absolute", (AgentPhase("spec", "specifier", (), None, writes="/abs/{stem}.md"), IMPLEMENT_SPEC))

    with pytest.raises(EngineError) as caught:
        document_paths(workflow, CARD)

    assert (caught.value.phase, caught.value.parameter) == ("spec", "spec_path")
    assert caught.value.reason.startswith("the writes template '/abs/{stem}.md' resolves to '/abs/resolve-phase-inputs-968fba15.md'")


def test_a_card_whose_id_is_not_a_card_id_raises_value_error():
    with pytest.raises(ValueError, match="not a card id"):
        document_paths(DOCUMENT_PATHS, Card(id="nope", title="x", status="todo"))
