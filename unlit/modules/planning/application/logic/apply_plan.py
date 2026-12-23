from collections.abc import Mapping

from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.application.logic.plan_key import plan_key
from unlit.modules.planning.application.logic.reach import in_order
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import ApplyPlan, PlannedCard, PlannedEdge


def apply_plan(proposal: Proposal, existing: Mapping[str, BoardCard]) -> ApplyPlan:
    """The steps that bring the board, whose planned cards `existing` holds by plan key, up to `proposal`.

    The cards are visited milestone first, then the stories blockers first, then each story's subtasks blockers
    first, story by story. A card not in `existing` gets a `PlannedCard`; a card in `existing` is kept, never changed,
    and gets a `PlannedEdge` for each of its blockers, in file order, that its board card lacks. Board edges the
    proposal does not have are left alone. It reads only its arguments and never raises.
    """
    steps: list[PlannedCard | PlannedEdge] = []
    kept: list[str] = []
    for card in _visited(proposal):
        full = plan_key(proposal.slug, card.key)
        board = existing.get(full)
        if board is None:
            steps.append(PlannedCard(key=card.key, title=card.title, text=card_text(proposal, card), parent=card.parent,
                                     blocked_by=card.blocked_by))
            continue
        kept.append(full)
        steps.extend(PlannedEdge(key=card.key, by=by) for by in card.blocked_by
                     if not _blocks(existing.get(plan_key(proposal.slug, by)), board))
    return ApplyPlan(steps=tuple(steps), kept=tuple(kept), unplanned=_unplanned(proposal, existing))


def _visited(proposal: Proposal) -> tuple[CardDraft, ...]:
    milestones = tuple(card for card in proposal.cards if proposal.level(card) == "milestone")
    stories = in_order(proposal, proposal.stories)
    subtasks = tuple(each for story in stories for each in in_order(proposal, proposal.children(story.key)))
    return (*milestones, *stories, *subtasks)


def _blocks(blocker: BoardCard | None, card: BoardCard) -> bool:
    return blocker is not None and blocker.card_id in card.blocked_by


def _unplanned(proposal: Proposal, existing: Mapping[str, BoardCard]) -> tuple[str, ...]:
    prefix = f"{proposal.slug}/"
    keys = {card.key for card in proposal.cards}
    return tuple(each for each in existing if each.startswith(prefix) and each.removeprefix(prefix) not in keys)
