from pathlib import Path

from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard


class ShapeCheckService:
    """Names the milestones a card run would judge, through the run records and the board; it changes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard) -> None:
        self._records = records
        self._board = board

    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]:
        """The milestones judged in the repository `repo_dir` (as typed): the one `milestone` names (its id, its title
        or a piece of its title, whatever its status), or with `milestone` `None` every open milestone of the board in
        its levels' order. The empty string is a name.

        Refused in this order: the records' refusal to locate `repo_dir` (`RecordsRefusedError`, raised as it is,
        before the board is read); `BoardError` from the board's roots; `MilestoneNotFoundError` when the name matches
        no root or several; with no name, `DependencyCycleError` for a cycle among the open milestones' blockers.
        Answers `{"milestones": [{"milestone_id": <id>, "title": <title>}, ...]}` in judged order, `[]` when no
        milestone is open. Reads the board once, with the located repository; writes nothing.
        """
        root = self._records.locate(repo_dir)
        roots = self._board.roots(repo_dir=root)
        judged = (
            [find_milestone(roots, milestone)]
            if milestone is not None
            else [node for level in board_levels(roots) for node in level]
        )
        return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}
