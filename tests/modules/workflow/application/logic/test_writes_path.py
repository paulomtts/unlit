import pytest

from unlit.modules.workflow.application.logic.writes_path import expand_writes
from unlit.modules.workflow.domain.errors import EngineError

STEM = "resolve-phase-inputs-968fba15"


@pytest.mark.parametrize("template, stem, expected", [
    pytest.param("docs/superpowers/specs/{stem}.md", STEM, "docs/superpowers/specs/resolve-phase-inputs-968fba15.md",
                 id="the stem fills its placeholder"),
    pytest.param("docs/{stem}/{stem}.md", "s", "docs/s/s.md", id="every stem placeholder is filled"),
    pytest.param("docs/superpowers/specs/fixed.md", STEM, "docs/superpowers/specs/fixed.md",
                 id="a template without a placeholder is kept as it is"),
])
def test_expand_writes(template, stem, expected):
    assert expand_writes(template, stem, phase="spec", input_name="spec_path") == expected


@pytest.mark.parametrize("template, reason", [
    pytest.param("docs/{kind}/{stem}.md",
                 "the writes template 'docs/{kind}/{stem}.md' uses 'kind'; the only placeholder this engine expands is {stem}",
                 id="an unknown placeholder is refused naming it"),
    pytest.param("docs/{kind}/{area}/{kind}.md",
                 "the writes template 'docs/{kind}/{area}/{kind}.md' uses 'area', 'kind'; the only placeholder this engine "
                 "expands is {stem}",
                 id="unknown placeholders are named once each sorted"),
    pytest.param("../{stem}.md",
                 "the writes template '../{stem}.md' resolves to '../resolve-phase-inputs-968fba15.md', which leaves the "
                 "worktree; a document-path input must name a file inside the worktree the agent runs in",
                 id="a template climbing out of the worktree is refused"),
    pytest.param("/etc/{stem}.md",
                 "the writes template '/etc/{stem}.md' resolves to '/etc/resolve-phase-inputs-968fba15.md', which leaves "
                 "the worktree; a document-path input must name a file inside the worktree the agent runs in",
                 id="an absolute template is refused"),
    pytest.param("docs/../../{stem}.md",
                 "the writes template 'docs/../../{stem}.md' resolves to 'docs/../../resolve-phase-inputs-968fba15.md', "
                 "which leaves the worktree; a document-path input must name a file inside the worktree the agent runs in",
                 id="a template climbing out through a subfolder is refused"),
])
def test_expand_writes_refuses(template, reason):
    with pytest.raises(EngineError) as caught:
        expand_writes(template, STEM, phase="spec", input_name="spec_path")
    assert (caught.value.phase, caught.value.parameter, caught.value.reason) == ("spec", "spec_path", reason)
