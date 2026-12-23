import dataclasses

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.coverage_rule import coverage_findings
from unlit.modules.planning.domain.published import Finding


def _uncovered(place: int, requirement: str) -> Finding:
    return Finding("COVERAGE", f"requirements[{place}]", f'requirement "{requirement}" is named by no subtask in spec_refs')


def _unlisted(path: str, key: str, ref: str) -> Finding:
    return Finding("COVERAGE", path, f'subtask "{key}" names "{ref}" in spec_refs, which is not in requirements')


def test_every_id_named_by_a_subtask_passes():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("V1",)),
                     subtask("b", "s", blocked_by=("a",), spec_refs=("V2",)), requirements=("V1", "V2"))

    assert coverage_findings(given) == []


def test_an_id_no_subtask_names_is_reported_at_its_place():
    given = proposal(milestone(), dataclasses.replace(story("s"), spec_refs=("V2",)), subtask("a", "s", spec_refs=("V1",)),
                     subtask("b", "s", blocked_by=("a",), spec_refs=("V3",)), requirements=("V1", "V2", "V3"))

    assert coverage_findings(given) == [
        Finding("COVERAGE", "requirements[1]", 'requirement "V2" is named by no subtask in spec_refs')
    ]


def test_a_ref_that_is_not_listed_is_reported_at_the_card():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("V1",)),
                     subtask("b", "s", blocked_by=("a",), spec_refs=("V1", "V9")), requirements=("V1",))

    assert coverage_findings(given) == [
        Finding("COVERAGE", "cards[3].spec_refs[1]", 'subtask "b" names "V9" in spec_refs, which is not in requirements')
    ]


def test_a_proposal_without_requirements_and_without_refs_passes():
    given = proposal(milestone(), story("s"), subtask("a", "s"))

    assert coverage_findings(given) == []


def test_one_ref_on_two_cards_is_no_finding():
    given = proposal(milestone(), story("x"), story("y"), subtask("a", "x", spec_refs=("V1",)),
                     subtask("b", "y", spec_refs=("V1",)), requirements=("V1",))

    assert coverage_findings(given) == []


def test_an_uncovered_id_comes_before_an_unlisted_ref_and_case_counts():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("v1",)), requirements=("V1",))

    assert coverage_findings(given) == [_uncovered(0, "V1"), _unlisted("cards[2].spec_refs[0]", "a", "v1")]


def test_an_id_listed_twice_and_named_by_nobody_is_reported_at_each_place():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("V2",)), requirements=("V1", "V2", "V1"))

    assert coverage_findings(given) == [_uncovered(0, "V1"), _uncovered(2, "V1")]


def test_refs_with_no_requirements_are_reported_at_each_entry():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("V1", "V1")))

    assert coverage_findings(given) == [
        _unlisted("cards[2].spec_refs[0]", "a", "V1"),
        _unlisted("cards[2].spec_refs[1]", "a", "V1"),
    ]


def test_requirements_with_no_cards_are_all_reported():
    given = proposal(requirements=("V1", "V2"))

    assert coverage_findings(given) == [_uncovered(0, "V1"), _uncovered(1, "V2")]


def test_refs_on_a_card_with_no_level_are_ignored():
    given = proposal(milestone(), story("s"), subtask("a", "s", spec_refs=("V1",)),
                     subtask("x", "nobody", spec_refs=("V1", "V9")), requirements=("V1", "V2"))

    assert coverage_findings(given) == [_uncovered(1, "V2")]
