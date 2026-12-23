from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.docs_after_code_rule import docs_after_code_findings
from unlit.modules.planning.domain.published import Finding

_DOCS_FILES = ("docs/x.md", "unlit/x.py")


def _must_follow(code: str) -> str:
    return f'docs card "doc" names unlit/x.py, which "{code}" also names, and does not follow it; it must follow "{code}"'


def test_a_docs_card_after_the_code_in_its_chain_passes():
    given = proposal(milestone(), story("s"), subtask("code", "s", files=("unlit/x.py",)),
                     subtask("doc", "s", blocked_by=("code",), kind="docs", files=_DOCS_FILES))

    assert docs_after_code_findings(given) == []


def test_a_docs_card_before_the_code_in_its_chain_is_reported():
    given = proposal(milestone(), story("s"), subtask("doc", "s", kind="docs", files=_DOCS_FILES),
                     subtask("code", "s", blocked_by=("doc",), files=("unlit/x.py",)))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[2].files[1]", _must_follow("code"))]


def test_a_docs_card_in_a_story_blocked_by_the_code_s_story_passes():
    direct = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("code", "a", files=("unlit/x.py",)),
                      subtask("doc", "b", kind="docs", files=_DOCS_FILES))
    through_a_third = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), story("c", blocked_by=("b",)),
                               subtask("code", "a", files=("unlit/x.py",)), subtask("other", "b"),
                               subtask("doc", "c", kind="docs", files=_DOCS_FILES))

    assert (docs_after_code_findings(direct), docs_after_code_findings(through_a_third)) == ([], [])


def test_a_docs_card_in_a_story_beside_the_code_is_reported():
    given = proposal(milestone(), story("a"), story("b"), subtask("code", "a", files=("unlit/x.py",)),
                     subtask("doc", "b", kind="docs", files=_DOCS_FILES))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[4].files[1]", _must_follow("code"))]


def test_a_docs_card_in_a_story_that_blocks_the_code_s_story_is_reported():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a",)), subtask("doc", "a", kind="docs", files=_DOCS_FILES),
                     subtask("conf", "b", kind="config", files=("unlit/x.py",)))

    assert docs_after_code_findings(given) == [Finding("DOCS-AFTER-CODE", "cards[3].files[1]", _must_follow("conf"))]


def test_a_docs_card_that_names_only_its_own_pages_passes():
    given = proposal(milestone(), story("a"), story("b"), subtask("code", "a", files=("unlit/x.py",)),
                     subtask("doc", "b", kind="docs", files=("docs/x.md",)))

    assert docs_after_code_findings(given) == []


def test_two_docs_cards_sharing_a_page_are_not_judged():
    given = proposal(milestone(), story("a"), story("b"), story("s"),
                     subtask("d1", "a", kind="docs", files=("docs/x.md",)), subtask("d2", "b", kind="docs", files=("docs/x.md",)),
                     subtask("d4", "s", blocked_by=("d3",), kind="docs", files=("docs/x.md",)),
                     subtask("d3", "s", kind="docs", files=("docs/x.md",)))

    assert docs_after_code_findings(given) == []
