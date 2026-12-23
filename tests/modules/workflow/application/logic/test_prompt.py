import json
from dataclasses import asdict, dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from unlit.modules.workflow.application.logic.prompt import FEEDBACK_TITLE, INPUT_NAMES, INPUT_PRODUCERS, render_prompt
from unlit.modules.workflow.domain.errors import AnswerMissing, EngineError
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.prompt import RenderedPrompt, RepoDocument, RepoDocuments
from unlit.modules.workflow.domain.results import ExploreResult, Verification


@dataclass(frozen=True)
class StandInCard:
    id: str
    title: str
    status: str
    parent_id: str | None = None
    description: str = ""

    def model_dump(self, mode: str) -> dict[str, Any]:
        return asdict(self)


CARD = StandInCard(
    id="968fba15-0971-456a-ae9f-57ff2210f0ce",
    title="Resolve phase inputs",
    status="todo",
    parent_id="2143808b-b236-4cf9-b172-53809bdbc1a1",
    description="Resolve each agent phase's declared inputs through the §7 table.",
)
PARENT = StandInCard(id="2143808b-b236-4cf9-b172-53809bdbc1a1", title="The workflow document and the engine", status="in_progress")

PLAN_HASH = "9f3a12bc"
REPO = Path("/repo")

SIXTEEN_INPUTS = [
    "card",
    "parent_story",
    "repo_docs",
    "explore",
    "spec_path",
    "plan_path",
    "branch",
    "base_branch",
    "verification",
    "plan_hash",
    "merge_tip",
    "conflict_files",
    "feedback",
    "findings",
    "checks",
    "protected",
]

MERGE_TIP = "m5/story-the-resolver-5216cbee"
CONFLICT_FILES = ["src/unlit/prompt.py", "tests/test_prompt.py"]
FEEDBACK_ITEM = {"for": "spec", "from": "validate_spec", "detail": "no error path"}
FEEDBACK_PHASE = SimpleNamespace(name="spec", role="spec_author", inputs=("feedback",))
FINDING = {
    "command": "uv run lint",
    "message": "unused import 'os'",
    "file": "unlit/modules/runs/application/service.py",
    "line": 3,
    "rule": "F401",
    "fix": "remove the import",
    "hint": None,
}
CHECKS = ["uv run lint --json", "uv run typecheck"]
PROTECTED = ["unlit.toml", "tests/recordings/"]


def phase(inputs, *, name="implement", role="coder") -> AgentPhase:
    return AgentPhase(name=name, role=role, inputs=tuple(inputs), result=None)


def context(**overrides) -> dict[str, Any]:
    base: dict[str, Any] = {
        "card": CARD.id,
        "card_details": CARD,
        "parent_story_details": PARENT,
        "branch": "m1/task-968fba15",
        "base": "m1/story-base",
        "repo_documents": RepoDocuments(root=REPO),
        "commands": ["uv run pytest"],
        "spec_path": "docs/superpowers/specs/resolve-phase-inputs-968fba15.md",
        "plan_path": "docs/superpowers/plans/resolve-phase-inputs-968fba15.md",
        "explore": {"summary": "read engine.py", "files": ["src/unlit/engine.py"]},
        "docs_commit": {"plan_hash": PLAN_HASH},
    }
    base.update(overrides)
    return base


def without(key: str) -> dict[str, Any]:
    full = context()
    del full[key]
    return full


def section(rendered: RenderedPrompt, name: str) -> str:
    return dict(rendered.sections)[name]


def refusal(declared: AgentPhase | SimpleNamespace, given: dict[str, Any]) -> EngineError:
    with pytest.raises(EngineError) as caught:
        render_prompt(declared, given)
    return caught.value


def repo_docs_phase() -> AgentPhase:
    return phase(["repo_docs"], name="explore", role="explorer")


def numbered(count: int) -> str:
    return "\n".join(f"line {n}" for n in range(1, count + 1)) + "\n"


def repo_docs_body(*documents: RepoDocument, root: Path = REPO) -> str:
    return section(render_prompt(repo_docs_phase(), context(repo_documents=RepoDocuments(root, documents))), "repo_docs")


def test_sections_follow_the_declared_inputs_order_under_a_header_each():
    rendered = render_prompt(phase(["branch", "base_branch"]), context())

    assert rendered.phase == "implement"
    assert rendered.inputs == ("branch", "base_branch")
    assert rendered.text == "# phase: implement\n# role: coder\n\n## branch\nm1/task-968fba15\n\n## base_branch\nm1/story-base\n"


def test_the_same_phase_and_context_render_byte_identical_text():
    declared = phase(["base_branch", "branch"])

    first = render_prompt(declared, context())
    second = render_prompt(declared, context())

    assert first.text == second.text
    assert first.inputs == ("base_branch", "branch")


def test_a_phase_with_no_inputs_renders_the_header_alone():
    rendered = render_prompt(phase([], name="explore", role="explorer"), context())

    assert rendered.sections == ()
    assert rendered.text == "# phase: explore\n# role: explorer\n"


def test_an_input_named_twice_renders_one_section():
    rendered = render_prompt(phase(["branch", "branch"]), context())

    assert rendered.inputs == ("branch",)
    assert rendered.text.count("## branch") == 1


def test_an_unknown_input_name_names_the_phase_the_input_and_the_table():
    error = refusal(phase(["branch", "the_whole_repo"]), context())

    assert (error.phase, error.parameter) == ("implement", "the_whole_repo")
    assert error.reason == (
        "'the_whole_repo' is not an input this engine knows how to resolve; the fixed §7 table is: "
        "base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip, parent_story, "
        "plan_hash, plan_path, protected, repo_docs, spec_path, verification"
    )


def test_card_inlines_the_full_card_as_json():
    payload = json.loads(section(render_prompt(phase(["card"], name="spec", role="spec_author"), context()), "card"))

    assert payload == asdict(CARD)


def test_parent_story_inlines_the_parent_card_as_json():
    rendered = render_prompt(phase(["parent_story"], name="explore"), context())

    assert json.loads(section(rendered, "parent_story"))["title"] == "The workflow document and the engine"


def test_a_subtask_with_no_parent_renders_parent_story_as_null():
    rendered = render_prompt(phase(["parent_story"], name="explore"), context(parent_story_details=None))

    assert section(rendered, "parent_story") == "null"


def test_explore_inlines_the_validated_result_of_the_explore_phase():
    rendered = render_prompt(phase(["explore"], name="spec"), context())

    assert json.loads(section(rendered, "explore")) == {"summary": "read engine.py", "files": ["src/unlit/engine.py"]}


def test_a_real_result_model_in_the_context_is_inlined_as_its_json_dump():
    explored = ExploreResult(
        refused=False,
        reason=None,
        summary="read engine.py",
        verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=["uv run ruff check"]),
    )

    rendered = render_prompt(phase(["explore"], name="spec"), context(explore=explored))

    assert json.loads(section(rendered, "explore")) == explored.model_dump(mode="json")


@pytest.mark.parametrize("commands, expected", [
    pytest.param(["uv run pytest"], ["uv run pytest"], id="the run's commands inline as a json list"),
    pytest.param([], [], id="an empty command list inlines as an empty json array"),
    pytest.param([Path("/repo/scripts/check.sh")], ["/repo/scripts/check.sh"], id="a path json cannot encode inlines as its string"),
])
def test_verification_inlines_the_runs_commands_as_json(commands, expected):
    rendered = render_prompt(phase(["verification"], name="explore"), context(commands=commands))

    assert json.loads(section(rendered, "verification")) == expected


@pytest.mark.parametrize("declared, given, parameter, reason", [
    pytest.param(phase(["explore"], name="spec"), without("explore"), "explore",
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'explore'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, parent_story_details, plan_path, "
                 "repo_documents, spec_path)",
                 id="an input the context lacks is named as nothing in the context supplying it"),
    pytest.param(phase(["card"], name="spec"), context(card_details=None), "card",
                 "is declared as an input, but its context key 'card_details' was never populated",
                 id="a card input over unpopulated card details is named as never populated"),
    pytest.param(phase(["merge_tip"], name="resolve", role="resolver"), context(), "merge_tip",
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'merge_tip'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="a context without merge tip names the key it reads"),
    pytest.param(phase(["conflict_files"], name="resolve", role="resolver"), context(), "conflict_files",
                 "is declared as an input, but nothing in the context supplies it (it reads the context key "
                 "'conflict_files'; the context has: base, branch, card, card_details, commands, docs_commit, explore, "
                 "parent_story_details, plan_path, repo_documents, spec_path)",
                 id="a context without conflict files names the key it reads"),
    pytest.param(phase(["conflict_files"], name="resolve", role="resolver"), context(conflict_files=None), "conflict_files",
                 "is declared as an input, but its context key 'conflict_files' was never populated",
                 id="a conflict files key that was never populated is named as such"),
    pytest.param(phase(["branch"]), {}, "branch",
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'branch'; "
                 "the context has: nothing)",
                 id="an empty context says it has nothing"),
])
def test_a_context_that_cannot_supply_a_declared_input_is_refused(declared, given, parameter, reason):
    error = refusal(declared, given)

    assert (error.phase, error.parameter, error.reason) == (declared.name, parameter, reason)


@pytest.mark.parametrize("declared, given, missing", [
    pytest.param(phase(["lint"]), context(), True, id="a step's answer the context lacks is missing"),
    pytest.param(phase(["plan_hash"], name="fix", role="fixer"), without("docs_commit"), True,
                 id="plan_hash with no docs_commit result is missing"),
    pytest.param(phase(["findings"], name="fix", role="fixer"), context(), True,
                 id="findings with no check result is missing"),
    pytest.param(phase(["explore"], name="spec"), without("explore"), False,
                 id="explore the context lacks is a plain refusal"),
    pytest.param(phase(["merge_tip"], name="resolve", role="resolver"), context(), False,
                 id="merge_tip the caller did not give is a plain refusal"),
    pytest.param(phase(["findings"], name="fix", role="fixer"), context(check="red"), False,
                 id="a check result that is not a mapping is a plain refusal"),
    pytest.param(phase(["findings"], name="fix", role="fixer"), context(check={"clean": False}), False,
                 id="a check result with no findings list is a plain refusal"),
    pytest.param(phase(["plan_hash"], name="fix", role="fixer"), context(docs_commit={"committed": True}), False,
                 id="a docs_commit result with no plan_hash is a plain refusal"),
])
def test_an_answer_no_step_pooled_is_refused_as_missing(declared, given, missing):
    assert isinstance(refusal(declared, given), AnswerMissing) is missing


def test_spec_path_and_plan_path_render_as_the_path_alone():
    rendered = render_prompt(
        phase(["spec_path", "plan_path"]), context(spec_path="/tmp/spec.md", plan_path="docs/superpowers/plans/x.md")
    )

    assert section(rendered, "spec_path") == "/tmp/spec.md"
    assert section(rendered, "plan_path") == "docs/superpowers/plans/x.md"
    assert rendered.text == (
        "# phase: implement\n# role: coder\n\n## spec_path\n/tmp/spec.md\n\n## plan_path\ndocs/superpowers/plans/x.md\n"
    )


def test_repo_docs_renders_the_path_and_the_whole_file_when_it_is_short():
    body = repo_docs_body(RepoDocument(REPO / "CLAUDE.md", numbered(40)))

    assert body == f"path: /repo/CLAUDE.md\n40 line(s), shown in full:\n{numbered(40).rstrip(chr(10))}"
    assert "more" not in body


def test_repo_docs_truncates_a_long_file_and_says_so():
    body = repo_docs_body(RepoDocument(REPO / "CLAUDE.md", numbered(100)))

    assert body == f"path: /repo/CLAUDE.md\nfirst 40 of 100 lines (60 more, open the file for the rest):\n{numbered(40).rstrip(chr(10))}"
    assert "line 41" not in body


def test_repo_docs_shows_the_documents_in_the_order_they_were_found():
    body = repo_docs_body(RepoDocument(REPO / "CLAUDE.md", "the claude doc\n"), RepoDocument(REPO / "AGENTS.md", "the agents doc\n"))

    assert body == (
        "path: /repo/CLAUDE.md\n1 line(s), shown in full:\nthe claude doc\n\n"
        "path: /repo/AGENTS.md\n1 line(s), shown in full:\nthe agents doc"
    )


def test_repo_docs_with_neither_file_states_the_absence():
    assert repo_docs_body(root=Path("/somewhere/else")) == "no CLAUDE.md or AGENTS.md at /somewhere/else"


def test_an_unreadable_repo_doc_is_an_engine_error_naming_the_phase():
    unreadable = RepoDocument(REPO / "CLAUDE.md", None, "UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff")
    readable = RepoDocument(REPO / "AGENTS.md", "the agents doc\n")

    error = refusal(repo_docs_phase(), context(repo_documents=RepoDocuments(REPO, (unreadable, readable))))

    assert (error.phase, error.parameter) == ("explore", "repo_docs")
    assert error.reason == "/repo/CLAUDE.md exists but cannot be read: UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff"


@pytest.mark.parametrize("given, reason", [
    pytest.param(without("repo_documents"),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key "
                 "'repo_documents'; the context has: base, branch, card, card_details, commands, docs_commit, explore, "
                 "parent_story_details, plan_path, spec_path)",
                 id="absent repo documents are named as nothing in the context supplying them"),
    pytest.param(context(repo_documents=None),
                 "is declared as an input, but its context key 'repo_documents' was never populated",
                 id="repo documents of None are named as never populated"),
])
def test_repo_docs_without_repo_documents_in_the_context_names_the_key(given, reason):
    error = refusal(repo_docs_phase(), given)

    assert (error.phase, error.parameter, error.reason) == ("explore", "repo_docs", reason)


def test_plan_hash_renders_the_digest_the_docs_commit_step_returned():
    rendered = render_prompt(phase(["plan_hash"]), context())

    assert section(rendered, "plan_hash") == PLAN_HASH
    assert rendered.text.endswith(f"\n## plan_hash\n{PLAN_HASH}\n")


def test_a_phase_that_does_not_declare_plan_hash_needs_no_docs_commit_key():
    rendered = render_prompt(phase(["spec_path", "plan_path"], name="plan", role="planner"), without("docs_commit"))

    assert rendered.inputs == ("spec_path", "plan_path")
    assert "plan_hash" not in rendered.text


@pytest.mark.parametrize("given, reason", [
    pytest.param(without("docs_commit"),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'docs_commit'; "
                 "the context has: base, branch, card, card_details, commands, explore, parent_story_details, plan_path, "
                 "repo_documents, spec_path)",
                 id="no docs commit result names the context key"),
    pytest.param(context(docs_commit={}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: nothing)",
                 id="an empty docs commit result supplied no plan hash"),
    pytest.param(context(docs_commit={"plan_hash": None}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: plan_hash)",
                 id="a plan hash of None is supplied no plan hash"),
    pytest.param(context(docs_commit={"digest": "9f3a12bc"}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: digest)",
                 id="a result carrying another key supplied no plan hash"),
    pytest.param(context(docs_commit="9f3a12bc"),
                 "is declared as an input, but the 'docs_commit' entry in the context is a str, not a mapping, so it can "
                 "supply no 'plan_hash'",
                 id="a docs commit result that is not a mapping is refused as not a mapping"),
    pytest.param(context(docs_commit={"plan_hash": ""}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: plan_hash)",
                 id="an empty plan hash is refused"),
    pytest.param(context(docs_commit={"plan_hash": "   "}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: plan_hash)",
                 id="a plan hash of spaces is refused"),
    pytest.param(context(docs_commit={"plan_hash": "\n"}),
                 "is declared as an input, but the 'docs_commit' result supplied no 'plan_hash' (that result carries: plan_hash)",
                 id="a plan hash of a newline is refused"),
])
def test_a_docs_commit_result_that_cannot_supply_the_plan_hash_is_refused(given, reason):
    error = refusal(phase(["plan_hash"]), given)

    assert (error.phase, error.parameter, error.reason) == ("implement", "plan_hash", reason)


def test_the_table_carries_exactly_the_sixteen_names():
    rendered = render_prompt(
        phase(SIXTEEN_INPUTS),
        context(
            merge_tip=MERGE_TIP,
            conflict_files=list(CONFLICT_FILES),
            feedback=[dict(FEEDBACK_ITEM)],
            check={"findings": [dict(FINDING)]},
            checks=list(CHECKS),
            protected=list(PROTECTED),
        ),
    )

    assert rendered.inputs == tuple(SIXTEEN_INPUTS)
    assert INPUT_NAMES == frozenset(rendered.inputs)


def test_merge_tip_renders_the_tip_ref_verbatim():
    rendered = render_prompt(phase(["merge_tip"], name="resolve", role="resolver"), context(merge_tip=MERGE_TIP))

    assert section(rendered, "merge_tip") == MERGE_TIP
    assert f"\n## merge_tip\n{MERGE_TIP}\n" in rendered.text


def test_conflict_files_inlines_the_list_as_json():
    rendered = render_prompt(phase(["conflict_files"], name="resolve", role="resolver"), context(conflict_files=list(CONFLICT_FILES)))

    assert section(rendered, "conflict_files") == json.dumps(CONFLICT_FILES, indent=2, ensure_ascii=False)


def test_conflict_file_names_with_spaces_quotes_and_non_ascii_round_trip_exactly():
    files = ["docs/release notes.md", "src/café.py", 'notes/"quoted".txt']
    rendered = render_prompt(phase(["conflict_files"], name="resolve", role="resolver"), context(conflict_files=files))

    body = section(rendered, "conflict_files")

    assert json.loads(body) == files
    assert "café" in body


def test_the_producer_map_is_derived_from_the_table_it_describes():
    assert INPUT_PRODUCERS == {"plan_hash": "docs_commit", "findings": "check"}
    assert set(INPUT_PRODUCERS) <= INPUT_NAMES


def test_input_names_are_exactly_the_sixteen_names_of_the_table():
    assert isinstance(INPUT_NAMES, frozenset)
    assert INPUT_NAMES == frozenset(SIXTEEN_INPUTS)


def test_render_prompt_reads_an_agent_phase_and_a_namespace_alike():
    from_agent_phase = render_prompt(phase(["branch"], name="spec", role="spec_author"), context())
    from_namespace = render_prompt(SimpleNamespace(name="spec", role="spec_author", inputs=("branch",)), context())

    assert from_agent_phase == from_namespace


@pytest.mark.parametrize("given, text, sections", [
    pytest.param({"feedback": []}, "# phase: spec\n# role: spec_author\n", (), id="an empty feedback list renders no section"),
    pytest.param({}, "# phase: spec\n# role: spec_author\n", (), id="no feedback key renders no section"),
    pytest.param({"feedback": None}, "# phase: spec\n# role: spec_author\n", (), id="feedback of None renders no section"),
    pytest.param({"feedback": [dict(FEEDBACK_ITEM)]},
                 "# phase: spec\n# role: spec_author\n\n## feedback\nFeedback from review\n- validate_spec: no error path\n",
                 (("feedback", "Feedback from review\n- validate_spec: no error path"),),
                 id="one item renders under the title without its for key"),
    pytest.param({"feedback": [dict(FEEDBACK_ITEM), {"for": "spec", "from": "validate_spec", "detail": "no rollback step"}]},
                 "# phase: spec\n# role: spec_author\n\n## feedback\nFeedback from review\n"
                 "- validate_spec: no error path\n- validate_spec: no rollback step\n",
                 (("feedback", "Feedback from review\n- validate_spec: no error path\n- validate_spec: no rollback step"),),
                 id="two items render one bullet each in order"),
])
def test_feedback_renders_each_item_and_nothing_when_empty(given, text, sections):
    rendered = render_prompt(FEEDBACK_PHASE, given)

    assert (rendered.text, rendered.sections) == (text, sections)


def test_the_feedback_title_is_feedback_from_review():
    assert FEEDBACK_TITLE == "Feedback from review"


def test_feedback_keeps_a_multi_line_detail_verbatim():
    detail = "no error path\nand the rollback section is empty"

    rendered = render_prompt(FEEDBACK_PHASE, {"feedback": [{"for": "spec", "from": "validate_spec", "detail": detail}]})

    assert section(rendered, "feedback") == "Feedback from review\n- validate_spec: no error path\nand the rollback section is empty"


def test_an_omitted_feedback_section_leaves_its_neighbours_untouched():
    with_feedback = render_prompt(phase(["branch", "feedback", "base_branch"]), context())
    without_feedback = render_prompt(phase(["branch", "base_branch"]), context())

    assert (with_feedback.text, with_feedback.sections) == (without_feedback.text, without_feedback.sections)


@pytest.mark.parametrize("item", [
    pytest.param({"for": "spec", "detail": "no error path"}, id="an item without from is refused"),
    pytest.param({"for": "spec", "from": "validate_spec"}, id="an item without detail is refused"),
    pytest.param("validate_spec: no error path", id="an item that is not a mapping is refused"),
])
def test_a_feedback_item_without_from_or_detail_is_refused(item):
    error = refusal(FEEDBACK_PHASE, {"feedback": [item]})

    assert (error.phase, error.parameter) == ("spec", "feedback")
    assert error.reason == f"is declared as an input, but a feedback item is not a mapping carrying 'from' and 'detail': {item!r}"


def test_feedback_is_an_input_name_but_not_a_producer_input():
    assert "feedback" in INPUT_NAMES
    assert "feedback" not in INPUT_PRODUCERS


def fix_phase(inputs) -> AgentPhase:
    return phase(inputs, name="fix", role="fixer")


@pytest.mark.parametrize("checks, expected", [
    pytest.param(list(CHECKS), CHECKS, id="the check commands inline as a json list"),
    pytest.param([], [], id="an empty check command list inlines as an empty json array"),
])
def test_checks_inlines_the_commands_as_json(checks, expected):
    body = section(render_prompt(fix_phase(["checks"]), context(checks=checks)), "checks")

    assert body == json.dumps(expected, indent=2, ensure_ascii=False)
    assert json.loads(body) == expected


@pytest.mark.parametrize("protected, expected", [
    pytest.param(list(PROTECTED), PROTECTED, id="the protected entries inline as a json list"),
    pytest.param([], [], id="an empty protected list inlines as an empty json array"),
    pytest.param(tuple(PROTECTED), PROTECTED, id="a tuple of protected entries inlines as a json list"),
])
def test_protected_inlines_the_entries_as_json(protected, expected):
    body = section(render_prompt(fix_phase(["protected"]), context(protected=protected)), "protected")

    assert body == json.dumps(expected, indent=2, ensure_ascii=False)
    assert json.loads(body) == expected


@pytest.mark.parametrize("key, given, reason", [
    pytest.param("checks", context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'checks'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="a context without checks names the key it reads"),
    pytest.param("checks", context(checks=None),
                 "is declared as an input, but its context key 'checks' was never populated",
                 id="checks that were never populated are named as such"),
    pytest.param("protected", context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'protected'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="a context without protected names the key it reads"),
    pytest.param("protected", context(protected=None),
                 "is declared as an input, but its context key 'protected' was never populated",
                 id="protected entries that were never populated are named as such"),
])
def test_checks_or_protected_missing_or_none_is_refused(key, given, reason):
    error = refusal(fix_phase([key]), given)

    assert (error.phase, error.parameter, error.reason) == ("fix", key, reason)


@pytest.mark.parametrize("findings", [
    pytest.param([dict(FINDING), {**FINDING, "message": "ligne trop longue: café", "line": None, "rule": None}],
                 id="two rows inline in order with non ascii kept"),
    pytest.param([], id="a report with no finding inlines as an empty json array"),
])
def test_findings_inlines_the_checks_findings_list_as_json(findings):
    report = {"clean": not findings, "count": len(findings), "findings": findings, "detail": "", "protected": {"unlit.toml": "ab12"}}

    body = section(render_prompt(fix_phase(["findings"]), context(check=report)), "findings")

    assert body == json.dumps(findings, indent=2, ensure_ascii=False)
    assert json.loads(body) == findings


def test_a_finding_value_json_cannot_encode_inlines_as_its_string():
    row = {**FINDING, "file": Path("unlit/modules/runs/application/service.py")}

    body = section(render_prompt(fix_phase(["findings"]), context(check={"findings": [row]})), "findings")

    assert json.loads(body) == [{**FINDING, "file": "unlit/modules/runs/application/service.py"}]


def test_findings_renders_the_findings_alone_not_the_whole_report():
    report = {"clean": False, "count": 1, "findings": [dict(FINDING)], "detail": "1 finding", "protected": {"unlit.toml": "ab12"}}

    body = section(render_prompt(fix_phase(["findings"]), context(check=report)), "findings")

    assert json.loads(body) == [FINDING]
    assert "ab12" not in body


@pytest.mark.parametrize("given, reason", [
    pytest.param(context(),
                 "is declared as an input, but nothing in the context supplies it (it reads the context key 'check'; "
                 "the context has: base, branch, card, card_details, commands, docs_commit, explore, parent_story_details, "
                 "plan_path, repo_documents, spec_path)",
                 id="no check result names the context key"),
    pytest.param(context(check=None),
                 "is declared as an input, but its context key 'check' was never populated",
                 id="a check result of None is named as never populated"),
    pytest.param(context(check=[dict(FINDING)]),
                 "is declared as an input, but the 'check' entry in the context is a list, not a mapping, so it can "
                 "supply no 'findings'",
                 id="a check result that is not a mapping is refused as not a mapping"),
    pytest.param(context(check={"clean": True, "count": 0, "detail": ""}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: "
                 "clean, count, detail)",
                 id="a check result without findings supplied no findings list"),
    pytest.param(context(check={}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: nothing)",
                 id="an empty check result supplied no findings list"),
    pytest.param(context(check={"findings": None}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="findings of None are not a findings list"),
    pytest.param(context(check={"findings": "unused import 'os'"}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="a string is not a findings list"),
    pytest.param(context(check={"findings": dict(FINDING)}),
                 "is declared as an input, but the 'check' result supplied no 'findings' list (that result carries: findings)",
                 id="a single mapping is not a findings list"),
])
def test_a_check_that_cannot_supply_the_findings_is_refused(given, reason):
    error = refusal(fix_phase(["findings"]), given)

    assert (error.phase, error.parameter, error.reason) == ("fix", "findings", reason)


def test_a_phase_that_does_not_declare_the_fix_inputs_needs_none_of_their_keys():
    rendered = render_prompt(phase(["branch", "plan_hash"]), context())

    assert rendered.inputs == ("branch", "plan_hash")
    assert not {"check", "checks", "protected"} & set(context())


TABLE_REFUSAL = (
    "is not an input this engine knows how to resolve; the fixed §7 table is: "
    "base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip, parent_story, "
    "plan_hash, plan_path, protected, repo_docs, spec_path, verification"
)


def test_an_input_naming_an_earlier_phase_renders_its_result():
    lint = {"ok": False, "feedback": "verification failed: uv run lint — exit 1 — café"}
    survey = ExploreResult(
        refused=False,
        reason=None,
        summary="read engine.py",
        verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=["uv run ruff check"]),
    )

    rendered = render_prompt(phase(["branch", "lint", "survey"]), context(lint=lint, survey=survey))

    assert rendered.inputs == ("branch", "lint", "survey")
    assert section(rendered, "lint") == json.dumps(lint, indent=2, ensure_ascii=False)
    assert "café" in section(rendered, "lint")
    assert section(rendered, "survey") == json.dumps(survey.model_dump(mode="json"), indent=2, ensure_ascii=False)
    assert rendered.text.endswith(f"\n## lint\n{section(rendered, 'lint')}\n\n## survey\n{section(rendered, 'survey')}\n")


@pytest.mark.parametrize("value, body", [
    pytest.param(None, "null", id="none"),
    pytest.param({}, "{}", id="an empty mapping"),
    pytest.param("", '""', id="an empty string"),
    pytest.param([Path("/repo/a.md")], '[\n  "/repo/a.md"\n]', id="a value json cannot encode renders as its string"),
])
def test_an_earlier_phase_result_renders_even_when_empty(value, body):
    assert section(render_prompt(phase(["lint"]), context(lint=value)), "lint") == body


def test_a_table_name_keeps_its_table_meaning_when_the_context_has_the_key():
    rendered = render_prompt(phase(["plan_hash"]), context(plan_hash="not-this"))

    assert section(rendered, "plan_hash") == PLAN_HASH


@pytest.mark.parametrize("name", sorted(set(RESERVED_CONTEXT_KEYS) - INPUT_NAMES))
def test_a_reserved_key_is_never_an_input(name):
    given = context(worktree="/wt", repo_dir="/repo")

    error = refusal(phase([name]), given)

    assert name in given
    assert (error.phase, error.parameter, error.reason) == ("implement", name, f"{name!r} {TABLE_REFUSAL}")


def test_an_unknown_name_absent_from_the_context_is_still_refused():
    error = refusal(phase(["lint"]), context())

    assert (error.phase, error.parameter, error.reason) == ("implement", "lint", f"'lint' {TABLE_REFUSAL}")
