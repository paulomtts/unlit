from dataclasses import dataclass

from unlit.modules.planning.domain.published import Finding, PlanMetrics, ProposalProblem


@dataclass(frozen=True)
class Checked:
    """The proposal breaks no rule; `metrics` are its metrics."""

    metrics: PlanMetrics


@dataclass(frozen=True)
class Invalid:
    """The proposal breaks at least one rule: `findings` in rule order; `metrics` is `None` exactly when the findings
    are STRUCTURE findings."""

    findings: tuple[Finding, ...]
    metrics: PlanMetrics | None


@dataclass(frozen=True)
class Malformed:
    """The file's text is not a proposal: every problem found, in the order found."""

    problems: tuple[ProposalProblem, ...]


@dataclass(frozen=True)
class Unreadable:
    """The file cannot be read as UTF-8 text; `reason` names the cause."""

    reason: str


CheckProposalResult = Checked | Invalid | Malformed | Unreadable
