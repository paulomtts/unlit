from pathlib import Path
from typing import Protocol, cast

from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import RecordsRefusedError
from unlit.modules.runstore.contract import ListRuns, RunsRefused, RunsResult, RunsShown


class _Runs(Protocol):
    def runs(self, cmd: ListRuns) -> RunsResult: ...


class BoardRunstoreMilestoneStatuses:
    """`MilestoneStatuses` over `RunsBoard.show` and the `runstore` module's run listing, called in-process. A refused
    listing raises `RecordsRefusedError` with the store's kind and message; a board failure raises its `BoardError`."""

    def __init__(self, board: RunsBoard, runstore: _Runs) -> None:
        self._board = board
        self._runstore = runstore

    def card_status(self, milestone_id: str, root: Path) -> str:
        return self._board.show(milestone_id, repo_dir=root).status

    def latest_run_status(self, milestone_id: str, root: Path) -> str | None:
        entry = self._newest(milestone_id, root)
        return None if entry is None else str(entry["status"])

    def run_is_live(self, milestone_id: str, root: Path) -> bool:
        entry = self._newest(milestone_id, root)
        lease = None if entry is None else cast(dict[str, object] | None, entry["lease"])
        return lease is not None and lease["live"] is True

    def _newest(self, milestone_id: str, root: Path) -> dict[str, object] | None:
        match self._runstore.runs(ListRuns(repo_dir=root, all_projects=False, limit=None, before=None)):
            case RunsShown(data):
                listed = cast(list[dict[str, object]], data["runs"])
            case RunsRefused(kind, message):
                raise RecordsRefusedError(kind, message)
        for entry in listed:
            if entry["milestone_id"] == milestone_id and entry["story_id"] is None:
                return entry
        return None
