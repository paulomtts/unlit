from dataclasses import dataclass

from unlit.modules.planning.domain.published import Finding, PlanMetrics


@dataclass(frozen=True)
class Verdict:
    """The judgement of one proposal: `findings` is every finding, in rule order and each rule's findings in that
    rule's own order; `metrics` is `None` exactly when a STRUCTURE finding is present, and the proposal's metrics
    otherwise."""

    findings: tuple[Finding, ...]
    metrics: PlanMetrics | None
