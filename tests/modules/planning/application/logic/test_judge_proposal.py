import dataclasses

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.judge_proposal import judge_proposal
from unlit.modules.planning.domain.limits import MAX_FILES, MAX_LINES
from unlit.modules.planning.domain.published import Finding, PlanMetrics
from unlit.modules.planning.domain.verdict import Verdict

_TOO_MANY_LINES = f"est_lines is {MAX_LINES + 1}; at most {MAX_LINES}"
_TOO_MANY_FILES = f"names {MAX_FILES + 1} counted files; at most {MAX_FILES}, not counting __init__.py and tests/"


def _clean():
    return proposal(milestone(), story("s"), subtask("s1", "s", spec_refs=("V1",)), requirements=("V1",))


def test_a_clean_proposal_has_no_finding_and_has_metrics():
    given = _clean()

    assert judge_proposal(given) == Verdict(findings=(), metrics=PlanMetrics(critical_path=("s1",), lanes=("s",)))


def test_a_structure_finding_stops_every_other_rule():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)),
                     subtask("a1", "a", est_lines=MAX_LINES + 1), subtask("b1", "b"))

    verdict = judge_proposal(given)

    assert ({finding.rule for finding in verdict.findings}, verdict.metrics) == ({"STRUCTURE"}, None)


def test_an_empty_proposal_is_one_structure_finding():
    given = proposal()

    assert judge_proposal(given) == Verdict(
        findings=(Finding("STRUCTURE", "cards", "no card has parent null; a proposal has exactly one milestone"),),
        metrics=None)


def test_findings_come_in_rule_order():
    given = proposal(
        milestone(),
        story("d"),
        subtask("d1", "d", kind="docs", files=("docs/d.md", "unlit/d.py")),
        subtask("d2", "d", blocked_by=("d1",), files=("unlit/d.py",)),
        story("z"), subtask("z1", "z", est_lines=MAX_LINES + 1),
        story("o1"), subtask("o1a", "o1", files=("unlit/shared.py",)),
        story("o2"), subtask("o2a", "o2", files=("unlit/shared.py",)),
        story("f"), subtask("f1", "f", files=("unlit/f.py", "unlit/f.py")),
        requirements=("V9",),
    )

    verdict = judge_proposal(given)

    assert ([finding.rule for finding in verdict.findings], verdict.metrics is not None) == (
        ["FILES", "SIZE", "OVERLAP", "DOCS-AFTER-CODE", "COVERAGE"], True)


def test_metrics_are_present_when_another_rule_reports():
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1),
                     subtask("a2", "a", blocked_by=("a1",)))

    assert judge_proposal(given) == Verdict(
        findings=(Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),),
        metrics=PlanMetrics(critical_path=("a1", "a2"), lanes=("a",)))


def test_a_rule_s_findings_keep_their_own_order():
    many = tuple(f"unlit/app_{place}.py" for place in range(MAX_FILES + 1))
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1, files=many),
                     story("b"), subtask("b1", "b", est_lines=MAX_LINES + 1))

    assert judge_proposal(given).findings == (
        Finding("SIZE", "cards[2].est_lines", _TOO_MANY_LINES),
        Finding("SIZE", "cards[2].files", _TOO_MANY_FILES),
        Finding("SIZE", "cards[4].est_lines", _TOO_MANY_LINES),
    )


def test_judging_twice_gives_equal_verdicts():
    given = proposal(milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1))

    assert (judge_proposal(given), given) == (judge_proposal(given), proposal(
        milestone(), story("a"), subtask("a1", "a", est_lines=MAX_LINES + 1)))


def test_a_verdict_is_a_frozen_value():
    given = judge_proposal(_clean())

    with pytest.raises(dataclasses.FrozenInstanceError):
        given.metrics = None  # type: ignore[misc]
    assert (given, hash(given)) == (judge_proposal(_clean()), hash(judge_proposal(_clean())))
