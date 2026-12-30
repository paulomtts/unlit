from datetime import datetime
from pathlib import Path
from typing import Protocol, cast

from unlit.modules.runs.domain.errors import BoardError, RecordsRefusedError
from unlit.modules.runs.domain.own_runs import OwnRun, OwnRuns
from unlit.modules.runstore.contract import (
    EventsRefused,
    EventsResult,
    EventsShown,
    ListRuns,
    RunsRefused,
    RunsResult,
    RunsShown,
    ShowEvents,
)
from unlit.modules.workflow.contract import BoardRefused, CardRead, ReadCard, ReadCardResult, StepRefused


class _Workflow(Protocol):
    def read_card(self, cmd: ReadCard) -> ReadCardResult: ...


class _Runs(Protocol):
    def runs(self, cmd: ListRuns) -> RunsResult: ...

    def events(self, cmd: ShowEvents) -> EventsResult: ...


class BoardRunstoreMilestoneStatuses:
    """`MilestoneStatuses` over the `workflow` module's `ReadCard` and the `runstore` module's run listing, called
    in-process. `card_status` answers the card's status as the board gives it; a refusal by the board raises `BoardError`
    with the board's message and `error_type`, a refusal of the input by the workflow raises `BoardError` with its message
    and no `error_type`. A refused listing raises `RecordsRefusedError` with the store's kind and message. A lease counts
    as live only when its `live` is `True`."""

    def __init__(self, workflow: _Workflow, runstore: _Runs) -> None:
        self._workflow = workflow
        self._runstore = runstore

    def card_status(self, milestone_id: str, root: Path) -> str:
        match self._workflow.read_card(ReadCard(root, milestone_id)):
            case CardRead(card):
                return card.status
            case BoardRefused(message, error_type):
                raise BoardError(message, error_type=error_type)
            case StepRefused(message):
                raise BoardError(message)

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

    def run_ended_at(self, run_id: str) -> datetime | None:
        match self._runstore.events(ShowEvents(run_id, False, None, None, None, tail=1, before_seq=None)):
            case EventsShown(data):
                last = cast(list[dict[str, object]], data["events"])[-1:]
                return datetime.fromisoformat(str(last[0]["ts"])) if last else None
            case EventsRefused(kind, message):
                if kind == "UnknownRunError":
                    return None
                raise RecordsRefusedError(kind, message)

    def live_milestone_runs(self, root: Path) -> dict[str, str]:
        live: dict[str, str] = {}
        for each in self._listed(root):
            lease = cast(dict[str, object] | None, each["lease"])
            if each["milestone_id"] is not None and each["story_id"] is None and lease is not None and lease["live"] is True:
                live.setdefault(str(each["milestone_id"]), str(each["id"]))
        return live

    def own_milestone_runs(self, root: Path) -> OwnRuns:
        return OwnRuns(tuple(
            _own_run(each) for each in self._listed(root) if each["milestone_id"] is not None and each["story_id"] is None
        ))

    def _run(self, run_id: str, root: Path) -> dict[str, object] | None:
        return next((each for each in self._listed(root) if each["id"] == run_id), None)

    def _listed(self, root: Path) -> list[dict[str, object]]:
        match self._runstore.runs(ListRuns(repo_dir=root, all_projects=False, limit=None, before=None)):
            case RunsShown(data):
                return cast(list[dict[str, object]], data["runs"])
            case RunsRefused(kind, message):
                raise RecordsRefusedError(kind, message)


def _own_run(entry: dict[str, object]) -> OwnRun:
    lease = cast(dict[str, object] | None, entry["lease"])
    return OwnRun(
        id=str(entry["id"]),
        milestone_id=str(entry["milestone_id"]),
        branch_prefix=str(entry["branch_prefix"]),
        status=str(entry["status"]),
        live=lease is not None and lease["live"] is True,
        base_branch=str(entry["base_branch"]),
    )
