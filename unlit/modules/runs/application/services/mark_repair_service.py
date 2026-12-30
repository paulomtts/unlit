from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from unlit.modules.runs.application.logic.missing_marks import Mark, missing_marks, unfinished_marks
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import BoardError, CardStatusError


class MarkRepairService:
    """Writes again, for a story's subtasks as the run record has them, the marks the board missed, or, through
    `finish`, only `done` over `in_progress`."""

    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps) -> None:
        self._records = records
        self._board = board
        self._steps = steps

    def repair(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]:
        """Write each mark the board of the repository at `root` missed for the subtasks `subtask_ids` of the story
        `story_id`, as the run `run_id` recorded them, and answer one warning per mark, in the order of `subtask_ids`.

        The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` with
        no card read. An id with no subtask row in the story, and a card the board no longer has, get no mark. Each mark
        is written with `set_card_status` (rolled up) and answers `re-applied the mark '<status>' on <card>: the board
        said '<was>'`; a board refusal of the write (`CardStatusError`) answers `could not re-apply the mark '<status>'
        on <card>: <error>` and the next mark is still tried. Each warning is also recorded as a `warning` notice of
        the held run, `{"code": "mark_repaired" | "mark_not_repaired", "text": <warning>}`, at the story and the card;
        a notice the store refuses is dropped. Any other error propagates, marks written before it staying. Safe to
        repeat: once the marks are written, a second call writes and records nothing and answers `[]`.
        """
        return self._write_marks(story_id, subtask_ids, root, run_id, missing_marks)

    def finish(self, story_id: str, subtask_ids: Sequence[str], root: Path, *, run_id: str) -> list[str]:
        """Write `done` on each subtask of `subtask_ids` of the story `story_id` that the run `run_id` recorded `done`
        and the board of the repository at `root` shows `in_progress`, and answer one warning per mark, in the order of
        `subtask_ids`. A card the board shows in any other status, `todo` included, is never written.

        The records must already be located. A run the records lack, or one with no story `story_id`, answers `[]` with
        no card read. Only the cards of `subtask_ids` with a subtask row in the story are read from the board; an id
        with no subtask row, and a card the board no longer has, get no mark. Each mark is written with
        `set_card_status` (rolled up) and answers `re-applied the mark 'done' on <card>: the board said '<was>'`; a
        board refusal of the write (`CardStatusError`) answers `could not re-apply the mark 'done' on <card>: <error>`
        and the next mark is still tried. Each warning is also recorded as a `warning` notice of the held run,
        `{"code": "mark_repaired" | "mark_not_repaired", "text": <warning>}`, at the story and the card; a notice the
        store refuses is dropped. Any other error propagates, marks written before it staying. Safe to repeat: once the
        marks are written, a second call writes and records nothing and answers `[]`.
        """
        return self._write_marks(story_id, subtask_ids, root, run_id, unfinished_marks)

    def _write_marks(
        self,
        story_id: str,
        subtask_ids: Sequence[str],
        root: Path,
        run_id: str,
        find: Callable[[Sequence[tuple[str, str]], Mapping[str, str]], list[Mark]],
    ) -> list[str]:
        run = self._records.load_run(run_id)
        story = None if run is None else next((each for each in run.stories if each.card_id == story_id), None)
        if story is None:
            return []
        recorded = {subtask.card_id: subtask.status for subtask in story.subtasks}
        rows = [(card_id, recorded[card_id]) for card_id in subtask_ids if card_id in recorded]
        board = {card_id: status for card_id, _ in rows if (status := self._status(card_id, root)) is not None}
        warnings: list[str] = []
        for mark in find(rows, board):
            try:
                self._steps.set_card_status(root, mark.card_id, mark.status)
            except CardStatusError as error:
                code = "mark_not_repaired"
                warning = f"could not re-apply the mark '{mark.status}' on {mark.card_id}: {error}"
            else:
                code = "mark_repaired"
                warning = f"re-applied the mark '{mark.status}' on {mark.card_id}: the board said '{mark.was}'"
            self._records.record_notice(
                "warning", {"code": code, "text": warning}, story_id=story_id, card_id=mark.card_id,
            )
            warnings.append(warning)
        return warnings

    def _status(self, card_id: str, root: Path) -> str | None:
        try:
            return self._board.show(card_id, repo_dir=root).status
        except BoardError as error:
            if error.error_type == "CardNotFoundError":
                return None
            raise
