from dataclasses import dataclass

from unlit.modules.planning.domain.published import ApplyPlan, Finding, PlanMetrics, ProposalProblem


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


@dataclass(frozen=True)
class Previewed:
    """The proposal breaks no rule; `plan` holds the steps an apply would take, and what it would keep and leave
    unplanned."""

    plan: ApplyPlan


@dataclass(frozen=True)
class Refused:
    """The board would not answer: `message` is its reason; `created` holds the plan keys of the cards created before
    the refusal, in the order created."""

    message: str
    created: tuple[str, ...] = ()


PreviewApplyResult = Previewed | Invalid | Malformed | Unreadable | Refused
