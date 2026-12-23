from collections.abc import Mapping, Sequence

from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.application.logic.plan_key import plan_key
from unlit.modules.planning.application.logic.reach import in_order
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import ApplyPlan, PlannedCard, PlannedEdge


def apply_plan(proposal: Proposal, existing: Mapping[str, BoardCard], board: Sequence[BoardCard] = ()) -> ApplyPlan:
    """The steps that bring the board, whose planned cards `existing` holds by plan key, up to `proposal`.

    The cards are visited milestone first, then the stories blockers first, then each story's subtasks blockers
    first, story by story. A card not in `existing` gets a `PlannedCard`; a card in `existing` is kept, never changed,
    and gets a `PlannedEdge` for each of its blockers, in file order, that its board card lacks. Board edges the
    proposal does not have are left alone. It reads only its arguments and never raises.

    `conflicts` names, by plan key, each kept card whose board parent is not the board card of its parent in the file
    (a root card for the milestone), and each blocker edge that would close a loop with the blocker edges of the board:
    those of `board` and of `existing`, walked in step order, the file's own edges added as they are planned. When
    `conflicts` is not empty, `steps` is empty.
    """
    steps: list[PlannedCard | PlannedEdge] = []
    kept: list[str] = []
    moved: list[str] = []
    for card in _visited(proposal):
        full = plan_key(proposal.slug, card.key)
        on_board = existing.get(full)
        if on_board is None:
            steps.append(PlannedCard(key=card.key, title=card.title, text=card_text(proposal, card), parent=card.parent,
                                     blocked_by=card.blocked_by))
            continue
        kept.append(full)
        if on_board.parent_id != _parent_id(proposal, card, existing):
            moved.append(_moved(proposal, card))
            continue
        steps.extend(PlannedEdge(key=card.key, by=by) for by in card.blocked_by
                     if not _blocks(existing.get(plan_key(proposal.slug, by)), on_board))
    conflicts = (*moved, *_loops(proposal, existing, board, steps))
    return ApplyPlan(steps=() if conflicts else tuple(steps), kept=tuple(kept),
                     unplanned=_unplanned(proposal, existing), conflicts=conflicts)


def _visited(proposal: Proposal) -> tuple[CardDraft, ...]:
    milestones = tuple(card for card in proposal.cards if proposal.level(card) == "milestone")
    stories = in_order(proposal, proposal.stories)
    subtasks = tuple(each for story in stories for each in in_order(proposal, proposal.children(story.key)))
    return (*milestones, *stories, *subtasks)


def _parent_id(proposal: Proposal, card: CardDraft, existing: Mapping[str, BoardCard]) -> str | None:
    if card.parent is None:
        return None
    parent = existing.get(plan_key(proposal.slug, card.parent))
    return "" if parent is None else parent.card_id


def _moved(proposal: Proposal, card: CardDraft) -> str:
    full = plan_key(proposal.slug, card.key)
    place = "a root card" if card.parent is None else f"below {plan_key(proposal.slug, card.parent)}"
    return f"{full} moved: on the board it is not {place} as the file says; fix it by hand"


def _blocks(blocker: BoardCard | None, card: BoardCard) -> bool:
    return blocker is not None and blocker.card_id in card.blocked_by


def _loops(proposal: Proposal, existing: Mapping[str, BoardCard], board: Sequence[BoardCard],
           steps: Sequence[PlannedCard | PlannedEdge]) -> tuple[str, ...]:
    graph: dict[str, list[str]] = {}
    for each in (*board, *existing.values()):
        graph.setdefault(each.card_id, list(each.blocked_by))
    ids = {key.removeprefix(f"{proposal.slug}/"): card.card_id for key, card in existing.items()}
    names = {card.card_id: key for key, card in existing.items()}
    for step in steps:
        if isinstance(step, PlannedCard):
            ids[step.key] = f"+{step.key}"
            names[ids[step.key]] = plan_key(proposal.slug, step.key)
    file_edges = {(ids[card.key], ids[by]) for card in proposal.cards for by in card.blocked_by
                  if card.key in ids and by in ids}
    found: list[str] = []
    for card, by in ((step.key, by) for step in steps for by in _blockers(step)):
        path = _path(graph, ids[by], ids[card])
        if path is None:
            graph.setdefault(ids[card], []).append(ids[by])
            continue
        old = [f"{names.get(a, a)} blocked by {names.get(b, b)}" for a, b in reversed(list(zip(path[1:], path)))
               if (a, b) not in file_edges]
        found.append(f"{plan_key(proposal.slug, card)} blocked by {plan_key(proposal.slug, by)} would close a loop with "
                     f"{', '.join(old)} on the board, which the file does not have; remove it with `unlit unblock` "
                     f"first")
    return tuple(found)


def _blockers(step: PlannedCard | PlannedEdge) -> tuple[str, ...]:
    return step.blocked_by if isinstance(step, PlannedCard) else (step.by,)


def _path(graph: Mapping[str, Sequence[str]], start: str, goal: str) -> list[str] | None:
    came: dict[str, str | None] = {start: None}
    pending = [start]
    while pending:
        current = pending.pop(0)
        if current == goal:
            path = [current]
            while (back := came[path[-1]]) is not None:
                path.append(back)
            return path
        for each in graph.get(current, ()):
            if each not in came:
                came[each] = current
                pending.append(each)
    return None


def _unplanned(proposal: Proposal, existing: Mapping[str, BoardCard]) -> tuple[str, ...]:
    prefix = f"{proposal.slug}/"
    keys = {card.key for card in proposal.cards}
    return tuple(each for each in existing if each.startswith(prefix) and each.removeprefix(prefix) not in keys)
