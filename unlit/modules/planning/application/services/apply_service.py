from pathlib import Path

from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.plan_key import keyed
from unlit.modules.planning.application.ports.plan_board import PlanBoard
from unlit.modules.planning.application.services.check_service import CheckService
from unlit.modules.planning.domain.published import ApplyPlan


class ApplyService:
    """Brings the board of a project up to an accepted proposal, through `PlanBoard`."""

    def __init__(self, checks: CheckService, board: PlanBoard) -> None:
        self._checks = checks
        self._board = board

    def preview(self, repo_dir: Path, path: Path) -> ApplyPlan:
        """The steps an apply of the proposal in the file at `path` would take on the board of the project at or above
        `repo_dir`; it writes nothing. The file is checked before the board is read, so it raises as
        `CheckService.accepted` does without reading the board, and raises `PlanBoardRefused` when the board does not
        answer."""
        proposal, _ = self._checks.accepted(path)
        return apply_plan(proposal, keyed(self._board.cards(repo_dir)))
