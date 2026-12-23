from pathlib import Path

from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.plan_key import keyed, plan_key
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.contract import Applied
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.errors import ApplyStopped, PlanBoardRefused
from unlit.modules.planning.domain.proposal import Proposal
from unlit.modules.planning.domain.published import ApplyPlan, PlannedCard, PlannedEdge


class ApplyService:
    """Brings the board of a project up to an accepted proposal, through `PlanBoard`."""

    def __init__(self, checks: CheckService, board: PlanBoard) -> None:
        self._checks = checks
        self._board = board

    def preview(self, repo_dir: Path, path: Path) -> ApplyPlan:
        """The steps an apply of the proposal in the file at `path` would take on the board of the project at or above
        `repo_dir`; it writes nothing. The file is checked before the board is read, so it raises as
        `CheckService.accepted` does without reading the board, and raises `PlanBoardRefused` when the board does not
        answer or holds a conflict of `ApplyPlan.conflicts`, the conflicts joined by `; `."""
        _, _, plan = self._planned(repo_dir, path)
        return plan

    def apply(self, repo_dir: Path, path: Path) -> Applied:
        """Performs, in order, the steps `preview` names on the board of the project at or above `repo_dir`, so the board
        holds every card of the proposal in the file at `path` once; it never updates and never deletes a card. The
        file is checked before the board is read, so it raises as `CheckService.accepted` does without reading or
        writing the board, and raises `PlanBoardRefused` as `preview` does before any card is created. A refused step
        stops the apply at once: no later step runs, the cards created stay, and it raises `ApplyStopped` with the
        board's reason, prefixed by the step's plan keys, and the plan keys of the cards created."""
        proposal, existing, plan = self._planned(repo_dir, path)
        slug = proposal.slug
        ids = {card.key: existing[plan_key(slug, card.key)].card_id for card in proposal.cards
               if plan_key(slug, card.key) in existing}
        created: list[str] = []
        blocked: list[tuple[str, str]] = []
        for step in plan.steps:
            try:
                match step:
                    case PlannedCard(key, title, text, parent, blocked_by):
                        parent_id = None if parent is None else ids[parent]
                        ids[key] = self._board.add(repo_dir, title, text, parent_id, tuple(ids[by] for by in blocked_by))
                        created.append(plan_key(slug, key))
                    case PlannedEdge(key, by):
                        self._board.block(repo_dir, ids[key], ids[by])
                        blocked.append((plan_key(slug, key), plan_key(slug, by)))
            except PlanBoardRefused as e:
                raise ApplyStopped(f"{_named(slug, step)}: {e.message}", tuple(created)) from e
        milestone = next(card.key for card in proposal.cards if proposal.level(card) == "milestone")
        return Applied(milestone_id=ids[milestone], created=tuple(created), blocked=tuple(blocked), kept=plan.kept,
                       unplanned=plan.unplanned)

    def _planned(self, repo_dir: Path, path: Path) -> tuple[Proposal, dict[str, BoardCard], ApplyPlan]:
        proposal, _ = self._checks.accepted(path)
        cards = self._board.cards(repo_dir)
        existing = keyed(cards)
        plan = apply_plan(proposal, existing, cards)
        if plan.conflicts:
            raise PlanBoardRefused("; ".join(plan.conflicts))
        return proposal, existing, plan


def _named(slug: str, step: PlannedCard | PlannedEdge) -> str:
    match step:
        case PlannedCard(key):
            return f"creating {plan_key(slug, key)}"
        case PlannedEdge(key, by):
            return f"{plan_key(slug, key)} blocked by {plan_key(slug, by)}"
