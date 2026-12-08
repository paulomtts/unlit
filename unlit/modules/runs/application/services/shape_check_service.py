from pathlib import Path

from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import CardShapeError


class ShapeCheckService:
    """Judges milestones by the shape rules a milestone run and its dry run refuse by, through the run records and
    the board; it changes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard) -> None:
        self._records = records
        self._board = board

    def check(self, repo_dir: Path, milestone: str | None) -> dict[str, object]:
        """Judge the milestones of the repository `repo_dir` (as typed): the one `milestone` names (its id, its title or
        a piece of its title, whatever its status), or with `milestone` `None` every open milestone of the board in
        its levels' order. The empty string is a name.

        Refused in this order, the first refusal raised at once: the records' refusal to locate `repo_dir`
        (`RecordsRefusedError`, raised as it is, before the board is read); `BoardError` from the board's roots;
        `MilestoneNotFoundError` when the name matches no root or several; with no name, `DependencyCycleError` for a
        cycle among the open milestones' blockers, before any milestone is judged. Then each milestone, in judged
        order: `CensusOrderError` for a cycle among its stories or among a story's subtasks; `DependencyCycleError`
        for a cycle among its stories' blockers. A cycle wins over every shape problem, found before it or after it.
        Shape problems are collected across every judged milestone: when there is one, `CardShapeError` whose text is
        each misshapen milestone's `assert_card_shape` text, in judged order, joined by a newline, so one milestone
        gives exactly its own text.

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
        refusals: list[str] = []
        for node in judged:
            census = flatten_milestone(node)
            assert_no_blocker_cycles(census.stories)
            try:
                assert_card_shape(node)
            except CardShapeError as error:
                refusals.append(str(error))
        if refusals:
            raise CardShapeError("\n".join(refusals))
        return {"milestones": [{"milestone_id": node.id, "title": node.title} for node in judged]}
