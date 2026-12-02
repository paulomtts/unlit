from unlit.modules.runstore.application.services.status_service import StatusService
from unlit.modules.runstore.contract import ShowStatus, StatusRefused, StatusResult, StatusShown
from unlit.modules.runstore.domain.errors import (
    CorruptJournalError,
    RepoDirError,
    StoreBusyError,
    StoreSchemaError,
    UnknownRunError,
)

_REFUSED = (UnknownRunError, RepoDirError, StoreSchemaError, StoreBusyError, CorruptJournalError, ValueError)


class RunstoreController:
    def __init__(self, status: StatusService) -> None:
        self._status = status

    def status(self, cmd: ShowStatus) -> StatusResult:
        try:
            data = self._status.status(cmd.run_id, cmd.repo_dir)
        except _REFUSED as error:
            return StatusRefused(kind=type(error).__name__, message=str(error))
        return StatusShown(data)
