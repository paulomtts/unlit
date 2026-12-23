from dataclasses import dataclass


@dataclass(frozen=True)
class ProposalProblem:
    """One reason a proposal file's text is not a proposal: `path` names the field at fault (`$` for the whole
    document, `slug`, `requirements[1]`, `cards[2].files[0]`), `message` says what is wrong with it."""

    path: str
    message: str


@dataclass(frozen=True)
class Finding:
    """One breach of a rule by a read proposal: the rule's name, the path of the field at fault and a message."""

    rule: str
    path: str
    message: str


@dataclass(frozen=True)
class PlanMetrics:
    """The metrics of a proposal, counted in cards: `critical_path` is the subtask keys of the heaviest chain of
    stories, first to last; `lanes` is the story keys of the widest dependency level."""

    critical_path: tuple[str, ...]
    lanes: tuple[str, ...]


@dataclass(frozen=True)
class PlannedCard:
    """A card an apply will create: `key`, `parent` (`None` for the milestone) and every entry of `blocked_by` are
    keys of the proposal, `title` is the card's title and `text` its full description, trailer included."""

    key: str
    title: str
    text: str
    parent: str | None
    blocked_by: tuple[str, ...]


@dataclass(frozen=True)
class PlannedEdge:
    """A blocker edge an apply will add to a card already on the board: the card whose proposal key is `key` is
    blocked by the card whose proposal key is `by`."""

    key: str
    by: str


@dataclass(frozen=True)
class ApplyPlan:
    """The steps of an apply, in the order they are taken, every card a step names created before an edge names it;
    `kept` holds the plan keys of the proposal's cards already on the board, in the same order, and `unplanned` the
    plan keys of the slug's cards on the board that the proposal no longer has. `conflicts` holds one message per
    reason the board cannot be brought up to the proposal, each naming plan keys; when it is not empty, `steps` is
    empty and an apply writes nothing."""

    steps: tuple[PlannedCard | PlannedEdge, ...]
    kept: tuple[str, ...]
    unplanned: tuple[str, ...]
    conflicts: tuple[str, ...] = ()
