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
        own = (each for each in self._listed(root) if each["milestone_id"] == milestone_id and each["story_id"] is None)
        entry = next(own, None)
        return None if entry is None else str(entry["status"])

    def run_is_live(self, run_id: str, root: Path) -> bool:
        entry = self._run(run_id, root)
        lease = None if entry is None else cast(dict[str, object] | None, entry["lease"])
        return lease is not None and lease["live"] is True

    def run_status(self, run_id: str, root: Path) -> str | None:
        entry = self._run(run_id, root)
        return None if entry is None else str(entry["status"])

    def runs_milestone(self, run_id: str, milestone_id: str, root: Path) -> bool:
        entry = self._run(run_id, root)
        return entry is not None and entry["milestone_id"] == milestone_id and entry["story_id"] is None

    def live_milestone_runs(self, root: Path) -> dict[str, str]:
        live: dict[str, str] = {}
        for each in self._listed(root):
            lease = cast(dict[str, object] | None, each["lease"])
            if each["milestone_id"] is not None and each["story_id"] is None and lease is not None and lease["live"] is True:
                live.setdefault(str(each["milestone_id"]), str(each["id"]))
        return live

    def _run(self, run_id: str, root: Path) -> dict[str, object] | None:
        return next((each for each in self._listed(root) if each["id"] == run_id), None)

    def _listed(self, root: Path) -> list[dict[str, object]]:
        match self._runstore.runs(ListRuns(repo_dir=root, all_projects=False, limit=None, before=None)):
            case RunsShown(data):
                return cast(list[dict[str, object]], data["runs"])
            case RunsRefused(kind, message):
                raise RecordsRefusedError(kind, message)
