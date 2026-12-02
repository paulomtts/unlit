from unlit.modules.runstore.application.services.runs_service import RunsService
from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.contract import (
    ListRuns,
    RunsRefused,
    RunsResult,
    RunsShown,
    ShowStatus,
    StatusRefused,
    StatusResult,
    StatusShown,
)
from unlit.modules.runstore.domain.errors import (
    CliError,
    CorruptJournalError,
    RepoDirError,
    StoreBusyError,
    StoreSchemaError,
    UnknownRunError,
)

_REFUSED = (CliError, UnknownRunError, RepoDirError, StoreSchemaError, StoreBusyError, CorruptJournalError, ValueError)


class RunstoreController:
    def __init__(self, status: StatusService, runs: RunsService) -> None:
        self._status = status
        self._runs = runs

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=type(error).__name__, message=str(error))
        return StatusShown(data)

    def runs(self, cmd: ListRuns) -> RunsResult:
        try:
            data = self._runs.runs(cmd.repo_dir, cmd.all_projects, cmd.limit, cmd.before)
        except _REFUSED as error:
            return RunsRefused(kind=type(error).__name__, message=str(error))
        return RunsShown(data)
