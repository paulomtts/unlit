from unlit.modules.workflow.domain.prompt import REPO_DOC_LINES, REPO_DOC_NAMES, RenderedPrompt


def test_rendered_prompt_inputs_are_the_section_names_in_order():
    rendered = RenderedPrompt(phase="implement", text="", sections=(("branch", "b"), ("base_branch", "m")))
    assert rendered.inputs == ("branch", "base_branch")


def test_a_rendered_prompt_without_sections_has_no_inputs():
    assert RenderedPrompt(phase="explore", text="# phase: explore\n").inputs == ()


def test_the_repo_document_names_and_line_limit():
    assert (REPO_DOC_NAMES, REPO_DOC_LINES) == (("CLAUDE.md", "AGENTS.md"), 40)

