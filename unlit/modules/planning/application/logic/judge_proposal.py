from unlit.modules.planning.application.logic.coverage_rule import coverage_findings
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.docs_after_code_rule import docs_after_code_findings
from unlit.modules.planning.application.logic.files_rule import files_findings
from unlit.modules.planning.application.logic.overlap_rule import overlap_findings
from unlit.modules.planning.application.logic.size_rule import size_findings
from unlit.modules.planning.application.logic.story_lanes import lanes
from unlit.modules.planning.application.logic.structure_rule import structure_findings
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import PlanMetrics
from unlit.modules.planning.domain.verdict import Verdict

_AFTER_STRUCTURE = (files_findings, size_findings, overlap_findings, docs_after_code_findings, coverage_findings)


def judge_proposal(proposal: Proposal) -> Verdict:
    """Every finding of the rules over `proposal`, and its metrics when its shape is accepted.

    When STRUCTURE reports, the verdict is its findings and `metrics` is `None`; no other rule runs. Otherwise the
    findings are those of FILES, SIZE, OVERLAP, DOCS-AFTER-CODE and COVERAGE in that order, each rule's as it returned
    them, and `metrics` holds the critical path and the lanes, also when a rule reports. It reads nothing, does not
    change `proposal`, gives equal verdicts for one proposal and raises nothing for any `Proposal`.
    """
    structure = structure_findings(proposal)
    if structure:
        return Verdict(findings=tuple(structure), metrics=None)
    findings = tuple(finding for rule in _AFTER_STRUCTURE for finding in rule(proposal))
    return Verdict(findings=findings, metrics=PlanMetrics(critical_path=critical_path(proposal), lanes=lanes(proposal)))
