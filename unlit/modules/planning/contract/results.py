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


@dataclass(frozen=True)
class Applied:
    """The board now holds every card of the proposal once: `milestone_id` is the milestone's board id; `created` the
    plan keys of the cards created, in the order created; `blocked` the `(card, blocker)` plan-key pairs of the edges
    added to kept cards, in the order added; `kept` and `unplanned` as in `ApplyPlan`."""

    milestone_id: str
    created: tuple[str, ...]
    blocked: tuple[tuple[str, str], ...]
    kept: tuple[str, ...]
    unplanned: tuple[str, ...]


ApplyProposalResult = Applied | Invalid | Malformed | Unreadable | Refused
